#!/usr/bin/env python3
"""
归朴 - 飞书通道启动脚本（WebSocket 长连接版）

📌 说明：
- 这是飞书通道的唯一实现（HTTP 轮询版已弃用）
- 使用 WebSocket 长连接，实时接收消息
- 独立进程运行，不通过通道工厂

启动方式：
```bash
cd /归朴/return/src/channel
python3 start_feishu.py
```

配置：
- 配置文件：config/feishu.yaml
- App ID/Secret：从飞书开放平台获取

修复记录 (2026-03-19)：
- 删除消息去重机制（小云决定）
- 修复通道耦合问题（支持 channel 参数）
- 添加消息去重（基于 message_id，24 小时 TTL）
- 添加 think 标签过滤
"""

import sys
import time
import yaml
import json
from pathlib import Path
from loguru import logger

import lark_oapi as lark
from lark_oapi.api.im.v1 import P2ImMessageReceiveV1, CreateMessageRequest, CreateMessageRequestBody

# ===== 消息去重模块 =====
DEDUP_FILE = Path('/tmp/feishu_dedup.json')
DEDUP_TTL_SECONDS = 24 * 60 * 60  # 24 小时
seen_messages = {}

def load_dedup():
    """加载去重记录"""
    global seen_messages
    if DEDUP_FILE.exists():
        try:
            with open(DEDUP_FILE, 'r') as f:
                seen_messages = json.load(f)
            # 清理过期记录
            now = time.time()
            expired = [k for k, v in seen_messages.items() if now - v > DEDUP_TTL_SECONDS]
            for k in expired:
                del seen_messages[k]
            if expired:
                save_dedup()
        except:
            seen_messages = {}

def save_dedup():
    """保存去重记录"""
    try:
        with open(DEDUP_FILE, 'w') as f:
            json.dump(seen_messages, f)
    except:
        pass

def is_duplicate(message_id: str) -> bool:
    """检查消息是否已处理"""
    now = time.time()
    
    if message_id in seen_messages:
        # 检查是否过期
        if now - seen_messages[message_id] > DEDUP_TTL_SECONDS:
            del seen_messages[message_id]
            return False
        return True
    
    # 记录新消息
    seen_messages[message_id] = now
    save_dedup()
    return False

# 启动时加载去重记录
load_dedup()
# ===== 去重模块结束 =====

# 添加归朴路径
sys.path.insert(0, str(Path(__file__).parent))  # src 目录
sys.path.insert(0, str(Path(__file__).parent.parent))

# 配置日志
logger.add(
    Path(__file__).parent.parent / 'logs' / 'feishu.log',
    rotation="10 MB",
    retention="30 days",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
)

# 导入消息队列
from channel.message_queue import MessageQueue, QueuedMessage

# 导入流式卡片模块
from channel.streaming_card import FeishuStreamingSession, stream_feishu_message
import asyncio

# 全局变量
feishu_config = {}
message_queue: MessageQueue = None
client = None
core = None  # 归朴核心单例

def load_config():
    """加载配置"""
    config_path = Path(__file__).parent.parent.parent / 'config' / 'feishu.yaml'
    
    if not config_path.exists():
        logger.error(f"配置文件不存在：{config_path}")
        sys.exit(1)
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    # 支持嵌套和扁平两种配置格式
    if 'channels' in config and 'feishu' in config['channels']:
        return config['channels']['feishu']
    else:
        return config.get('feishu', config)

def send_text_message(chat_id: str, text: str, receive_id_type: str = "open_id", max_length: int = 4000):
    """
    发送文本消息（支持长消息分割）
    
    Args:
        chat_id: 接收者 ID
        text: 消息内容
        receive_id_type: ID 类型（open_id/user_id）
        max_length: 单条消息最大长度（飞书限制 4096，留余量设 4000）
    """
    global client
    
    if not client:
        logger.error("API Client 未初始化")
        return None
    
    # 如果消息太长，分割成多条发送
    if len(text) > max_length:
        # 计算需要分成几条
        total_parts = (len(text) + max_length - 1) // max_length
        logger.info(f"消息过长（{len(text)}字符），分割成{total_parts}条发送")
        
        message_ids = []
        for i in range(total_parts):
            start = i * max_length
            end = min((i + 1) * max_length, len(text))
            part_text = text[start:end]
            
            # 添加分条标记
            if total_parts > 1:
                part_text = f"（{i+1}/{total_parts}）{part_text}"
            
            # 发送单条
            message_id = _send_single_message(chat_id, part_text, receive_id_type)
            if message_id:
                message_ids.append(message_id)
            
            # 避免发送太快（每条间隔 0.3 秒）
            if i < total_parts - 1:
                time.sleep(0.3)
        
        return message_ids[0] if message_ids else None
    else:
        # 短消息，直接发送
        return _send_single_message(chat_id, text, receive_id_type)


