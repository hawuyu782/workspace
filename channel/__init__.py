"""
归朴 - 通道层

统一的消息通道抽象层，支持多个 IM 平台：
- Mattermost
- 飞书 (Feishu/Lark)
- （未来可扩展：微信、钉钉、Telegram 等）

使用方法：
```python
from channel import create_channel

# 从配置创建通道
channel = create_channel("mattermost", config)
# 或
channel = create_channel("feishu", config)

# 发送消息
channel.send_text(chat_id, "你好！")

# 添加表情
channel.send_emoji(chat_id, message_id, "👍")
```
"""

from typing import Optional, Dict, Any
from loguru import logger

# 导入通道适配器
from .mattermost import MattermostChannel
from .feishu import FeishuChannel
from .webchat import WebChatChannel  # ⭐ 新增


def create_channel(platform: str, config: Dict[str, Any]):
    """
    创建通道适配器
    
    Args:
        platform: 平台名称（"mattermost"、"feishu" 或 "webchat"）
        config: 平台配置字典
    
    Returns:
        通道适配器实例
    """
    if platform == "mattermost":
        logger.info("创建 Mattermost 通道...")
        return MattermostChannel(config)
    
    elif platform == "feishu":
        logger.info("创建飞书通道...")
        return FeishuChannel(config)
    
    elif platform == "webchat":  # ⭐ 新增
        logger.info("创建 WebChat 通道...")
        return WebChatChannel(config)
    
    else:
        raise ValueError(f"不支持的平台：{platform}")


__all__ = [
    "MattermostChannel",
    "FeishuChannel",
    "WebChatChannel",  # ⭐ 新增
    "create_channel",
]
from .feishu_multimodal import FeishuMultimodalMixin
