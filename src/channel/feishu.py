"""
归朴 - 飞书 (Feishu/Lark) 通道适配（HTTP 轮询版 - 已弃用）

⚠️ 弃用通知：此 HTTP 轮询版已被 WebSocket 长连接版替代！

请使用：src/channel/start_feishu.py（WebSocket 长连接）

通道适配层负责统一不同 IM 平台的接口。
飞书是归朴的第二个支持平台。

飞书 API 文档：https://open.feishu.cn/document/ukTMukTMukTM/uEjNwUjLxYDM14SM2ATN
"""

from typing import Optional, Dict, Any, List, Callable
from dataclasses import dataclass
from datetime import datetime
from loguru import logger
import requests
import time
import hashlib
import base64
import json

# 尝试导入 feishu-sdk（可选）
try:
    from feishu.v1 import Client
    FEISHU_SDK_AVAILABLE = True
except ImportError:
    FEISHU_SDK_AVAILABLE = False
    logger.info("feishu-sdk 未安装，使用 HTTP 直接调用")


@dataclass
class Message:
    """统一消息数据结构"""
    id: str
    chat_id: str
    user_id: str
    message: str
    timestamp: datetime
    is_from_bot: bool = False
    reply_to: Optional[str] = None
    attachments: Optional[List[Dict]] = None


class FeishuChannel:
    """
    飞书通道适配器
    
    职责：
    1. 连接飞书开放平台
    2. 接收消息（通过事件订阅）
    3. 发送消息
    4. 发送反应 (emoji)
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化飞书通道
        
        Args:
            config: 飞书配置字典
                - app_id: 飞书应用 App ID
                - app_secret: 飞书应用 App Secret
                - bot_name: Bot 名称
                - default_chat_id: 默认聊天 ID（群聊或单聊）
        """
        self.app_id = config.get("app_id", "")
        self.app_secret = config.get("app_secret", "")
        self.bot_name = config.get("bot_name", "归朴助手")
        self.default_chat_id = config.get("default_chat_id", "")
        
        # 租户访问令牌（缓存）
        self.tenant_access_token: Optional[str] = None
        self.token_expire_time: float = 0
        
        # 消息处理器回调
        self.message_handler: Optional[Callable] = None
        
        # 飞书 API 端点
        self.api_base = "https://open.feishu.cn/open-apis"
        
        logger.info(f"飞书通道初始化完成：{self.bot_name}")
    
    def _get_tenant_access_token(self) -> str:
        """
        获取租户访问令牌（内部使用）
        
        令牌有效期为 2 小时，会自动缓存和刷新
        """
        # 检查缓存是否过期
        if self.tenant_access_token and time.time() < self.token_expire_time:
            return self.tenant_access_token
        
        # 请求新令牌
        url = f"{self.api_base}/auth/v3/tenant_access_token/internal"
        payload = {
            "app_id": self.app_id,
            "app_secret": self.app_secret
        }
        
        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if data.get("code") != 0:
            raise Exception(f"获取飞书令牌失败：{data.get('msg')}")
        
        # 缓存令牌（提前 5 分钟过期）
        self.tenant_access_token = data["tenant_access_token"]
        self.token_expire_time = time.time() + data["expire"] - 300
        
        logger.debug("飞书租户令牌已更新")
        return self.tenant_access_token
    
    def _request(self, method: str, url: str, json: Optional[Dict] = None, **kwargs) -> Dict:
        """
        通用请求方法（自动添加认证头）
        """
        headers = kwargs.pop("headers", {})
        headers["Authorization"] = f"Bearer {self._get_tenant_access_token()}"
        headers["Content-Type"] = "application/json"
        
        response = requests.request(method, url, headers=headers, json=json, timeout=10, **kwargs)
        response.raise_for_status()
        return response.json()
    
    def send_message(
        self,
        chat_id: str,
        content: str,
        msg_type: str = "text",
        reply_to: Optional[str] = None,
    ) -> Optional[str]:
        """
        发送消息到飞书
        
        Args:
            chat_id: 聊天 ID（群聊或单聊）
            content: 消息内容
            msg_type: 消息类型（text/rich_text/post/image 等）
            reply_to: 回复的消息 ID（可选）
        
        Returns:
            消息 ID（成功）或 None（失败）
        """
        url = f"{self.api_base}/im/v1/messages"
        
        payload = {
            "receive_id": chat_id,
            "msg_type": msg_type,
            "content": json.dumps({"text": content}) if msg_type == "text" else content,
        }
        
        # 添加回复参数
        if reply_to:
            payload["reply_id"] = reply_to
        
        try:
            result = self._request("POST", url, json=payload)
            
            if result.get("code") == 0:
                msg_id = result["data"]["message_id"]
                logger.info(f"飞书消息发送成功：{msg_id}")
                return msg_id
            else:
                logger.error(f"飞书消息发送失败：{result.get('msg')}")
                return None
                
        except Exception as e:
            logger.error(f"飞书消息发送异常：{e}")
            return None
    
    def send_text(self, chat_id: str, text: str, reply_to: Optional[str] = None) -> Optional[str]:
        """
        发送文本消息（便捷方法）
        """
        return self.send_message(chat_id, text, msg_type="text", reply_to=reply_to)
    
    def send_rich_text(self, chat_id: str, elements: List[Dict]) -> Optional[str]:
        """
        发送富文本消息
        
        Args:
            elements: 富文本元素列表
                [{"tag": "text", "text": "你好"}, {"tag": "a", "text": "链接", "href": "..."}]
        """
        url = f"{self.api_base}/im/v1/messages"
        payload = {
            "receive_id": chat_id,
            "msg_type": "interactive",
            "content": json.dumps({
                "config": {"wide_screen_mode": True},
                "elements": elements
            })
        }
        
        try:
            result = self._request("POST", url, json=payload)
            if result.get("code") == 0:
                return result["data"]["message_id"]
            return None
        except Exception as e:
            logger.error(f"飞书富文本发送失败：{e}")
            return None
    
    def send_emoji(self, chat_id: str, message_id: str, emoji_type: str) -> bool:
        """
        发送表情反应
        
        Args:
            chat_id: 聊天 ID
            message_id: 要反应的消息 ID
            emoji_type: 表情类型（如 👍, ❤️, 😂 等）
        """
        url = f"{self.api_base}/im/v1/messages/{message_id}/reactions"
        payload = {
            "emoji_type": emoji_type
        }
        
        try:
            result = self._request("POST", url, json=payload)
            return result.get("code") == 0
        except Exception as e:
            logger.error(f"飞书表情反应失败：{e}")
            return False
    
    def receive_messages(self, callback: Callable[[Message], None]):
        """
        接收消息（通过轮询或事件订阅）
        
        Args:
            callback: 消息处理回调函数
        """
        self.message_handler = callback
        logger.info("飞书消息接收已启动（轮询模式）")
        
        # 简单轮询实现（生产环境建议用事件订阅）
        # 这里仅作为示例，实际需要实现消息列表获取
        
    def verify_event(self, challenge: str, token: str) -> str:
        """
        验证飞书事件订阅（用于初次配置）
        
        飞书会发送 challenge，需要原样返回
        """
        logger.info(f"飞书事件验证：challenge={challenge}")
        return challenge
    
    def get_user_info(self, user_id: str) -> Optional[Dict]:
        """
        获取用户信息
        """
        url = f"{self.api_base}/contact/v3/users/{user_id}"
        try:
            result = self._request("GET", url)
            if result.get("code") == 0:
                return result["data"]["user"]
            return None
        except Exception as e:
            logger.error(f"获取飞书用户信息失败：{e}")
            return None
    
    def get_chat_info(self, chat_id: str) -> Optional[Dict]:
        """
        获取群聊信息
        """
        url = f"{self.api_base}/im/v1/chats/{chat_id}"
        try:
            result = self._request("GET", url)
            if result.get("code") == 0:
                return result["data"]["group"]
            return None
        except Exception as e:
            logger.error(f"获取飞书群聊信息失败：{e}")
            return None


