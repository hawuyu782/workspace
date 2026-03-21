#!/usr/bin/env python3
"""
归朴 - 飞书会话管理器

负责管理飞书会话（DM/群聊/主题），生成会话键，加载历史对话。
参考 OpenClaw 的会话管理设计。
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger
import json
from pathlib import Path


@dataclass
class SessionData:
    """会话数据"""
    session_key: str
    chat_type: str  # p2p, group
    chat_id: str
    sender_id: str
    sender_open_id: str
    created_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)
    message_count: int = 0
    parent_peer: Optional[Dict] = None  # 父会话（主题会话的群聊）


class FeishuSessionManager:
    """
    飞书会话管理器
    
    职责：
    1. 生成会话键（session key）
    2. 管理会话状态
    3. 加载历史对话
    4. 会话持久化
    """
    
    def __init__(self, memory_dir: str = "/归朴/return/shared-memory/conversations"):
        """
        初始化会话管理器
        
        Args:
            memory_dir: 会话数据存储目录
        """
        self.memory_dir = Path(memory_dir)
        self.sessions: Dict[str, SessionData] = {}  # session_key -> SessionData
        self._ensure_dirs_exist()
        
        logger.info(f"飞书会话管理器初始化完成：{self.memory_dir}")
    
    def _ensure_dirs_exist(self):
        """确保目录存在"""
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        (self.memory_dir / "feishu").mkdir(exist_ok=True)
    
    def get_session_key(
        self,
        chat_type: str,
        chat_id: str,
        sender_id: str,
        root_id: Optional[str] = None,
        group_session_scope: str = "group"
    ) -> str:
        """
        生成会话键
        
        Args:
            chat_type: 聊天类型（p2p, group）
            chat_id: 聊天 ID
            sender_id: 发送者 ID
            root_id: 主题根消息 ID（可选）
            group_session_scope: 群聊会话作用域
            
        Returns:
            str: 会话键
            
        会话键格式：
        - DM: feishu:ou_xxxxxxxxxxxxx
        - 群聊：feishu:oc_xxxxxxxxxxxxx
        - 群聊 + 发送者：feishu:oc_xxx:sender:ou_xxx
        - 群聊 + 主题：feishu:oc_xxx:topic:message_id
        - 群聊 + 主题 + 发送者：feishu:oc_xxx:topic:message_id:sender:ou_xxx
        """
        if chat_type == "p2p":
            # DM 会话：feishu:ou_xxx
            return f"feishu:{sender_id}"
        
        elif chat_type == "group":
            # 群聊会话
            if group_session_scope == "group":
                # 整个群聊一个会话
                return f"feishu:{chat_id}"
            
            elif group_session_scope == "group_sender":
                # 按发送者分会话
                return f"feishu:{chat_id}:sender:{sender_id}"
            
            elif group_session_scope == "group_topic":
                # 按主题分会话
                if root_id:
                    return f"feishu:{chat_id}:topic:{root_id}"
                else:
                    return f"feishu:{chat_id}"
            
            elif group_session_scope == "group_topic_sender":
                # 按主题 + 发送者分会话
                if root_id:
                    return f"feishu:{chat_id}:topic:{root_id}:sender:{sender_id}"
                else:
                    return f"feishu:{chat_id}:sender:{sender_id}"
        
        # 默认返回群聊 ID
        return f"feishu:{chat_id}"
    
    def get_or_create_session(
        self,
        session_key: str,
        chat_type: str,
        chat_id: str,
        sender_id: str,
        sender_open_id: str,
        parent_peer: Optional[Dict] = None
    ) -> SessionData:
        """
        获取或创建会话
        
        Args:
            session_key: 会话键
            chat_type: 聊天类型
            chat_id: 聊天 ID
            sender_id: 发送者 ID
            sender_open_id: 发送者 open_id
            parent_peer: 父会话信息
            
        Returns:
            SessionData: 会话数据
        """
        if session_key in self.sessions:
            # 会话已存在，更新活动时间
            session = self.sessions[session_key]
            session.last_activity = datetime.now()
            session.message_count += 1
            return session
        
        # 创建新会话
        session = SessionData(
            session_key=session_key,
            chat_type=chat_type,
            chat_id=chat_id,
            sender_id=sender_id,
            sender_open_id=sender_open_id,
            parent_peer=parent_peer
        )
        
        self.sessions[session_key] = session
        logger.info(f"创建新会话：{session_key}")
        
        return session
    
    def load_history(
        self,
        session_key: str,
        limit: int = 300
    ) -> List[Dict[str, Any]]:
        """
        加载历史对话
        
        Args:
            session_key: 会话键
            limit: 加载数量限制
            
        Returns:
            List[Dict]: 历史对话列表
        """
        # 会话文件路径
        session_file = self.memory_dir / "feishu" / f"{session_key.replace(':', '_')}.json"
        
        if not session_file.exists():
            logger.debug(f"会话文件不存在：{session_file}")
            return []
        
        try:
            with open(session_file, 'r', encoding='utf-8') as f:
                history = json.load(f)
            
            # 限制数量
            history = history[-limit:]
            
            logger.info(f"加载会话历史：{session_key} ({len(history)} 条)")
            return history
            
        except Exception as e:
            logger.error(f"加载会话历史失败：{e}")
            return []
    
    def save_message(
        self,
        session_key: str,
        message: Dict[str, Any]
    ):
        """
        保存消息到会话历史
        
        Args:
            session_key: 会话键
            message: 消息数据
        """
        session_file = self.memory_dir / "feishu" / f"{session_key.replace(':', '_')}.json"
        
        # 加载现有历史
        history = self.load_history(session_key, limit=1000)
        
        # 添加新消息
        history.append(message)
        
        # 限制保存数量（保留最近 1000 条）
        history = history[-1000:]
        
        # 保存到文件
        try:
            with open(session_file, 'w', encoding='utf-8') as f:
                json.dump(history, f, ensure_ascii=False, indent=2)
            
            logger.debug(f"消息已保存：{session_key}")
            
        except Exception as e:
            logger.error(f"保存消息失败：{e}")
    
    def get_session_info(self, session_key: str) -> Optional[SessionData]:
        """
        获取会话信息
        
        Args:
            session_key: 会话键
            
        Returns:
            Optional[SessionData]: 会话数据（不存在返回 None）
        """
        return self.sessions.get(session_key)
    
    def list_sessions(self) -> List[str]:
        """
        列出所有会话键
        
        Returns:
            List[str]: 会话键列表
        """
        return list(self.sessions.keys())
    
    def clear_session(self, session_key: str) -> bool:
        """
        清空会话
        
        Args:
            session_key: 会话键
            
        Returns:
            bool: 成功 True，失败 False
        """
        if session_key in self.sessions:
            del self.sessions[session_key]
        
        session_file = self.memory_dir / "feishu" / f"{session_key.replace(':', '_')}.json"
        if session_file.exists():
            session_file.unlink()
        
        logger.info(f"会话已清空：{session_key}")
        return True


# ===== 便捷函数 =====

def create_feishu_session_manager(memory_dir: str = "/归朴/return/shared-memory/conversations") -> FeishuSessionManager:
    """
    创建飞书会话管理器
    
    Args:
        memory_dir: 会话数据存储目录
        
    Returns:
        FeishuSessionManager: 会话管理器实例
    """
    return FeishuSessionManager(memory_dir)


# ===== 使用示例 =====

if __name__ == "__main__":
    # 创建会话管理器
    manager = create_feishu_session_manager()
    
    # 生成会话键
    session_key = manager.get_session_key(
        chat_type="p2p",
        chat_id="",
        sender_id="ou_xxxxxxxxxxxxx"
    )
    print(f"DM 会话键：{session_key}")
    
    session_key = manager.get_session_key(
        chat_type="group",
        chat_id="oc_xxxxxxxxxxxxx",
        sender_id="ou_xxxxxxxxxxxxx",
        group_session_scope="group"
    )
    print(f"群聊会话键：{session_key}")
    
    # 获取或创建会话
    session = manager.get_or_create_session(
        session_key=session_key,
        chat_type="group",
        chat_id="oc_xxx",
        sender_id="ou_xxx",
        sender_open_id="ou_xxx"
    )
    print(f"会话信息：{session}")
    
    # 保存消息
    manager.save_message(session_key, {
        "message_id": "msg_xxx",
        "content": "测试消息",
        "sender": "ou_xxx",
        "timestamp": datetime.now().isoformat()
    })
    
    # 加载历史
    history = manager.load_history(session_key, limit=10)
    print(f"历史消息：{len(history)} 条")
