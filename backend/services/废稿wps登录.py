import time
import base64
import json
import requests
import logging
#已废弃,原因js自动生成的"ssid","ssid_sign""public_key"无法获取cookie,故放弃此登录方式,改为playwright模拟登录
logger = logging.getLogger(__name__)

class AuthWPS:
    def __init__(self):
        # 初始化 Session，这样会自动处理 Cookie，不用每次都手动传
        self.session = requests.Session()
        # 把通用的 Headers 放在这里，以后所有请求都会自动带上
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36 Edg/144.0.0.0",
            "Referer": "https://account.wps.cn/"
        })

    def get_login_meta (self):
        """获取登录信息元数据"""
        logger.info("开始请求登录二维码元数据...")
        base_url = "https://account.wps.cn/api/v3/miniprogram/code/img"
        params = {
            "action": "verify",
            "mpappid": "wx5b97b0686831c076",
            "data": json.dumps({
                "qrShowAgreement": True,
                "keeponline": 1,
                "from": int(time.time() * 1000)
            })
        }
        try:
            response = self.session.get(base_url, params=params, timeout=10)
            response.raise_for_status()
            res_data = response.json()
            if res_data.get("result") != "ok":
                logger.error(f"WPS API 返回错误: {res_data}")
                raise ValueError(f"API returned error: {res_data}")
            logger.info(f"成功获取二维码元数据, Channel ID: {res_data.get('channel_id')}")
            return res_data
        except requests.RequestException as exc:
            logger.exception("获取登录二维码请求失败")
            raise ValueError("Failed to get login QR code") from exc
        
    def get_login_qr(self, url):
        """获取登录二维码图片"""
        logger.debug(f"正在下载二维码图片: {url}")
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            # 将图片转换为 Base64 编码，方便前端直接通过 <img :src="..."> 显示
            # 格式如: data:image/jpeg;base64,/9j/4AAQSk...
            b64_data = base64.b64encode(response.content).decode("utf-8")
            return f"data:image/jpeg;base64,{b64_data}"
        except requests.RequestException as exc:
            logger.error(f"下载二维码图片失败: {exc}")
            raise ValueError("Failed to get login QR code image") from exc

    def check_login_status(self, channel_id):
        """检查登录状态"""
        logger.info(f"正在检查登录状态, Channel ID: {channel_id}")
        base_url = "https://qr.wps.cn/api/v3/channel/wait"
        timestamp = int(time.time() * 1000)
        params = {
            "_jsonp": "miniprogramcodeJsonpCallback",
            "channel_id": channel_id,
            "_": timestamp,
            "callback": "miniprogramcodeJsonpCallback"
        }
        try:
            response = self.session.get(base_url, params=params, timeout=10)
            response.raise_for_status()
            # WPS 返回的是 JSONP 格式，需要提取其中的 JSON 部分
            jsonp_text = response.text

            # 1. 提取括号内的内容: miniprogramcodeJsonpCallback({...}) -> {...}
            start_idx = jsonp_text.find('(') + 1
            end_idx = jsonp_text.rfind(')')

            '''
            {                #返回的数据格式如下:
                "data": "{\"result\":\"ok\",\"data\":{\"status\":\"scan\",\"errCode\":\"\"}}",
                "result": "ok",
                "state": "notified"
            }
            
            '''
            if start_idx > 0 and end_idx > start_idx:
                json_str = jsonp_text[start_idx:end_idx]
                outer_data = json.loads(json_str)
                
                # 2. 这里的 data 字段是一个被转义的 JSON 字符串，需要再次解析
                if "data" in outer_data and isinstance(outer_data["data"], str):
                    inner_data = json.loads(outer_data["data"])
                    
                    # 3. 获取内层的 data，正如你所说，如果它还是字符串，就再次解析
                    real_data = inner_data.get("data")
                    if isinstance(real_data, str):
                        real_data = json.loads(real_data)
                    
                    # 4. 根据 status 判断逻辑
                    if real_data.get("status") == "finish":
                        return real_data['ssid']
                    elif real_data.get("status") == "scan":
                        time.sleep(1.5)
                        return self.check_login_status(channel_id)
            
            return None
        except Exception as exc:
            logger.error(f"卡bug了!!!!: {exc}")
            raise ValueError("Failed to check login status") from exc
        
    def get_user_cookie(self):
        