class FeishuChannelManager:
    """
    飞书通道管理器
    
    统一管理多个飞书通道实例
    """
    
    def __init__(self):
        self.channels: Dict[str, FeishuChannel] = {}
    
    def add_channel(self, name: str, config: Dict[str, Any]) -> FeishuChannel:
        """添加飞书通道"""
        channel = FeishuChannel(config)
        self.channels[name] = channel
        logger.info(f"飞书通道已添加：{name}")
        return channel
    
    def get_channel(self, name: str) -> Optional[FeishuChannel]:
        """获取飞书通道"""
        return self.channels.get(name)
    
    def list_channels(self) -> List[str]:
        """列出所有飞书通道名称"""
        return list(self.channels.keys())


# ===== 便捷函数 =====

def create_feishu_channel_from_config(config_path: str) -> FeishuChannel:
    """
    从配置文件创建飞书通道
    
    Args:
        config_path: YAML 配置文件路径
    
    Returns:
        FeishuChannel 实例
    """
    import yaml
    
    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    
    feishu_config = config.get("feishu", {})
    return FeishuChannel(feishu_config)


# ===== 使用示例 =====

if __name__ == "__main__":
    # 示例配置
    config = {
        "app_id": "cli_a1b2c3d4e5f6",
        "app_secret": "xxxxxxxxxxxxxxxx",
        "bot_name": "归朴助手",
        "default_chat_id": "oc_a1b2c3d4e5f6",
    }
    
    # 创建通道
    channel = FeishuChannel(config)
    
    # 发送消息测试
    msg_id = channel.send_text(
        chat_id="oc_a1b2c3d4e5f6",
        text="你好，我是归朴助手！🦞"
    )
    
    if msg_id:
        print(f"消息发送成功：{msg_id}")
        
        # 添加表情反应
        channel.send_emoji("oc_a1b2c3d4e5f6", msg_id, "👍")
