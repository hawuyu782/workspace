"""
归朴 - Mattermost 通道适配

通道适配层负责统一不同 IM 平台的接口。
Mattermost 是归朴的第一个支持平台。
"""

from typing import Optional, Dict, Any, List, Callable
from dataclasses import dataclass
from datetime import datetime
from loguru import logger
import os

# 导入基类
from .base import BaseChannel, Message as BaseMessage

# 尝试导入 mattermostdriver
try:
    from mattermostdriver import Driver
    MATTERMOST_AVAILABLE = True
except ImportError:
    MATTERMOST_AVAILABLE = False
    logger.warning("mattermostdriver 未安装，Mattermost 通道不可用")


class MattermostChannel(BaseChannel):
    """
    Mattermost 通道适配器
    
    职责：
    1. 连接 Mattermost 服务器
    2. 接收消息
    3. 发送消息
    4. 发送反应 (emoji)
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化 Mattermost 通道
        
        Args:
            config: 配置字典
                - url: Mattermost 服务器 URL
                - port: 端口
                - base_path: 基础路径（通常为空）
                - scheme: http/https
                - verify: 是否验证 SSL
                - bot_login: Bot 用户名
                - bot_password: Bot 密码（或 token）
        """
        super().__init__(config)
        self.driver: Optional[Driver] = None
        self.bot_user_id: Optional[str] = None
        self.message_handlers: List[Callable] = []
        
        if not MATTERMOST_AVAILABLE:
            logger.error("mattermostdriver 未安装，无法初始化 Mattermost 通道")
            return
        
        self._init_driver()
    
    def _init_driver(self):
        """初始化 Mattermost 驱动"""
        try:
            self.driver = Driver({
                'url': self.config.get('url', 'localhost'),
                'port': self.config.get('port', 8065),
                'basepath': self.config.get('base_path', ''),
                'scheme': self.config.get('scheme', 'http'),
                'verify': self.config.get('verify', True),
                'login_id': self.config.get('bot_login'),
                'password': self.config.get('bot_password'),
                'token': self.config.get('token'),  # 如果用 token 认证
            })
            
            self.driver.login()
            self.bot_user_id = self.driver.me['id']
            logger.info(f"Mattermost 连接成功，Bot 用户 ID: {self.bot_user_id}")
        except Exception as e:
            logger.error(f"Mattermost 连接失败：{e}")
            raise
    
    def register_handler(self, handler: Callable[[Message], None]):
        """
        注册消息处理器
        
        Args:
            handler: 消息处理函数，接收 Message 对象
        """
        self.message_handlers.append(handler)
        logger.debug(f"消息处理器已注册，当前共 {len(self.message_handlers)} 个")
    
    def start_listening(self, channel_id: Optional[str] = None):
        """
        开始监听消息
        
        Args:
            channel_id: 监听的频道 ID，None 表示所有频道
        """
        if not self.driver:
            logger.error("Mattermost 未连接")
            return
        
        logger.info(f"开始监听 Mattermost 消息...")
        
        try:
            # 获取频道列表
            if channel_id:
                channels = [self.driver.channels.get_channel(channel_id)]
            else:
                channels = self.driver.channels.get_my_channels()
            
            logger.info(f"监听 {len(channels)} 个频道")
            
            # 轮询新消息（简单实现，生产环境应该用 WebSocket）
            import time
            while True:
                for channel in channels:
                    posts = self.driver.posts.get_posts_for_channel(channel['id'])
                    
                    for post in posts.get('posts', []):
                        if post['user_id'] == self.bot_user_id:
                            continue  # 跳过自己发的消息
                        
                        message = Message(
                            id=post['id'],
                            channel_id=post['channel_id'],
                            user_id=post['user_id'],
                            message=post['message'],
                            timestamp=datetime.fromisoformat(post['create_at'] / 1000),
                            is_from_bot=False,
                            reply_to=post.get('root_id')
                        )
                        
                        # 调用处理器
                        for handler in self.message_handlers:
                            try:
                                handler(message)
                            except Exception as e:
                                logger.error(f"消息处理器执行失败：{e}")
                
                time.sleep(1)  # 1 秒轮询一次
        
        except KeyboardInterrupt:
            logger.info("停止监听 Mattermost 消息")
        except Exception as e:
            logger.error(f"监听 Mattermost 消息失败：{e}")
    
    def send_message(self, channel_id: str, message: str, 
                    reply_to: Optional[str] = None) -> Dict[str, Any]:
        """
        发送消息
        
        Args:
            channel_id: 频道 ID
            message: 消息内容
            reply_to: 回复的消息 ID（可选）
        
        Returns:
            发送结果
        """
        if not self.driver:
            logger.error("Mattermost 未连接")
            return {"success": False, "error": "未连接"}
        
        try:
            post_data = {
                'channel_id': channel_id,
                'message': message
            }
            
            if reply_to:
                post_data['root_id'] = reply_to
            
            result = self.driver.posts.create_post(post_data)
            logger.debug(f"消息已发送：{result.get('id')}")
            return {"success": True, "post_id": result.get('id')}
        
        except Exception as e:
            logger.error(f"发送消息失败：{e}")
            return {"success": False, "error": str(e)}
    
    def send_text(self, chat_id: str, text: str) -> Optional[str]:
        """
        发送文本消息（实现基类方法）
        
        Args:
            chat_id: 聊天 ID
            text: 消息文本
        
        Returns:
            消息 ID（成功）或 None（失败）
        """
        result = self.send_message(chat_id, text)
        return result.get('post_id') if result.get('success') else None
    
    def receive_messages(self, callback) -> None:
        """
        接收消息（实现基类方法）
        
        Args:
            callback: 消息回调函数
        """
        self.register_handler(callback)
        self.start_listening()
    
    def send_reaction(self, post_id: str, emoji: str) -> Dict[str, Any]:
        """
        发送反应（emoji）
        
        Args:
            post_id: 消息 ID
            emoji: emoji 名称（如 "smile", "thumbsup"）
        
        Returns:
            发送结果
        """
        if not self.driver:
            logger.error("Mattermost 未连接")
            return {"success": False, "error": "未连接"}
        
        try:
            result = self.driver.reactions.add_reaction(
                user_id=self.bot_user_id,
                post_id=post_id,
                emoji_name=emoji
            )
            logger.debug(f"反应已发送：{emoji} -> {post_id}")
            return {"success": True}
        
        except Exception as e:
            logger.error(f"发送反应失败：{e}")
            return {"success": False, "error": str(e)}
    
    def get_user_info(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        获取用户信息
        
        Args:
            user_id: 用户 ID
        
        Returns:
            用户信息
        """
        if not self.driver:
            return None
        
        try:
            user = self.driver.users.get_user(user_id)
            return user
        except Exception as e:
            logger.error(f"获取用户信息失败：{e}")
            return None
    
    def close(self):
        """关闭连接"""
        if self.driver:
            try:
                self.driver.logout()
                logger.info("Mattermost 连接已关闭")
            except Exception as e:
                logger.error(f"关闭连接失败：{e}")


# ===== 简化的 Mattermost Bot 类 =====

class MattermostBot:
    """
    简化的 Mattermost Bot
    
    用于快速集成到归朴主程序中
    """
    
    def __init__(self, url: str, token: str, bot_username: str = "system-bot"):
        """
        初始化 Bot
        
        Args:
            url: Mattermost 服务器 URL（如 http://192.168.31.250:8065）
            token: Bot Token
            bot_username: Bot 用户名
        """
        self.url = url
        self.token = token
        self.bot_username = bot_username
        self.channel: Optional[MattermostChannel] = None
        
        self._init_channel()
    
    def _init_channel(self):
        """初始化通道"""
        # 解析 URL
        from urllib.parse import urlparse
        parsed = urlparse(self.url)
        
        config = {
            'url': parsed.hostname or 'localhost',
            'port': parsed.port or (443 if parsed.scheme == 'https' else 8065),
            'scheme': parsed.scheme or 'http',
            'base_path': parsed.path.rstrip('/'),
            'token': self.token,
            'bot_login': self.bot_username
        }
        
        try:
            self.channel = MattermostChannel(config)
            logger.info(f"Mattermost Bot 初始化成功：{self.url}")
        except Exception as e:
            logger.error(f"Mattermost Bot 初始化失败：{e}")
            self.channel = None
    
    def send_message(self, channel_id: str, message: str) -> bool:
        """发送消息"""
        if not self.channel:
            return False
        result = self.channel.send_message(channel_id, message)
        return result.get('success', False)
    
    def send_reaction(self, post_id: str, emoji: str) -> bool:
        """发送反应"""
        if not self.channel:
            return False
        result = self.channel.send_reaction(post_id, emoji)
        return result.get('success', False)
    
    def on_message(self, handler: Callable[[Message], None]):
        """注册消息处理器"""
        if self.channel:
            self.channel.register_handler(handler)
    
    def start(self, channel_id: Optional[str] = None):
        """开始监听"""
        if self.channel:
            self.channel.start_listening(channel_id)
    
    def stop(self):
        """停止监听"""
        if self.channel:
            self.channel.close()


# ===== 使用示例 =====

if __name__ == "__main__":
    logger.info("测试 Mattermost 通道...")
    
    # 从环境变量读取配置（实际使用时应该从配置文件读取）
    MATTERMOST_URL = os.getenv("MATTERMOST_URL", "http://192.168.31.250:8065")
    MATTERMOST_TOKEN = os.getenv("MATTERMOST_TOKEN", "")
    
    if not MATTERMOST_TOKEN:
        logger.warning("未设置 MATTERMOST_TOKEN，跳过测试")
    else:
        bot = MattermostBot(MATTERMOST_URL, MATTERMOST_TOKEN)
        
        # 注册消息处理器
        def handle_message(msg: Message):
            logger.info(f"收到消息：{msg.user_id} -> {msg.message[:50]}...")
            
            # 简单回复
            if "你好" in msg.message:
                bot.send_message(msg.channel_id, "你好！我是归朴 🦞")
        
        bot.on_message(handle_message)
        
        logger.info("Bot 已就绪，按 Ctrl+C 停止...")
        bot.start()
