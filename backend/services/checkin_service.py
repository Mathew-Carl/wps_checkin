import json, logging, asyncio
from playwright.async_api import async_playwright, BrowserContext, Page, TimeoutError as PlaywrightTimeoutError
from dotenv import load_dotenv
import os
from pathlib import Path

load_dotenv(Path(__file__).parent.parent.parent / ".env")
TARGET_URL = os.getenv("TARGET_URL")

logger = logging.getLogger(__name__)


def convert_cookies_to_playwright(cookies: list) -> list:
    """
    修正 kdocs.cn 域名以及语言显示
    """

    for c in cookies:
        if c.get("domain") == ".wps.cn":
            c["domain"] = ".kdocs.cn"
        if c.get("name") == "lang":
            c["value"] = "zh-CN"
    return cookies



class LoginExpiredException(Exception):
    """自定义异常：登录已过期"""
    pass

class CheckinFailedException(Exception):
    """自定义异常：打卡失败"""
    pass

class CheckinAlreadyDoneException(Exception):
    """自定义异常：打卡已经执行过了"""
    pass

#抛出异常由上层处理
async def checkin_service(
    cookies: dict,
    input_name: str,
    latitude: float,
    longitude: float,
    target_url: str = TARGET_URL
) -> bool:
    async with async_playwright() as p:
        # 启动浏览器（有头模式用于调试）
        browser = await p.chromium.launch(headless=False,args=[
                        '--lang=zh-CN',                  # 强制浏览器底层使用中文
                        '--accept-lang=zh-CN,zh;q=0.9'   # 强制底层请求头
                    ])

        # 创建浏览器上下文，设置地理位置和中文环境
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Mobile Safari/537.36",
            geolocation={"latitude": latitude, "longitude": longitude},
            locale="zh-CN",
            timezone_id="Asia/Shanghai",
            permissions=["geolocation"],
            extra_http_headers={
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            }
        )

        try:
            # 添加 Cookie
            playwright_cookies = convert_cookies_to_playwright(cookies)
            await context.add_cookies(playwright_cookies)

            # 打开页面
            page = await context.new_page()

            # 先访问目标页面
            logger.info(f"访问目标页面: {target_url}")
            await page.goto(target_url)

            # 等待页面加载
            await page.wait_for_load_state("load")

            # 检查是否需要登录（页面可能跳转到登录页）
            current_url = page.url



            #抛出异常给上层接收方便处理,进行通知并转换当前cookie状态提示为失效
            if "account.wps.cn" in current_url or "login" in current_url.lower():
                logger.error("Cookie 已失效，需要重新登录")
                
                raise LoginExpiredException("登录已过期，请重新扫码登录")

            # 等待页面完全加载
            await page.wait_for_load_state("networkidle")

            loginlocator = page.locator("text=一键登录")
            try:
                await loginlocator.wait_for(state="visible", timeout=3000)
                logging.info("检查到一键登录按钮,准备点击")
                await loginlocator.click()
            except PlaywrightTimeoutError:
                logger.info("3秒内未检测到‘需登录’提示，继续执行打卡流程")
            
            finishlocator = page.locator("text=此打卡周期内仅可提交一次，无法继续打卡")
            try:
                await finishlocator.wait_for(state="visible", timeout=3000)
                logger.info("检测到打卡已经执行过了，无法继续打卡")
                raise CheckinAlreadyDoneException("此打卡周期内仅可提交一次，无法继续打卡")
            except PlaywrightTimeoutError:
                logger.info("3秒内未检测到‘已打卡’提示，继续执行打卡流程")
            
            # 执行打卡流程
            success = await fill_and_submit_form(page, input_name)
            return success
        
        except CheckinAlreadyDoneException:
            raise

        except LoginExpiredException: 
            raise

        except Exception as e:
            logger.error(f"打卡执行出错: {e}")
            raise CheckinFailedException(f"打卡执行出错: {e}") from e

        finally:
            await browser.close()

async def fill_and_submit_form(page: Page, input_name: str) -> bool:

    try:
        logger.info("等待页面加载完成...")
        await page.wait_for_load_state("load")

        # 输入指定的文本
        logger.info(f"往文本框中填写内容：{input_name}")
        textbox = page.get_by_role("textbox", name="请输入")
        await textbox.fill(input_name)

        # 点击完成校验按钮
        logger.info("点击 '完成校验' 按钮")
        button = page.get_by_role("button", name="完成校验")
        await button.click()

        # 等待页面再次加载完成
        logger.info("等待页面再次加载完成...")
        await page.wait_for_load_state("load")
        await page.wait_for_load_state("networkidle")

        # 检查是否出现提示信息（等待最多3秒）
        prompt_text = "您之前填写过此打卡，是否接着上次继续填写"
        prompt_locator = page.locator(f"text={prompt_text}")
        try:
            await prompt_locator.wait_for(state="visible", timeout=3000)
            logger.info("检测到提示信息，点击 '取消' 按钮...")
            cancel_button = page.get_by_role("button", name="取消")
            await cancel_button.click()
            await asyncio.sleep(1)  # 等待弹窗关闭
        except:
            logger.info("未检测到继续填写提示，继续执行...")

        # 等待并点击打卡按钮
        logger.info("等待并点击打卡按钮...")

        circle_button_selector = ".src-pages-clock-components-common-clock-button-circle-index__container"
        await page.wait_for_selector(circle_button_selector, timeout=15000)
        button_circle = page.locator(circle_button_selector)
        await button_circle.click()

        try:
            success_text = page.locator("text=打卡成功").first
            await success_text.wait_for(state="visible", timeout=5000)
            logger.info("打卡成功")
            return True
        except:
            logger.error("未检测到打卡成功提示，可能打卡失败")
            return False

    except Exception as e:
        error_msg = str(e)
        logger.error(f"打卡未知失败: {error_msg}")
        return False