# 归朴 - 飞书通道启动脚本

**文件**: `start_feishu.py`  
**版本**: `2026.3.18`  
**说明**: 飞书 WebSocket 长连接启动脚本（含消息去重 + 进程锁 + 标签过滤）

---

```python
#!/usr/bin/env python3
"""
归朴 - 飞书通道启动脚本（参考官方指南重写版）
"""

import sys
import time
import yaml
import json
from pathlib import Path
from loguru import logger

# ===== 消息去重模块 =====
DEDUP_FILE = Path('/tmp/feishu_dedup.json')
DEDUP_TTL_SECONDS = 24 * 60 * 60  # 24 小时
seen_messages = {}

def load_dedup():
    # 加载去重记录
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
    # 保存去重记录
    try:
        with open(DEDUP_FILE, 'w') as f:
            json.dump(seen_messages, f)
    except:
        pass

def is_duplicate(message_id: str) -> bool:
    # 检查消息是否已处理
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

# 启动时# 加载去重记录
load_dedup()
# ===== 去重模块结束 =====
import lark_oapi as lark
from lark_oapi.api.im.v1 import P2ImMessageReceiveV1, CreateMessageRequest, CreateMessageRequestBody

# 添加归朴路径
sys.path.insert(0, str(Path(__file__).parent / 'src'))

# 配置日志
logger.add(
    "/归朴/return/logs/feishu.log",
    rotation="10 MB",
    retention="30 days",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
)

# 全局变量
feishu_config = {}
client = None
core = None  # 归朴核心单例

def load_config():
    """加载配置"""
    config_path = Path(__file__).parent / 'config' / 'feishu_config.yaml'
    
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

def send_text_message(chat_id: str, text: str, receive_id_type: str = "open_id"):
    """发送文本消息（参考官方示例）"""
    global client
    
    if not client:
        logger.error("API Client 未初始化")
        return None
    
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
        
        # 调用归朴核心处理消息
        global core
        if sender_open_id:
            try:
                # 初始化归朴核心单例（只初始化一次）
                if core is None:
                    from webchat_core import WebChatCore
                    core = WebChatCore(user_id='feishu_xiaoyun')
                    logger.info("归朴核心已初始化")
                
                # 处理消息（带上会话历史）
                result = core.process_message(message=content, context=None)
                reply = result.get('reply', f'🦞 归朴收到：{content}')
                
                # 过滤 <think> 标签和 tool_call 标签
                import re
                # 过滤 <think> 标签
                reply = re.sub(r'<think>.*?</think>', '', reply, flags=re.DOTALL)
                # 过滤 <minimax:tool_call> 标签
                reply = re.sub(r'<minimax:tool_call>.*?</minimax:tool_call>', '', reply, flags=re.DOTALL)
                # 过滤单独的 tool_call 标签
                reply = re.sub(r'</?minimax:[a-z_]+>', '', reply)
                lines = [line.strip() for line in reply.split(chr(10)) if line.strip()]
                reply = chr(10).join(lines)
                reply = reply.strip()
                
                # 发送回复
                send_text_message(sender_open_id, reply, receive_id_type="open_id")
                logger.info(f"已回复：{reply[:100]}...")
                
            except Exception as e:
                logger.error(f"归朴核心处理失败：{e}", exc_info=True)
                # 降级回复
                send_text_message(sender_open_id, f"🦞 归朴收到：{content}", receive_id_type="open_id")
        else:
            logger.error("无法获取 sender_open_id，无法回复")
            
    except Exception as e:
        logger.error(f"消息处理失败：{e}", exc_info=True)

import os
import sys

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
    global feishu_config, client
    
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
    
    # 2. 创建 API Client（官方示例方式）
    client = lark.Client.builder() \
        .app_id(app_id) \
        .app_secret(app_secret) \
        .log_level(lark.LogLevel.INFO) \
        .build()
    
    logger.info("API Client 创建成功")
    
    # 3. 创建事件处理器（官方示例方式）
    event_handler = lark.EventDispatcherHandler.builder("", "") \
        .register_p2_im_message_receive_v1(handle_message) \
        .build()
    
    logger.info("事件处理器创建成功")
    
    # 4. 创建 WebSocket 客户端（官方示例方式）
    ws_client = lark.ws.Client(
        app_id=app_id,
        app_secret=app_secret,
        event_handler=event_handler,
        log_level=lark.LogLevel.INFO
    )
    
    logger.info("WebSocket 客户端创建成功")
    
    # 5. 启动（阻塞）
    logger.info("启动飞书 WebSocket 连接...")
    logger.info("归朴飞书通道运行中...（按 Ctrl+C 停止）")
    logger.info("=" * 60)
    
    try:
        ws_client.start()
    except KeyboardInterrupt:
        logger.info("收到停止信号...")
        logger.info("归朴飞书通道已停止")

if __name__ == "__main__":
    main()
```

---

## 📝 核心功能

### 1. 消息去重
- 基于 `message_id` 去重
- 24 小时 TTL
- 防止飞书重复推送导致多条回复

### 2. 进程锁
- 使用 `fcntl` 文件锁
- 防止多进程同时运行
- 确保单实例运行

### 3. 标签过滤
- 过滤 `<think>` 思考过程标签
- 过滤 `<minimax:tool_call>` 标签
- 保留媒体标签（`<img>`, `<video>`, `<a>` 等）

### 4. 核心单例
- `core` 全局单例
- 只初始化一次
- 保持上下文连续性

---

_版本：2026.3.18_  
_代码量：308 行_