def _send_single_message(chat_id: str, text: str, receive_id_type: str = "open_id"):
    """发送单条消息（内部函数）"""
    try:
        logger.info(f"发送消息到 {chat_id} ({receive_id_type}): {text[:50]}...")
        
        # 构造请求对象（官方示例方式）
        request = CreateMessageRequest.builder() \
            .receive_id_type(receive_id_type) \
            .request_body(CreateMessageRequestBody.builder()
                          .receive_id(chat_id)
                          .msg_type("text")
                          .content(json.dumps({"text": text}))
                          .build()) \
            .build()
        
        # 发起请求
        response = client.im.v1.message.create(request)
        
        # 处理返回
        if not response.success():
            logger.error(f"消息发送失败：{response.code} - {response.msg}")
            return None
        
        message_id = response.data.message_id
        logger.info(f"消息发送成功：{message_id}")
        return message_id
        
    except Exception as e:
        logger.error(f"消息发送异常：{e}", exc_info=True)
        return None

def handle_message(data: P2ImMessageReceiveV1):
    """处理接收到的消息（官方示例方式）"""
    
    # 提取 message_id 用于去重
    event_data = getattr(data, 'event', None)
    message_id = ""
    if event_data and hasattr(event_data, 'message') and event_data.message:
        message_id = getattr(event_data.message, 'message_id', '') or ""
    
    # 去重检查
    if message_id and is_duplicate(message_id):
        logger.info(f"跳过重复消息：{message_id}")
        return
    
    logger.info(f"===== 收到飞书消息 =====")
    
    try:
        # 提取消息数据 - v2.0 结构：data.event.message
        message_id_extract = ""
        chat_id = ""
        sender_open_id = ""
        content = ""
        chat_type = "p2p"
        
        # 关键修复：v2.0 事件数据在 data.event 里！
        event_data = getattr(data, 'event', None)
        
        if event_data:
            # 从 event 中提取 message
            if hasattr(event_data, 'message') and event_data.message:
                message_id = getattr(event_data.message, 'message_id', '') or ""
                chat_id = getattr(event_data.message, 'chat_id', '') or ""
                content = getattr(event_data.message, 'content', '') or ""
                chat_type = getattr(event_data.message, 'chat_type', 'p2p')
                
                # 解析文本内容
                if content:
                    try:
                        content_json = json.loads(content)
                        content = content_json.get('text', content)
                    except:
                        pass
            
            # 从 event 中提取 sender
            if hasattr(event_data, 'sender') and event_data.sender:
                if hasattr(event_data.sender, 'sender_id'):
                    sender_open_id = getattr(event_data.sender.sender_id, 'open_id', '') or ""
        
        logger.info(f"解析结果：message_id={message_id}, chat_id={chat_id}, sender_open_id={sender_open_id}")
        logger.info(f"消息内容：{content[:100]}...")
        
        # 消息入队（异步处理）
        global message_queue, core, ENABLE_STREAMING
        
        if sender_open_id and message_queue:
            # 创建队列消息
            queued_msg = QueuedMessage(
                message_id=message_id,
                sender_open_id=sender_open_id,
                content=content,
                timestamp=datetime.now()
            )
            
            # 入队
            if message_queue.enqueue(queued_msg):
                logger.info(f"消息已入队，等待处理（队列长度：{message_queue.get_queue_size()}）")
            else:
                logger.info(f"消息已处理过，跳过入队")
        else:
            if not sender_open_id:
                logger.error("无法获取 sender_open_id，无法回复")
            if not message_queue:
                logger.error("消息队列未初始化，直接处理消息")
                # 降级：直接处理（兼容模式）
                if core is None:
                    import sys
                    sys.path.insert(0, str(Path(__file__).parent))  # src 目录
                    sys.path.insert(0, str(Path(__file__).parent.parent))
                    from webchat_core import WebChatCore
                    core = WebChatCore(user_id='feishu_xiaoyun', channel='feishu')
                    logger.info("归朴核心已初始化（飞书通道）")
                
                # 支持流式处理
                if ENABLE_STREAMING:
                    logger.info("使用流式模式处理消息...")
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    try:
                        reply = loop.run_until_complete(
                            process_message_callback_streaming(
                                sender_open_id=sender_open_id,
                                content=content
                            )
                        )
                    finally:
                        loop.close()
                else:
                    # 普通文本模式
                    result = core.process_message(message=content, context=None)
                    reply = result.get('reply', f'🦞 归朴收到：{content}')
                    
                    from model_caller import filter_model_output
                    reply = filter_model_output(reply)
                    
                    # 空回复保护（工具调用场景下不检查长度）
                    if not reply or (len(reply.strip()) < 5 and 'tool_calls' not in result):
                        reply = "🦞 我收到你的消息了，但思考过程出了点问题～让我再试试！"
                        logger.warning(f"模型返回空回复，使用默认回复：{reply}")
                    
                    send_text_message(sender_open_id, reply, receive_id_type="open_id")
                
                logger.info(f"已回复：{reply[:100]}...")
            
    except Exception as e:
        logger.error(f"消息处理失败：{e}", exc_info=True)

