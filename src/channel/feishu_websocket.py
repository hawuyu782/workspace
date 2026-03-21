#!/usr/bin/env python3
"""
归朴 - 飞书 WebSocket 消息接收器

基于飞书官方 SDK (lark-oapi) 的长连接消息接收实现。
"""

import lark_oapi as lark
from lark_oapi.api.im.v1 import P2ImMessageReceiveV1
from typing import Callable, Optional, Dict, Any
from loguru import logger
from dataclasses import dataclass
from datetime import datetime
import threading
import time
import json


@dataclass
class FeishuMessage:
    """飞书统一消息数据结构"""
    message_id: str
    chat_id: str
    sender_id: str
    sender_open_id: str
    content: str
    content_type: str
    chat_type: str
    create_time: datetime
    root_id: Optional[str] = None
    parent_id: Optional[str] = None
    mentions: Optional[list] = None


class FeishuWebSocketReceiver:
    """飞书长连接消息接收器"""
    
    def __init__(self, app_id: str, app_secret: str):
        self.app_id = app_id
        self.app_secret = app_secret
        self.message_callback: Optional[Callable[[FeishuMessage], None]] = None
        self.client: Optional[lark.ws.Client] = None
        self.running = False
        self._thread: Optional[threading.Thread] = None
        
        logger.info(f"飞书 WebSocket 接收器初始化完成：{self.app_id}")
    
    def register_message_handler(self, callback: Callable[[FeishuMessage], None]):
        self.message_callback = callback
        logger.info("消息处理回调已注册")
    
    def _parse_message(self, data) -> FeishuMessage:
        """解析飞书消息事件为归朴统一格式"""
        # 调试：打印实际数据结构
        logger.info(f"===== 解析飞书消息 =====")
        logger.info(f"data 类型：{type(data)}")
        logger.info(f"data.__dict__: {data.__dict__ if hasattr(data, '__dict__') else 'N/A'}")
        
        # 提取发送者信息
        sender_id = ""
        sender_open_id = ""
        
        if hasattr(data, 'sender') and data.sender:
            logger.info(f"data.sender: {data.sender}")
            if hasattr(data.sender, 'sender_id'):
                sender_id = data.sender.sender_id.user_id or ""
                sender_open_id = data.sender.sender_id.open_id or ""
        
        # 提取消息内容
        content = ""
        message_type = "text"
        chat_type = "p2p"
        create_time = datetime.now()
        message_id = ""
        chat_id = ""
        root_id = None
        parent_id = None
        mentions = None
        
        if hasattr(data, 'message') and data.message:
            logger.info(f"data.message: {data.message}")
            logger.info(f"data.message.__dict__: {data.message.__dict__ if hasattr(data.message, '__dict__') else 'N/A'}")
            
            if hasattr(data.message, 'message_id'):
                message_id = data.message.message_id or ""
            if hasattr(data.message, 'chat_id'):
                chat_id = data.message.chat_id or ""
            if hasattr(data.message, 'content'):
                content = data.message.content or ""
            if hasattr(data.message, 'message_type'):
                message_type = data.message.message_type or "text"
            if hasattr(data.message, 'chat_type'):
                chat_type = data.message.chat_type or "p2p"
            if hasattr(data.message, 'create_time'):
                try:
                    timestamp_ms = int(data.message.create_time)
                    create_time = datetime.fromtimestamp(timestamp_ms / 1000)
                except:
                    pass
            if hasattr(data.message, 'root_id'):
                root_id = data.message.root_id
            if hasattr(data.message, 'parent_id'):
                parent_id = data.message.parent_id
            if hasattr(data.message, 'mentions'):
                mentions = data.message.mentions
        
        # 解析消息内容（JSON 格式）
        if message_type == "text" and content:
            try:
                content_json = json.loads(content)
                content = content_json.get("text", content)
            except:
                pass
        
        logger.info(f"解析结果：message_id={message_id}, chat_id={chat_id}, sender_open_id={sender_open_id}, content={content[:50]}...")
        
        message = FeishuMessage(
            message_id=message_id,
            chat_id=chat_id,
            sender_id=sender_id,
            sender_open_id=sender_open_id,
            content=content,
            content_type=message_type,
            chat_type=chat_type,
            create_time=create_time,
            root_id=root_id,
            parent_id=parent_id,
            mentions=mentions
        )
        
        return message
    
    def _handle_message_v2(self, data):
        """处理 v2.0 版本的消息事件"""
        logger.info(f"收到飞书消息事件")
        
        try:
            message = self._parse_message(data)
            
            logger.info(
                f"收到消息：{message.message_id} | "
                f"聊天：{message.chat_id} | "
                f"发送者：{message.sender_open_id} | "
                f"类型：{message.chat_type} | "
                f"内容：{message.content[:50]}..."
            )
            
            if self.message_callback:
                self.message_callback(message)
            else:
                logger.warning("消息回调未注册，消息已忽略")
                
        except Exception as e:
            logger.error(f"消息处理失败：{e}", exc_info=True)
    
    def _handle_customized_event(self, data: lark.CustomizedEvent):
        """处理 v1.0 版本的自定义事件"""
        logger.debug(f"收到 v1.0 自定义事件")
        pass
    
    def _create_event_handler(self):
        """创建事件处理器"""
        event_handler = lark.EventDispatcherHandler.builder("", "") \
            .register_p2_im_message_receive_v1(self._handle_message_v2) \
            .register_p1_customized_event("message", self._handle_customized_event) \
            .build()
        
        logger.info("事件处理器创建成功")
        return event_handler
    
    def _connect_websocket(self):
        """建立 WebSocket 连接"""
        try:
            event_handler = self._create_event_handler()
            
            self.client = lark.ws.Client(
                app_id=self.app_id,
                app_secret=self.app_secret,
                event_handler=event_handler,
                log_level=lark.LogLevel.INFO
            )
            
            logger.info("WebSocket 客户端创建成功")
            
            self.running = True
            logger.info("启动飞书 WebSocket 连接...")
            self.client.start()
            
        except Exception as e:
            logger.error(f"WebSocket 连接失败：{e}", exc_info=True)
            self.running = False
    
    def start(self, blocking: bool = True):
        """启动 WebSocket 接收器"""
        if blocking:
            self._connect_websocket()
        else:
            self._thread = threading.Thread(target=self._connect_websocket, daemon=True)
            self._thread.start()
            logger.info("飞书 WebSocket 接收器已在后台启动")
    
    def stop(self):
        """停止 WebSocket 接收器"""
        self.running = False
        if self.client:
            self.client.close()
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("飞书 WebSocket 接收器已停止")
