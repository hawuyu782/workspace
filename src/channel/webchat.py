"""
归朴 - WebChat 通道适配器

WebChat 是归朴的原生 Web 对话通道，提供：
- 实时 Web 对话界面
- 会话管理（支持多用户）
- 对话历史持久化
- 作为其他通道的保底备份

使用场景：
- 其他通道（Mattermost、飞书）故障时的备用通道
- 直接通过浏览器访问归朴
- 开发和调试
"""

import os
import json
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from pathlib import Path
from loguru import logger


class WebChatChannel:
    """WebChat 通道适配器"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化 WebChat 通道
        
        Args:
            config: WebChat 配置字典
        """
        self.config = config
        self.sessions: Dict[str, Dict] = {}  # 会话管理
        self.session_timeout = config.get('session', {}).get('timeout_minutes', 30)
        self.max_history = config.get('session', {}).get('max_history', 50)
        
        # 对话历史存储路径
        self.memory_base = config.get('paths', {}).get('memory', '/归朴/return/shared-memory')
        self.conversations_dir = Path(self.memory_base) / 'conversations' / 'webchat'
        self.conversations_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"WebChat 通道初始化完成，会话超时：{self.session_timeout}分钟")
    
    def create_session(self, user_id: str = None) -> str:
        """
        创建新会话
        
        Args:
            user_id: 用户 ID（可选，自动生成）
        
        Returns:
            session_id: 会话 ID
        """
        session_id = str(uuid.uuid4())
        user_id = user_id or f"user_{session_id[:8]}"
        
        self.sessions[session_id] = {
            'user_id': user_id,
            'created_at': datetime.now(),
            'last_activity': datetime.now(),
            'messages': [],
            'metadata': {
                'channel': 'webchat',
                'user_agent': '',
                'ip_address': ''
            }
        }
        
        logger.info(f"创建 WebChat 会话：{session_id[:8]}... (用户：{user_id})")
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """
        获取会话信息
        
        Args:
            session_id: 会话 ID
        
        Returns:
            会话信息，如果不存在或已过期则返回 None
        """
        if session_id not in self.sessions:
            return None
        
        session = self.sessions[session_id]
        
        # 检查会话是否过期
        if datetime.now() - session['last_activity'] > timedelta(minutes=self.session_timeout):
            logger.info(f"会话 {session_id[:8]}... 已过期，删除")
            del self.sessions[session_id]
            return None
        
        return session
    
    def send_text(self, session_id: str, text: str, metadata: Dict = None) -> Dict:
        """
        发送文本消息（用户 → 归朴）
        
        Args:
            session_id: 会话 ID
            text: 消息文本
            metadata: 额外元数据
        
        Returns:
            消息记录
        """
        session = self.get_session(session_id)
        if not session:
            # 会话不存在或已过期，创建新会话
            session_id = self.create_session()
            session = self.sessions[session_id]
        
        # 更新会话活动时间
        session['last_activity'] = datetime.now()
        
        # 创建消息记录
        message = {
            'id': str(uuid.uuid4()),
            'role': 'user',
            'content': text,
            'timestamp': datetime.now().isoformat(),
            'metadata': metadata or {}
        }
        
        # 添加到会话历史
        session['messages'].append(message)
        
        # 限制历史记录数量
        if len(session['messages']) > self.max_history:
            session['messages'] = session['messages'][-self.max_history:]
        
        # 持久化到 shared-memory
        self._save_conversation(session_id, message)
        
        logger.debug(f"WebChat 收到消息：{session_id[:8]}... - {text[:50]}...")
        
        return {
            'session_id': session_id,
            'message_id': message['id'],
            'timestamp': message['timestamp']
        }
    
    def receive_response(self, session_id: str, response_text: str, metadata: Dict = None) -> Dict:
        """
        接收归朴的响应（归朴 → 用户）
        
        Args:
            session_id: 会话 ID
            response_text: 响应文本
            metadata: 额外元数据（如使用的模型）
        
        Returns:
            消息记录
        """
        session = self.get_session(session_id)
        if not session:
            raise ValueError(f"会话不存在：{session_id}")
        
        # 更新会话活动时间
        session['last_activity'] = datetime.now()
        
        # 创建响应记录
        message = {
            'id': str(uuid.uuid4()),
            'role': 'assistant',
            'content': response_text,
            'timestamp': datetime.now().isoformat(),
            'metadata': metadata or {}
        }
        
        # 添加到会话历史
        session['messages'].append(message)
        
        # 限制历史记录数量
        if len(session['messages']) > self.max_history:
            session['messages'] = session['messages'][-self.max_history:]
        
        # 持久化到 shared-memory
        self._save_conversation(session_id, message)
        
        logger.debug(f"WebChat 发送响应：{session_id[:8]}... - {response_text[:50]}...")
        
        return {
            'session_id': session_id,
            'message_id': message['id'],
            'timestamp': message['timestamp']
        }
    
    def get_history(self, session_id: str, limit: int = 50) -> List[Dict]:
        """
        获取会话历史（内存中）
        
        Args:
            session_id: 会话 ID
            limit: 最大返回数量
        
        Returns:
            消息列表（按时间正序）
        """
        session = self.get_session(session_id)
        if not session:
            return []
        
        messages = session['messages'][-limit:]
        return messages
    
    def load_user_history(self, user_id: str, date: str = None, limit: int = 50) -> List[Dict]:
        """
        从 shared-memory 加载用户历史对话
        
        Args:
            user_id: 用户 ID
            date: 日期（YYYY-MM-DD），默认今天
            limit: 最大返回数量
        
        Returns:
            消息列表（按时间正序）
        """
        from datetime import datetime
        
        if not date:
            date = datetime.now().strftime('%Y-%m-%d')
        
        # 读取对话文件
        conversation_file = self.conversations_dir / f"{user_id}_{date}.json"
        
        if not conversation_file.exists():
            return []
        
        try:
            with open(conversation_file, 'r', encoding='utf-8') as f:
                conversations = json.load(f)
            
            # 提取消息
            messages = []
            for conv in conversations[-limit:]:
                msg = conv.get('message', {})
                if msg:
                    messages.append(msg)
            
            logger.info(f"加载用户 {user_id} 的历史对话：{len(messages)} 条")
            return messages
            
        except Exception as e:
            logger.error(f"加载对话历史失败：{e}")
            return []
    
    def send_emoji(self, session_id: str, message_id: str, emoji: str) -> bool:
        """
        发送表情反应（WebChat 暂不支持，返回 True 表示成功）
        
        Args:
            session_id: 会话 ID
            message_id: 消息 ID
            emoji: 表情符号
        
        Returns:
            是否成功
        """
        # WebChat 暂不支持表情反应，但不报错
        logger.debug(f"WebChat 表情反应（暂不实现）：{emoji}")
        return True
    
    def _save_conversation(self, session_id: str, message: Dict):
        """
        保存对话到 shared-memory
        
        Args:
            session_id: 会话 ID
            message: 消息记录
        """
        session = self.sessions.get(session_id)
        if not session:
            return
        
        user_id = session['user_id']
        date_str = datetime.now().strftime('%Y-%m-%d')
        
        # 按日期存储对话
        conversation_file = self.conversations_dir / f"{user_id}_{date_str}.json"
        
        # 读取现有对话
        conversations = []
        if conversation_file.exists():
            try:
                with open(conversation_file, 'r', encoding='utf-8') as f:
                    conversations = json.load(f)
            except Exception as e:
                logger.error(f"读取对话文件失败：{e}")
        
        # 添加新消息
        conversations.append({
            'session_id': session_id,
            'message': message,
            'saved_at': datetime.now().isoformat()
        })
        
        # 保存
        try:
            with open(conversation_file, 'w', encoding='utf-8') as f:
                json.dump(conversations, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存对话文件失败：{e}")
    
    def cleanup_expired_sessions(self):
        """清理过期的会话"""
        expired = []
        now = datetime.now()
        
        for session_id, session in self.sessions.items():
            if now - session['last_activity'] > timedelta(minutes=self.session_timeout):
                expired.append(session_id)
        
        for session_id in expired:
            del self.sessions[session_id]
            logger.info(f"清理过期会话：{session_id[:8]}...")
        
        if expired:
            logger.info(f"清理了 {len(expired)} 个过期会话")
    
    def get_stats(self) -> Dict:
        """
        获取通道统计信息
        
        Returns:
            统计信息字典
        """
        total_sessions = len(self.sessions)
        total_messages = sum(len(s['messages']) for s in self.sessions.values())
        
        return {
            'active_sessions': total_sessions,
            'total_messages': total_messages,
            'avg_messages_per_session': total_messages / total_sessions if total_sessions > 0 else 0,
            'memory_dir': str(self.conversations_dir)
        }


# 导出
__all__ = ['WebChatChannel']
