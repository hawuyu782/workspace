"""
归朴 - 消息工具

向小云发送消息
"""

from typing import Dict, Any
from loguru import logger
import json

# 全局消息发送函数（由通道层注入）
_message_sender = None


def set_message_sender(sender_func):
    """设置消息发送函数"""
    global _message_sender
    _message_sender = sender_func


def send_message(content: str, channel: str = "feishu") -> Dict[str, Any]:
    """
    向小云发送消息
    
    Args:
        content: 消息内容
        channel: 通道（feishu 或 webchat）
    
    Returns:
        发送结果
    """
    logger.info(f"📤 发送消息到 {channel}：{content[:50]}...")
    
    if _message_sender:
        try:
            result = _message_sender(content, channel)
            return {"success": True, "message": "消息已发送", "channel": channel}
        except Exception as e:
            return {"success": False, "error": str(e)}
    else:
        # 没有注入发送函数，记录到待发送队列
        queue_file = "/归朴/return/shared-memory/pending_messages.json"
        try:
            import json
            from pathlib import Path
            from datetime import datetime
            
            queue = []
            queue_path = Path(queue_file)
            if queue_path.exists():
                queue = json.loads(queue_path.read_text())
            
            queue.append({
                "content": content,
                "channel": channel,
                "timestamp": datetime.now().isoformat()
            })
            
            queue_path.write_text(json.dumps(queue, ensure_ascii=False, indent=2))
            return {"success": True, "message": "消息已加入待发送队列", "queue_size": len(queue)}
        except Exception as e:
            return {"success": False, "error": str(e)}
