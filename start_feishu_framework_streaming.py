from datetime import datetime
#!/usr/bin/env python3
"""
归朴 - 飞书通道启动脚本（框架化版本 + WebSocket 流式传输）

框架化后，通道层只负责：
1. 接收消息（飞书 WebSocket）
2. 调用框架处理
3. 发送回复（支持流式）
"""

import sys
import json
import yaml
import time
from pathlib import Path
from loguru import logger

import lark_oapi as lark
from lark_oapi.api.im.v1 import P2ImMessageReceiveV1, CreateMessageRequest, CreateMessageRequestBody

# 添加归朴路径
sys.path.insert(0, str(Path(__file__).parent / 'src'))

# 导入框架层
from framework import GuipuFramework

# 导入流式卡片模块
from streaming_card import FeishuStreamingSession
from src.message_queue import MessageQueue, QueuedMessage, init_message_queue

# 配置日志
logger.add(
    "/归朴/return/logs/feishu-framework.log",
    rotation="10 MB",
    retention="30 days",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
)

# 全局变量
feishu_config = {}
client = None
framework = None  # 框架单例
message_queue = None  # 消息队列

# 流式开关
ENABLE_STREAMING = True

# 消息去重（24 小时 TTL）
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
        if now - seen_messages[message_id] > DEDUP_TTL_SECONDS:
            del seen_messages[message_id]
            return False
        return True
    seen_messages[message_id] = now
    save_dedup()
    return False

load_dedup()


def load_config():
    """加载配置"""
    config_path = Path(__file__).parent / 'config' / 'feishu.yaml'
    if not config_path.exists():
        logger.error(f"❌ 配置文件不存在：{config_path}")
        sys.exit(1)
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    return config.get('feishu', config)


def send_text_message(chat_id: str, text: str, receive_id_type: str = "open_id"):
    """发送文本消息"""
    global client
    if not client:
        logger.error("❌ API Client 未初始化")
        return None
    try:
        logger.info(f"📤 发送消息到 {chat_id} ({receive_id_type}): {text[:50]}...")
        request = CreateMessageRequest.builder() \
            .receive_id_type(receive_id_type) \
            .request_body(CreateMessageRequestBody.builder()
                          .receive_id(chat_id)
                          .msg_type("text")
                          .content(json.dumps({"text": text}))
                          .build()) \
            .build()
        response = client.im.v1.message.create(request)
        if not response.success():
            logger.error(f"❌ 消息发送失败：{response.code} - {response.msg}")
            return None
        message_id = response.data.message_id
        logger.info(f"✅ 消息发送成功：{message_id}")
        return message_id
    except Exception as e:
        logger.error(f"❌ 消息发送异常：{e}", exc_info=True)
        return None


def process_message_callback(sender_open_id: str, content: str) -> str:
    """
    消息队列处理回调函数（启用流式传输）
    
    Args:
        sender_open_id: 发送者 ID
        content: 消息内容
    
    Returns:
        回复内容
    """
    global framework, client, feishu_config, ENABLE_STREAMING
    
    logger.info(f"🔄 队列处理消息：{content[:50]}...")
    
    # 流式会话对象
    session = None
    
    try:
        # 1. 如果启用流式，先发送"正在思考..."卡片
        if ENABLE_STREAMING:
            from streaming_card import FeishuStreamingSession
            session = FeishuStreamingSession(
                client=client,
                app_id=feishu_config.get('app_id', ''),
                app_secret=feishu_config.get('app_secret', ''),
                domain='feishu'
            )
            success, err = session.start(
                receive_id=sender_open_id,
                receive_id_type="open_id",
                initial_content="🦞 正在思考中..."
            )
            if not success:
                logger.warning(f"⚠️ 流式卡片启动失败：{err}，降级为普通消息")
                session = None
        
        # 2. 调用框架处理消息
        result = framework.handle_message(
            channel='feishu',
            user_id='炁',
            content=content
        )
        reply = result.get('reply', '')
        
        # 3. 发送回复
        if reply:
            if session:
                # 流式模式：更新卡片内容并关闭
                session.update(reply)
                session.close(reply)
                logger.info(f"✅ 流式卡片已更新并关闭")
            else:
                # 普通模式：直接发送文本
                send_text_message(sender_open_id, reply, receive_id_type="open_id")
        
        logger.info(f"✅ 队列处理完成：{reply[:50]}...")
        return reply
        
    except Exception as e:
        logger.error(f"❌ 队列处理失败：{e}", exc_info=True)
        error_msg = f"[系统提示] 处理消息时出现技术问题：{str(e)[:200]}。请向用户解释情况并提供帮助。"
        try:
            result = framework.handle_message(channel='feishu', user_id='炁', content=error_msg)
            reply = result.get('reply', '处理出现问题，请稍后再试')
            send_text_message(sender_open_id, reply, receive_id_type="open_id")
        except:
            pass
        return ""