import os
from datetime import datetime

# 归朴核心单例
core = None

# 流式开关（可通过配置控制）
ENABLE_STREAMING = True

async def process_message_callback_streaming(
    sender_open_id: str, 
    content: str
) -> str:
    """
    异步消息处理回调函数（支持流式输出）
    
    Args:
        sender_open_id: 发送者 ID
        content: 消息内容
    
    Returns:
        回复内容
    """
    global core, client, feishu_config
    
    try:
        # 初始化归朴核心（如果还没初始化）
        if core is None:
            import sys
            sys.path.insert(0, str(Path(__file__).parent))
            sys.path.insert(0, str(Path(__file__).parent.parent))
            from webchat_core import WebChatCore
            core = WebChatCore(user_id='feishu_xiaoyun', channel='feishu')
            logger.info("归朴核心已初始化（飞书通道）")
        
        # 创建流式会话
        session = FeishuStreamingSession(
            client=client,
            app_id=feishu_config.get('app_id', ''),
            app_secret=feishu_config.get('app_secret', ''),
            domain='feishu'
        )
        
        # 开始流式（发送"正在思考"卡片）
        await session.start(
            receive_id=sender_open_id,
            receive_id_type="open_id",
            header_title="归朴助手 🦞"
        )
        
        # 处理消息（同步调用，需要在线程池中运行）
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None, 
            lambda: core.process_message(message=content, context=None)
        )
        
        reply = result.get('reply', f'🦞 归朴收到：{content}')
        
        # 过滤 think 标签
        from model_caller import filter_model_output
        reply = filter_model_output(reply)
        
        # 空回复保护（工具调用场景下不检查长度，因为模型可能先返回短句再执行工具）
        if not reply or (len(reply.strip()) < 5 and 'tool_calls' not in result):
            reply = "🦞 我收到你的消息了，但思考过程出了点问题～让我再试试！"
            logger.warning(f"模型返回空回复，使用默认回复：{reply}")
        
        # 流式更新卡片内容（模拟打字机效果）- 速度提升 2 倍
        chunk_size = 6  # 每次 6 个字符（原 3 个）
        for i in range(0, len(reply), chunk_size):
            chunk = reply[i:i+chunk_size]
            await session.update(chunk)
            await asyncio.sleep(0.01)  # 10ms 延迟（原 20ms）
        
        # 关闭流式
        await session.close(reply)
        
        logger.info(f"流式回复完成：{reply[:50]}...")
        return reply
        
    except Exception as e:
        logger.error(f"流式消息处理失败：{e}", exc_info=True)
        # 降级到普通文本回复
        try:
            if 'session' in locals():
                await session.close("❌ 出错了，请稍后再试～")
        except:
            pass
        
        # 使用普通文本回复
        reply = f"🦞 归朴收到：{content}"
        send_text_message(sender_open_id, reply, receive_id_type="open_id")
        return reply


