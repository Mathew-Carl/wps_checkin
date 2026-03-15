import json
import asyncio
import logging
from typing import Optional, Dict, Any
from playwright.async_api import async_playwright, Browser, Page, BrowserContext, Response
import time

logger = logging.getLogger(__name__)

class WPSAuthService:
    """
    WPS 扫码登录服务 (Playwright 版)
    结合了 Playwright 的浏览器模拟和 API 状态轮询
    """
    LOGIN_URL = "https://account.wps.cn/"
    SUCCESS_URL = "https://account.wps.cn/usercenter/apps"

    def __init__(self):
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.channel_id: Optional[str] = None
        self.login_event = asyncio.Event()   # 新增：用于实现状态改变时的自动通知
        self.qr_future: Optional[asyncio.Future] = None
        self._lifecycle_lock = asyncio.Lock()  # 轻量并发保护：避免重复触发 start

    async def start(self) -> str:
        """
        第一步：启动浏览器，访问登录页，并拦截获取二维码 URL
        """
        if self._lifecycle_lock.locked():
            raise Exception("登录流程进行中，请勿重复发起")

        async with self._lifecycle_lock:
            logger.info("启动 WPS 登录流程...")
            # 确保清理旧资源，防止多次调用 start 导致资源泄露
            await self.close()

            self.qr_future = asyncio.Future()

            try:
                self.playwright = await async_playwright().start()
                # 启动浏览器 (headless=True 无头模式，服务器运行必选)
                self.browser = await self.playwright.chromium.launch(headless=True,args=[
            '--lang=zh-CN',                  # 强制浏览器底层使用中文
            '--accept-lang=zh-CN,zh;q=0.9'   # 强制底层请求头
        ])
                # 创建上下文，模拟真实用户 User-Agent
# 创建上下文，模拟真实用户 User-Agent，并强制锁定中文和时区
                self.context = await self.browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    locale="zh-CN",              # ⭐ 核心：强制告诉 WPS 服务器我要看中文，覆盖 Ubuntu 的 en_US
                    timezone_id="Asia/Shanghai"  # ⭐ 稳妥起见：绑定上海时区，防止前端 JS 校验时区异常
                )
                self.page = await self.context.new_page()
            except Exception:
                await self.close()
                raise

            # 注册网络响应监听器
            self.page.on("response", self._handle_response)

            # 访问登录页面，限制超时
            await self.page.goto(self.LOGIN_URL, timeout=15_000)

            try:
                # 等待二维码数据 (最多等待 15 秒)
                qr_data = await asyncio.wait_for(self.qr_future, timeout=15.0)

                self.channel_id = qr_data.get("channel_id")
                qrcode_url = qr_data.get("url")

                logger.info(f"获取二维码成功: {qrcode_url}, channel_id: {self.channel_id}")

                return qrcode_url
            except asyncio.TimeoutError:
                await self.close()
                raise Exception("获取二维码超时，请重试")
            except Exception:
                await self.close()
                raise

    async def wait_for_login(self):
        await self.request_status(self.channel_id)
        if self.login_event.is_set():
            cookies = await self.get_cookies()
            return cookies
        

    async def _handle_response(self, response: Response):
        """统一处理网络响应，拦截二维码和登录状态"""
        url = response.url
        if "miniprogram/code/img" in url and response.status == 200:
            try:
                # 只有在需要获取二维码且尚未获取时才处理
                if self.qr_future and not self.qr_future.done():
                    data = await response.json()
                    if "url" in data:
                        self.qr_future.set_result(data)
            except Exception as e:
                logger.warning(f"解析二维码响应异常: {e}")
            return


    async def wait_for_login(self, timeout: int = 60) -> Dict[str, Any]:
        """
        等待登录后页面跳转，并在跳转成功后获取 Cookies

        判定规则：
        1. 优先等待跳转到 SUCCESS_URL
        2. 如果超时，按你的要求额外等待 5 秒后再尝试取一次 Cookies
        """
        if not self.page:
            raise ValueError("页面未初始化，请先调用 start()")

        try:
            await self.page.wait_for_url(f"{self.SUCCESS_URL}*", timeout=timeout * 1000)
            cookies = await self.get_cookies()
            return cookies
        except Exception:
            raise
            

    async def get_cookies(self) -> list:
        """获取当前 Cookies"""
        if not self.context:
            return []
        cookies = await self.context.cookies()
        return cookies

    async def close(self):
        """清理资源"""
        # 依次关闭，确保部分关闭失败不影响后续
        try:
            if self.page:
                await self.page.close()
        except Exception:
            logger.debug("关闭 page 失败", exc_info=True)
        try:
            if self.context:
                await self.context.close()
        except Exception:
            logger.debug("关闭 context 失败", exc_info=True)
        try:
            if self.browser:
                await self.browser.close()
        except Exception:
            logger.debug("关闭 browser 失败", exc_info=True)
        try:
            if self.playwright:
                await self.playwright.stop()
        except Exception:
            logger.debug("停止 playwright 失败", exc_info=True)

        if self.qr_future and not self.qr_future.done():
            self.qr_future.cancel()

        self.page = None
        self.context = None
        self.browser = None
        self.playwright = None
        logger.info("WPS 认证服务已关闭")