def handle_message(data: P2ImMessageReceiveV1):
    """
    处理接收到的消息（框架化版本 + WebSocket 流式传输 + 去重）
    """
    logger.info(f"📥 ===== 收到飞书消息 =====")
    
    try:
        event_data = getattr(data, 'event', None)
        
        message_id = ""
        chat_id = ""
        sender_open_id = ""
        content = ""
        
        if event_data:
            if hasattr(event_data, 'message') and event_data.message:
                message_id = getattr(event_data.message, 'message_id', '') or ""
                content = getattr(event_data.message, 'content', '') or ""
                if content:
                    try:
                        content_json = json.loads(content)
                        content = content_json.get('text', content)
                    except:
                        pass
            
            if hasattr(event_data, 'sender') and event_data.sender:
                if hasattr(event_data.sender, 'sender_id'):
                    sender_open_id = getattr(event_data.sender.sender_id, 'open_id', '') or ""
        
        logger.info(f"📋 解析结果：message_id={message_id}, sender_open_id={sender_open_id}")
        logger.info(f"💬 消息内容：{content[:100]}...")
        
        # 去重检查
        if message_id and is_duplicate(message_id):
            logger.info(f"⏭️ 跳过重复消息：{message_id}")
            return
        
        # 消息入队（异步处理）
        global framework, message_queue
        if sender_open_id and framework and message_queue:
            try:
                # 创建队列消息
                queued_msg = QueuedMessage(
                    message_id=message_id,
                    sender_open_id=sender_open_id,
                    content=content,
                    timestamp=datetime.now()
                )
                
                # 入队
                success = message_queue.enqueue(queued_msg)
                if success:
                    logger.info(f"📥 消息已入队：{message_id}")
                    # 立即回复确认（可选）
                    # send_text_message(sender_open_id, "🦞 收到，正在处理...", receive_id_type="open_id")
                else:
                    logger.info(f"⏭️ 消息重复，跳过：{message_id}")
                    
            except Exception as e:
                logger.error(f"❌ 消息入队失败：{e}", exc_info=True)
                # 降级：直接处理
                if ENABLE_STREAMING:
                    logger.info("🚀 使用流式模式处理消息...")
                    
                    # 创建流式会话
                    session = FeishuStreamingSession(
                        client=client,
                        app_id=feishu_config.get('app_id', ''),
                        app_secret=feishu_config.get('app_secret', ''),
                        domain='feishu'
                    )
                    
                    # 处理消息
                    # 发送初始卡片（"正在思考"）
                    success, err = session.start(
                        receive_id=sender_open_id,
                        receive_id_type="open_id",
                        initial_content="🦞 正在思考中..."
                    )
                    if not success:
                        logger.error(f"❌ 发送初始卡片失败：{err}")
                        result = framework.handle_message(channel='feishu', user_id='炁', content=content)
                        reply = result.get('reply', '')
                        send_text_message(sender_open_id, reply, receive_id_type="open_id")
                        return

                    result = framework.handle_message(
                        channel='feishu',
                        user_id='炁',
                        content=content
                    )
                    reply = result.get('reply', '')
                    
                    
                    # 流式更新（打字机效果）- 同步方式
                    logger.info(f"✅ 开始流式输出：{len(reply)} 字符")
                    chunk_size = 12  # 1 秒 12 字符
                    for i in range(0, len(reply), chunk_size):
                        chunk = reply[i:i+chunk_size]
                        # 更新卡片内容（官方方式）
                        success, err = session.update(chunk)
                        if not success:
                            logger.error(f"❌ 更新流式卡片失败：{err}")
                        time.sleep(0.083)  # 83ms 延迟（1 秒/12 字符）
                    
                    success, err = session.close(reply)
                    if not success:
                        logger.error(f"❌ 关闭流式会话失败：{err}")
                    logger.info(f"✅ 流式回复完成")
                else:
                    # 普通模式
                    result = framework.handle_message(
                        channel='feishu',
                        user_id='炁',
                        content=content
                    )
                    reply = result.get('reply', '')
                    send_text_message(sender_open_id, reply, receive_id_type="open_id")
                
                logger.info(f"✅ 已回复：{reply[:100]}...")
                
            except Exception as e:
                logger.error(f"❌ 框架处理失败：{e}", exc_info=True)
                # 让模型自己处理错误
                try:
                    error_msg = f"[系统提示] 处理消息时出现技术问题：{str(e)[:200]}。请向用户解释情况并提供帮助。"
                    result = framework.handle_message(
                        channel="feishu",
                        user_id="炁",
                        content=error_msg
                    )
                    reply = result.get("reply", "")
                    if reply:
                        send_text_message(sender_open_id, reply, receive_id_type="open_id")
                except Exception as e2:
                    logger.error(f"❌ 错误处理也失败：{e2}")
        else:
            logger.error("❌ 无法获取 sender_open_id 或框架未初始化")
            
    except Exception as e:
        logger.error(f"❌ 消息处理失败：{e}", exc_info=True)


