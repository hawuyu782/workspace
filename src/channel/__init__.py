"""
归朴 - 通道层（插件化架构）

统一的消息通道抽象层，支持多个 IM 平台：
- Mattermost
- 飞书 (Feishu/Lark) - WebSocket 长连接版
- WebChat
- （未来可扩展：微信、钉钉、Telegram 等）

使用方法：
```python
from channel import create_channel, load_plugins

# 1. 加载所有插件
load_plugins()

# 2. 从配置创建通道
channel = create_channel("mattermost", config)
# 或
channel = create_channel("webchat", config)

# 3. 发送消息
channel.send_text(chat_id, "你好！")

# 4. 添加表情
channel.send_emoji(chat_id, message_id, "👍")
```

⚠️ 飞书通道特殊说明：
飞书通道使用 WebSocket 长连接，需要独立进程运行。
请使用：`python3 src/channel/start_feishu.py`

🔌 插件化架构：
新通道只需继承 BaseChannel 并放在 channel/ 目录下，
即可自动发现和注册。
"""

from typing import Optional, Dict, Any, List
from loguru import logger

# 导入基类和注册表
from .base import BaseChannel, Message
from .registry import ChannelRegistry, load_plugins, load_channel_from_config


def create_channel(platform: str, config: Dict[str, Any]) -> Optional[BaseChannel]:
    """
    创建通道适配器（使用注册表）
    
    Args:
        platform: 平台名称（"mattermost"、"feishu" 或 "webchat"）
        config: 平台配置字典
    
    Returns:
        通道适配器实例，如果通道未注册则返回 None
    """
    # 特殊处理飞书通道
    if platform == "feishu":
        logger.warning("飞书通道使用 WebSocket 长连接，需要独立进程运行")
        logger.info("请使用：python3 src/channel/start_feishu.py")
        return None
    
    # 使用注册表创建
    channel = ChannelRegistry.create(platform, config)
    if channel is None:
        logger.error(f"创建通道失败：{platform}")
        logger.info(f"可用通道：{ChannelRegistry.list_channels()}")
    
    return channel


def list_available_channels() -> List[str]:
    """
    列出所有可用通道
    
    Returns:
        通道名称列表
    """
    return ChannelRegistry.list_channels()


__all__ = [
    "BaseChannel",
    "Message",
    "ChannelRegistry",
    "load_plugins",
    "load_channel_from_config",
    "create_channel",
    "list_available_channels",
]