def process_message_callback(sender_open_id: str, content: str) -> str:
    """
    消息处理回调函数（消息队列调用）
    
    Args:
        sender_open_id: 发送者 ID
        content: 消息内容
    
    Returns:
        回复内容
    """
    global core
    
    try:
        # 初始化归朴核心（如果还没初始化）
        if core is None:
            import sys
            sys.path.insert(0, str(Path(__file__).parent))
            sys.path.insert(0, str(Path(__file__).parent.parent))
            from webchat_core import WebChatCore
            core = WebChatCore(user_id='feishu_xiaoyun', channel='feishu')
            logger.info("归朴核心已初始化（飞书通道）")
        
        # 处理消息
        result = core.process_message(message=content, context=None)
        reply = result.get('reply', f'🦞 归朴收到：{content}')
        
        # 过滤 think 标签
        from model_caller import filter_model_output
        reply = filter_model_output(reply)
        
        # 空回复保护
        if not reply or len(reply.strip()) < 5:
            reply = "🦞 我收到你的消息了，但思考过程出了点问题～让我再试试！"
            logger.warning(f"模型返回空回复，使用默认回复：{reply}")
        
        # 发送回复
        send_text_message(sender_open_id, reply, receive_id_type="open_id")
        logger.info(f"已回复：{reply[:100]}...")
        
        return reply
        
    except Exception as e:
        logger.error(f"消息处理失败：{e}", exc_info=True)
        # 降级回复
        reply = f"🦞 归朴收到：{content}"
        send_text_message(sender_open_id, reply, receive_id_type="open_id")
        return reply


def check_existing_process():
    """检查是否已有进程在运行（使用文件锁）"""
    import fcntl
    pid_file = '/tmp/feishu_channel.lock'
    
    # 打开（或创建）锁文件
    lock_fd = open(pid_file, 'w')
    
    # 尝试获取独占锁（非阻塞）
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        logger.info(f"获取进程锁成功 (PID={os.getpid()})")
    except BlockingIOError:
        logger.error("已有进程在运行，无法获取锁，退出")
        sys.exit(1)
    
    # 写入 PID
    lock_fd.write(str(os.getpid()))
    lock_fd.flush()

def main():
    """主函数"""
    global feishu_config, client, message_queue
    
    # 检查重复进程
    check_existing_process()
    
    logger.info("=" * 60)
    logger.info("归朴 - 飞书通道启动（官方指南版）")
    logger.info("=" * 60)
    
    # 1. 加载配置
    feishu_config = load_config()
    
    app_id = feishu_config.get('app_id', '')
    app_secret = feishu_config.get('app_secret', '')
    
    logger.info(f"App ID: {app_id}")
    logger.info(f"DM 策略：{feishu_config.get('dm_policy')}")
    
    # 2. 初始化消息队列（支持流式）
    message_queue = MessageQueue(
        process_callback=process_message_callback,
        async_process_callback=process_message_callback_streaming
    )
    message_queue.start()
    logger.info(f"消息队列已启动（流式模式：{'启用' if ENABLE_STREAMING else '禁用'}）")
    
    # 3. 创建 API Client（官方示例方式）
    client = lark.Client.builder() \
        .app_id(app_id) \
        .app_secret(app_secret) \
        .log_level(lark.LogLevel.INFO) \
        .build()
    
    logger.info("API Client 创建成功")
    
    # 4. 创建事件处理器（官方示例方式）
    event_handler = lark.EventDispatcherHandler.builder("", "") \
        .register_p2_im_message_receive_v1(handle_message) \
        .build()
    
    logger.info("事件处理器创建成功")
    
    # 5. 创建 WebSocket 客户端（官方示例方式）
    ws_client = lark.ws.Client(
        app_id=app_id,
        app_secret=app_secret,
        event_handler=event_handler,
        log_level=lark.LogLevel.INFO
    )
    
    logger.info("WebSocket 客户端创建成功")
    
    # 6. 启动（阻塞）
    logger.info("启动飞书 WebSocket 连接...")
    logger.info("归朴飞书通道运行中...（按 Ctrl+C 停止）")
    logger.info("=" * 60)
    
    try:
        ws_client.start()
    except KeyboardInterrupt:
        logger.info("收到停止信号...")
        if message_queue:
            message_queue.stop()
        logger.info("归朴飞书通道已停止")

if __name__ == "__main__":
    main()
