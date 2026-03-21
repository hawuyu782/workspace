"""
归朴 - 通道基类

所有通道适配器必须继承此基类，实现统一的接口。
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from datetime import datetime


@dataclass
class Message:
    """统一消息数据结构"""
    id: str
    chat_id: str
    user_id: str
    content: str
    timestamp: datetime
    is_from_bot: bool = False
    reply_to: Optional[str] = None
    attachments: Optional[List[Dict]] = None
    metadata: Optional[Dict] = None


class BaseChannel(ABC):
    """
    通道适配器基类
    
    所有通道（Mattermost/飞书/WebChat/微信/钉钉等）必须继承此基类，
    实现统一的接口。
    
    使用方法：
    ```python
    class MattermostChannel(BaseChannel):
        def __init__(self, config: Dict):
            super().__init__(config)
            # 初始化...
        
        def send_text(self, chat_id: str, text: str) -> Optional[str]:
            # 实现发送逻辑
            return message_id
    ```
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化通道
        
        Args:
            config: 通道配置字典（从配置文件加载）
        """
        self.config = config
        self.name = config.get('name', self.__class__.__name__)
        self.enabled = config.get('enabled', True)
        self.metadata: Dict[str, Any] = {}
    
    @abstractmethod
    def send_text(self, chat_id: str, text: str) -> Optional[str]:
        """
        发送文本消息
        
        Args:
            chat_id: 聊天 ID
            text: 消息文本
        
        Returns:
            消息 ID（成功）或 None（失败）
        """
        pass
    
    @abstractmethod
    def receive_messages(self, callback) -> None:
        """
        接收消息（轮询或事件驱动）
        
        Args:
            callback: 消息回调函数，签名：callback(Message)
        
        Returns:
            None（阻塞运行）
        """
        pass
    
    def send_emoji(self, chat_id: str, message_id: str, emoji: str) -> bool:
        """
        发送表情反应（可选实现）
        
        Args:
            chat_id: 聊天 ID
            message_id: 消息 ID
            emoji: 表情符号
        
        Returns:
            是否成功
        """
        # 默认不实现，子类可以选择性实现
        return False
    
    def send_file(self, chat_id: str, file_path: str, caption: str = '') -> Optional[str]:
        """
        发送文件（可选实现）
        
        Args:
            chat_id: 聊天 ID
            file_path: 文件路径
            caption: 文件说明
        
        Returns:
            消息 ID（成功）或 None（失败）
        """
        # 默认不实现，子类可以选择性实现
        return None
    
    def get_user_info(self, user_id: str) -> Optional[Dict]:
        """
        获取用户信息（可选实现）
        
        Args:
            user_id: 用户 ID
        
        Returns:
            用户信息字典
        """
        # 默认不实现，子类可以选择性实现
        return None
    
    def get_chat_info(self, chat_id: str) -> Optional[Dict]:
        """
        获取聊天信息（可选实现）
        
        Args:
            chat_id: 聊天 ID
        
        Returns:
            聊天信息字典
        """
        # 默认不实现，子类可以选择性实现
        return None
    
    def health_check(self) -> Dict[str, Any]:
        """
        健康检查
        
        Returns:
            健康状态字典
            {
                'status': 'healthy' | 'unhealthy' | 'degraded',
                'latency_ms': 123,
                'last_message_time': '2026-03-19T19:00:00',
                'error': None | '错误信息'
            }
        """
        return {
            'status': 'unknown',
            'latency_ms': 0,
            'last_message_time': None,
            'error': '未实现健康检查'
        }
    
    def shutdown(self) -> None:
        """
        优雅关闭通道
        
        子类应实现此方法，释放资源（如关闭连接、保存状态等）
        """
        pass
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name}, enabled={self.enabled})"
