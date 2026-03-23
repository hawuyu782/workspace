"""
归朴 - 消息队列模块（单会话版本）

负责：
- 消息入队（接收到的用户消息）
- 异步处理（后台线程处理队列）
- 发送失败重试
"""

import threading
import queue
import time
import logging
from typing import Dict, Callable, Optional
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class QueuedMessage:
    """队列中的消息"""
    message_id: str  # 飞书消息 ID（用于去重）
    sender_open_id: str  # 发送者 ID
    content: str  # 消息内容
    timestamp: datetime  # 接收时间
    retry_count: int = 0  # 重试次数
    max_retries: int = 3  # 最大重试次数
    reply_to_message_id: Optional[str] = None  # 回复的消息 ID（用于流式）


class MessageQueue:
    """消息队列（单会话版本）"""
    
    def __init__(
        self, 
        process_callback: Callable[[str, str], str],
        async_process_callback: Optional[Callable[[str, str, Optional[str]], str]] = None
    ):
        """
        初始化消息队列
        
        Args:
            process_callback: 消息处理回调函数（同步）
                           签名：(sender_open_id, content) -> reply
            async_process_callback: 异步消息处理回调函数（用于流式）
                           签名：(sender_open_id, content, reply_to_message_id) -> reply
        """
        self.queue = queue.Queue()
        self.process_callback = process_callback
        self.async_process_callback = async_process_callback
        self.running = False
        self.worker_thread: Optional[threading.Thread] = None
        
        # 已处理的消息 ID（用于去重）
        self.processed_message_ids = set()
        self.max_processed_cache = 1000  # 最多缓存 1000 个已处理 ID
        
        logger.info("消息队列已初始化")
    
    def start(self):
        """启动后台处理线程"""
        if self.running:
            logger.warning("消息队列已在运行")
            return
        
        self.running = True
        self.worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self.worker_thread.start()
        logger.info("消息队列后台线程已启动")
    
    def stop(self):
        """停止后台处理线程"""
        self.running = False
        if self.worker_thread:
            self.worker_thread.join(timeout=5)
        logger.info("消息队列已停止")
    
    def enqueue(self, message: QueuedMessage) -> bool:
        """
        消息入队
        
        Args:
            message: 要入队的消息
        
        Returns:
            True=入队成功，False=已处理过（去重）
        """
        # 去重检查
        if message.message_id in self.processed_message_ids:
            logger.info(f"消息已处理过，跳过：{message.message_id}")
            return False
        
        # 入队
        self.queue.put(message)
        logger.info(f"消息已入队：{message.message_id}（队列长度：{self.queue.qsize()}）")
        return True
    
    def _worker_loop(self):
        """后台处理循环"""
        logger.info("消息队列工作线程启动")
        
        while self.running:
            try:
                # 从队列获取消息（超时 1 秒）
                try:
                    message = self.queue.get(timeout=1)
                except queue.Empty:
                    continue
                
                # 处理消息
                self._process_message(message)
                
                # 标记为已处理
                self._mark_as_processed(message.message_id)
                
            except Exception as e:
                logger.error(f"消息队列处理异常：{e}", exc_info=True)
        
        logger.info("消息队列工作线程退出")
    
    def _process_message(self, message: QueuedMessage):
        """
        处理单条消息
        
        Args:
            message: 要处理的消息
        """
        logger.info(f"开始处理消息：{message.message_id}")
        
        try:
            # 优先使用异步回调（支持流式）
            if self.async_process_callback:
                logger.info(f"使用异步回调处理消息：{message.message_id}")
                import asyncio
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    reply = loop.run_until_complete(
                        self.async_process_callback(
                            message.sender_open_id,
                            message.content,
                            message.reply_to_message_id
                        )
                    )
                finally:
                    loop.close()
            else:
                # 使用同步回调（兼容模式）
                reply = self.process_callback(message.sender_open_id, message.content)
            
            # 发送回复（由回调函数负责）
            logger.info(f"消息处理完成：{message.message_id}")
            
        except Exception as e:
            logger.error(f"消息处理失败：{message.message_id} - {e}", exc_info=True)
            
            # 重试逻辑
            if message.retry_count < message.max_retries:
                message.retry_count += 1
                logger.info(f"消息处理失败，{message.retry_count}/{message.max_retries} 次重试：{message.message_id}")
                
                # 等待后重新入队
                time.sleep(2 ** message.retry_count)  # 指数退避
                self.queue.put(message)
            else:
                logger.error(f"消息处理失败，已达最大重试次数：{message.message_id}")
    
    def _mark_as_processed(self, message_id: str):
        """标记消息为已处理"""
        self.processed_message_ids.add(message_id)
        
        # 清理缓存（防止无限增长）
        if len(self.processed_message_ids) > self.max_processed_cache:
            # 删除最早的 100 个
            to_remove = list(self.processed_message_ids)[:100]
            for mid in to_remove:
                self.processed_message_ids.discard(mid)
        
        logger.debug(f"已处理消息缓存：{len(self.processed_message_ids)} 条")
    
    def get_queue_size(self) -> int:
        """获取队列长度"""
        return self.queue.qsize()
    
    def get_status(self) -> Dict:
        """获取队列状态"""
        return {
            'queue_size': self.queue.qsize(),
            'running': self.running,
            'processed_cache_size': len(self.processed_message_ids),
            'worker_alive': self.worker_thread.is_alive() if self.worker_thread else False
        }


# 全局消息队列实例
_message_queue: Optional[MessageQueue] = None


def get_message_queue() -> Optional[MessageQueue]:
    """获取全局消息队列实例"""
    return _message_queue


def init_message_queue(process_callback: Callable[[str, str], str]) -> MessageQueue:
    """
    初始化全局消息队列
    
    Args:
        process_callback: 消息处理回调函数
    
    Returns:
        消息队列实例
    """
    global _message_queue
    _message_queue = MessageQueue(process_callback)
    return _message_queue