def handle_bot_chat_entered(data):
    """处理机器人进入聊天事件"""
    logger.info("ℹ️ 机器人进入聊天事件（忽略）")


def handle_message_read(data):
    """处理消息已读事件"""
    logger.info("ℹ️ 消息已读事件（忽略）")


import os
import fcntl


def check_existing_process():
    """检查是否已有进程在运行（使用文件锁）"""
    pid_file = '/tmp/feishu_channel_framework.lock'
    lock_fd = open(pid_file, 'w')
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        logger.info(f"✅ 获取进程锁成功 (PID={os.getpid()})")
    except BlockingIOError:
        logger.error("❌ 已有进程在运行，无法获取锁，退出")
        sys.exit(1)
    lock_fd.write(str(os.getpid()))
    lock_fd.flush()


def main():
    """主函数"""
    global feishu_config, client, framework, message_queue
    
    check_existing_process()
    
    logger.info("=" * 60)
    logger.info("归朴 - 飞书通道启动（框架化版本 + WebSocket 流式传输）")
    logger.info("=" * 60)
    
    feishu_config = load_config()
    app_id = feishu_config.get('app_id', '')
    app_secret = feishu_config.get('app_secret', '')
    logger.info(f"App ID: {app_id}")
    
    framework = GuipuFramework()
    logger.info("✅ 归朴框架已初始化")
    
    # 注入消息发送函数
    from src.tools.message_tools import set_message_sender
    # 小云的 open_id（从日志中获取）
    XIAOYUN_OPEN_ID = "ou_0421f42db9364e17418720d6f7632bab"
    
    def create_sender():
        def send(content, channel="feishu"):
            global client
            if client is None:
                logger.error("❌ 飞书客户端未初始化")
                return {"success": False, "error": "客户端未初始化"}
            
            try:
                logger.info(f"📤 send_message 工具发送消息：{content[:50]}...")
                # 调用飞书 API 发送消息
                client.im.message.create(
                    receive_id_type="open_id",
                    params={
                        "receive_id": XIAOYUN_OPEN_ID,
                        "msg_type": "text",
                        "content": json.dumps({"text": content})
                    }
                )
                logger.info("✅ 消息发送成功")
                return {"success": True, "message": "消息已发送"}
            except Exception as e:
                logger.error(f"❌ 消息发送失败：{e}")
                return {"success": False, "error": str(e)}
        return send
    set_message_sender(create_sender())
    logger.info("✅ 消息发送函数已注入")
    
    # 初始化消息队列
    message_queue = init_message_queue(process_message_callback)
    message_queue.start()
    logger.info("✅ 消息队列已启动")
    
    client = lark.Client.builder() \
        .app_id(app_id) \
        .app_secret(app_secret) \
        .log_level(lark.LogLevel.INFO) \
        .build()
    logger.info("✅ API Client 创建成功")
    
    event_handler = lark.EventDispatcherHandler.builder("", "") \
        .register_p2_im_message_receive_v1(handle_message) \
        .build()
    logger.info("✅ 事件处理器创建成功")
    
    ws_client = lark.ws.Client(
        app_id=app_id,
        app_secret=app_secret,
        event_handler=event_handler,
        log_level=lark.LogLevel.INFO
    )
    logger.info("✅ WebSocket 客户端创建成功")
    
    logger.info("🚀 启动飞书 WebSocket 连接...")
    logger.info("✅ 归朴飞书通道运行中...（按 Ctrl+C 停止）")
    logger.info("=" * 60)
    
    try:
        ws_client.start()
    except KeyboardInterrupt:
        logger.info("👋 收到停止信号...")
        logger.info("✅ 归朴飞书通道已停止")


if __name__ == "__main__":
    main()
