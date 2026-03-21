"""
归朴核心集成 - WebChat 通道专用

⚠️ 注意：这个类是 WebChat 通道专用，不是通用核心！
- 对话路径硬编码为 'webchat'
- 附件路径硬编码为 'webchat'

如果要支持多通道，请使用 src/webchat_core.py 的 WebChatCore 类

集成归朴的核心功能：
- 对话管理（上下文）
- 关系管理（信任度/默契度）
- 心跳系统
- 模型调用
- 附件处理
"""

import os
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
from loguru import logger

# 归朴路径
GUIPU_BASE = Path('/归朴/return')
MEMORY_BASE = GUIPU_BASE / 'shared-memory'


class GuipuCore:
    """归朴核心集成（WebChat 通道专用）"""
    
    def __init__(self):
        self.memory_base = MEMORY_BASE
        # ⚠️ WebChat 专用路径
        self.conversations_dir = self.memory_base / 'conversations' / 'webchat'
        self.attachments_dir = self.memory_base / 'attachments' / 'webchat'
        self.heartbeat_dir = self.memory_base / 'heartbeat'
        
        # 确保目录存在
        self.conversations_dir.mkdir(parents=True, exist_ok=True)
        self.attachments_dir.mkdir(parents=True, exist_ok=True)
        self.heartbeat_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("归朴核心初始化完成")
    
    def process_message(self, user_id: str, message: str, session_history: List[Dict] = None, 
                       attachments: List[Dict] = None) -> Dict:
        """
        处理用户消息（集成归朴核心）
        
        Args:
            user_id: 用户 ID
            message: 消息文本
            session_history: 会话历史（用于上下文）
            attachments: 附件列表
        
        Returns:
            响应字典
        """
        logger.info(f"处理消息：{user_id} - {message[:50]}...")
        
        # 1. 触发心跳
        self._record_heartbeat(user_id, 'normal')
        
        # 2. 保存附件（如果有）
        saved_attachments = []
        if attachments:
            saved_attachments = self._save_attachments(user_id, attachments)
        
        # 3. 构建对话上下文
        context = self._build_context(session_history, saved_attachments)
        
        # 4. 调用模型
        response_text = self._call_model(user_id, message, context)
        
        # 5. 保存对话到 shared-memory
        self._save_conversation(user_id, message, response_text)
        
        # 6. 更新关系档案（简化版）
        self._update_relationship(user_id, 'conversation', len(message))
        
        return {
            'reply': response_text,
            'timestamp': datetime.now().isoformat(),
            'model': 'bailian/qwen3.5-plus',
            'attachments': saved_attachments,
            'context_length': len(context)
        }
    
    def _record_heartbeat(self, user_id: str, intensity: str = 'normal'):
        """记录心跳"""
        date_str = datetime.now().strftime('%Y-%m-%d')
        heartbeat_file = self.heartbeat_dir / f"{user_id}_{date_str}.json"
        
        heartbeat = {
            'timestamp': datetime.now().isoformat(),
            'channel': 'webchat',
            'intensity': intensity,
            'user_id': user_id
        }
        
        # 读取现有心跳
        heartbeats = []
        if heartbeat_file.exists():
            try:
                with open(heartbeat_file, 'r', encoding='utf-8') as f:
                    heartbeats = json.load(f)
            except:
                pass
        
        # 添加新心跳
        heartbeats.append(heartbeat)
        
        # 保存
        try:
            with open(heartbeat_file, 'w', encoding='utf-8') as f:
                json.dump(heartbeats, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存心跳失败：{e}")
        
        logger.debug(f"心跳记录：{user_id} - {intensity}")
    
    def _save_attachments(self, user_id: str, attachments: List[Dict]) -> List[Dict]:
        """
        保存附件
        
        Args:
            user_id: 用户 ID
            attachments: 附件列表（base64 或文件路径）
        
        Returns:
            保存后的附件信息
        """
        saved = []
        
        for i, attachment in enumerate(attachments):
            filename = f"{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{i}"
            
            # 根据类型保存
            if attachment.get('type') == 'image':
                # 保存图片
                file_path = self.attachments_dir / f"{filename}.jpg"
                # TODO: 解码 base64 并保存
                saved.append({
                    'id': filename,
                    'type': 'image',
                    'path': str(file_path),
                    'name': attachment.get('name', 'image.jpg'),
                    'size': attachment.get('size', 0),
                    'saved_at': datetime.now().isoformat()
                })
            elif attachment.get('type') == 'file':
                # 保存文件
                file_path = self.attachments_dir / f"{filename}.dat"
                saved.append({
                    'id': filename,
                    'type': 'file',
                    'path': str(file_path),
                    'name': attachment.get('name', 'file'),
                    'size': attachment.get('size', 0),
                    'saved_at': datetime.now().isoformat()
                })
        
        logger.info(f"保存 {len(saved)} 个附件")
        return saved
    
    def _build_context(self, session_history: List[Dict], attachments: List[Dict]) -> str:
        """
        构建对话上下文
        
        Args:
            session_history: 会话历史
            attachments: 附件信息
        
        Returns:
            上下文字符串
        """
        context_parts = []
        
        # 添加对话历史（最近 5 条）
        if session_history:
            context_parts.append("【对话历史】")
            for msg in session_history[-5:]:
                role = "用户" if msg.get('role') == 'user' else "助手"
                content = msg.get('content', '')[:100]  # 限制长度
                context_parts.append(f"{role}: {content}")
        
        # 添加附件信息
        if attachments:
            context_parts.append("\n【附件】")
            for att in attachments:
                if att['type'] == 'image':
                    context_parts.append(f"- 图片：{att['name']} (需要视觉理解)")
                else:
                    context_parts.append(f"- 文件：{att['name']}")
        
        return '\n'.join(context_parts)
    
    def _call_model(self, user_id: str, message: str, context: str) -> str:
        """
        调用模型生成响应
        
        Args:
            user_id: 用户 ID
            message: 用户消息
            context: 对话上下文
        
        Returns:
            模型响应文本
        """
        try:
            import requests
            import json
            
            # 构建完整的对话内容
            full_prompt = context + "\n\n用户：" + message + "\n助手："
            
            # 调用 MiniMax API
            api_key = os.getenv('MINIMAX_API_KEY', '')
            
            if not api_key:
                # 没有 API Key，使用备用方案
                logger.warning("未配置 MINIMAX_API_KEY，使用备用响应")
                return self._fallback_response(message, context)
            
            # 调用 MiniMax 官方 API（Anthropic 兼容格式）
            headers = {
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json'
            }
            
            # MiniMax Anthropic 兼容格式
            payload = {
                'model': 'MiniMax-M2.5',
                'messages': [
                    {'role': 'system', 'content': '你是归朴 AI 助手小爪，一个温暖、实用、靠谱的伙伴。你依托归朴系统运行，擅长记录和维护与用户的关系。'},
                    {'role': 'user', 'content': full_prompt}
                ],
                'max_tokens': 8192,
                'temperature': 0.7
            }
            
            response = requests.post(
                'https://api.minimaxi.com/anthropic/v1/messages',
                headers=headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                # MiniMax Anthropic 格式响应
                # 尝试多种格式解析
                reply = ''
                if 'content' in result:
                    # MiniMax 格式：content = [{type: 'thinking', ...}, {type: 'text', text: '...'}]
                    content = result['content']
                    if isinstance(content, list):
                        # 找 type='text' 的对象
                        for item in content:
                            if isinstance(item, dict) and item.get('type') == 'text':
                                reply = item.get('text', '')
                                break
                        # 如果没找到 text，尝试第一个元素
                        if not reply and len(content) > 0:
                            reply = content[0].get('text', str(content[0]))
                    elif isinstance(content, str):
                        reply = content
                elif 'response' in result:
                    reply = result['response']
                elif 'choices' in result:
                    # OpenAI 格式
                    reply = result['choices'][0]['message']['content']
                
                if reply:
                    logger.info(f"MiniMax 官方 API 调用成功：{len(reply)} 字符")
                    return reply
                else:
                    logger.error(f"MiniMax API 响应格式未知：{result}")
                    return self._fallback_response(message, context)
            else:
                logger.error(f"MiniMax 官方 API 调用失败：{response.status_code} - {response.text}")
                return self._fallback_response(message, context)
                
        except Exception as e:
            logger.error(f"模型调用异常：{e}")
            return self._fallback_response(message, context)
    
    def _fallback_response(self, message: str, context: str) -> str:
        """
        备用响应（当模型不可用时）
        
        Args:
            message: 用户消息
            context: 对话上下文
        
        Returns:
            备用响应文本
        """
        # 简单的关键词匹配 + 上下文感知
        
        # 检查是否有附件
        if '图片' in context or '图像' in context:
            return "我看到你上传了图片！🔍 视觉理解功能正在集成中，稍后我可以帮你分析图片内容。"
        
        elif '文件' in context or '文档' in context:
            return "你上传了文件！📄 文件分析功能正在集成中，稍后我可以帮你阅读和总结。"
        
        elif '你好' in message or '您好' in message:
            return "你好呀！我是小爪 🦞，归朴的 WebChat 通道已经集成了核心功能！我可以记住我们的对话，记录心跳，还能处理附件哦～"
        
        elif '心跳' in message:
            return "💓 心跳已记录！我们的每次对话都会被记录到 shared-memory 中。"
        
        elif '模型' in message or 'AI' in message:
            return "我使用的是 MiniMax-M2.5 模型（MiniMax 官方 API）！这是归朴的默认对话模型，专门用于日常对话和关系维护。"
        
        elif '今天' in message or '现在' in message:
            from datetime import datetime
            now = datetime.now().strftime('%Y年%m月%d日 %H:%M')
            return f"现在是 {now}。有什么我可以帮你的吗？"
        
        else:
            # 默认响应
            return f"收到你的消息：'{message[:100]}'\n\n（模型调用中... 如果持续看到这条消息，请检查 MINIMAX_API_KEY 是否配置）\n\n上下文长度：{len(context)} 字符"
    
    def _update_relationship(self, user_id: str, event_type: str, content_length: int):
        """
        更新关系档案
        
        Args:
            user_id: 用户 ID
            event_type: 事件类型（conversation/talk/milestone）
            content_length: 内容长度
        """
        # TODO: 集成归朴关系管理模块
        logger.debug(f"更新关系档案：{user_id} - {event_type}")
    
    def _save_conversation(self, user_id: str, user_message: str, ai_response: str):
        """
        保存对话到 shared-memory
        
        Args:
            user_id: 用户 ID
            user_message: 用户消息
            ai_response: AI 响应
        """
        date_str = datetime.now().strftime('%Y-%m-%d')
        conversation_file = self.conversations_dir / f"{user_id}_{date_str}.json"
        
        # 创建对话记录
        user_msg = {
            'id': f"msg_{datetime.now().timestamp()}_user",
            'role': 'user',
            'content': user_message,
            'timestamp': datetime.now().isoformat(),
            'metadata': {}
        }
        
        ai_msg = {
            'id': f"msg_{datetime.now().timestamp()}_ai",
            'role': 'assistant',
            'content': ai_response,
            'timestamp': datetime.now().isoformat(),
            'metadata': {'model': 'MiniMax-M2.5'}
        }
        
        # 读取现有对话
        conversations = []
        if conversation_file.exists():
            try:
                with open(conversation_file, 'r', encoding='utf-8') as f:
                    conversations = json.load(f)
            except Exception as e:
                logger.error(f"读取对话文件失败：{e}")
        
        # 添加新对话
        conversations.append({
            'session_id': 'webchat_session',
            'message': user_msg,
            'saved_at': datetime.now().isoformat()
        })
        conversations.append({
            'session_id': 'webchat_session',
            'message': ai_msg,
            'saved_at': datetime.now().isoformat()
        })
        
        # 保存
        try:
            with open(conversation_file, 'w', encoding='utf-8') as f:
                json.dump(conversations, f, ensure_ascii=False, indent=2)
            logger.info(f"保存对话：{user_id} - {len(conversations)} 条")
        except Exception as e:
            logger.error(f"保存对话失败：{e}")


# 导出
__all__ = ['GuipuCore']
