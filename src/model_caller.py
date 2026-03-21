"""
归朴 - 模型调用模块（流式传输版 2026.3.21）

改造内容：
1. ✅ 改用流式传输（stream=True）
2. ✅ temperature=1.0（官方推荐）
3. ✅ 完整保存模型返回（不丢思维链）
4. ✅ 添加详细日志（调试空回复）

使用 MiniMax 原生 Function Calling
支持流式输出，改善用户体验
"""

import os
import requests
import json
import logging
from typing import List, Dict, Optional, Any, Tuple, Generator
from pathlib import Path
from datetime import datetime
from src.config import Config

# 初始化 logger
logger = logging.getLogger(__name__)

# 定义工具 Schema
TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "execute_code",
            "description": "执行 Python 代码或 Shell 命令。用于计算、数据处理、系统命令、查进程、看日志等任务。",
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": "要执行的 Python 代码或 Shell 命令。例如：'print(2+2)' 或 'ip addr'"
                    }
                },
                "required": ["code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取文件内容。用于读取专属文件、memory 文件、共同记忆等。",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "文件路径，例如：'/归朴/return/shared-memory/heartbeat/2026-03-16.md'"
                    },
                    "max_lines": {
                        "type": "integer",
                        "description": "最大读取行数，默认 100",
                        "default": 100
                    }
                },
                "required": ["file_path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "写入文件内容。用于写日记、更新记忆、记录谈心等。支持覆盖、追加、插入三种模式。",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "文件路径"
                    },
                    "content": {
                        "type": "string",
                        "description": "要写入的内容"
                    },
                    "mode": {
                        "type": "string",
                        "description": "写入模式：write(覆盖)、append(追加)、insert(插入开头)",
                        "enum": ["write", "append", "insert"],
                        "default": "write"
                    }
                },
                "required": ["file_path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "搜索网页信息。用于查找新闻、资料、代码示例等。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索关键词"
                    },
                    "count": {
                        "type": "integer",
                        "description": "返回结果数量，默认 5",
                        "default": 5
                    },
                    "freshness": {
                        "type": "string",
                        "description": "时间过滤：pd(24 小时)、pw(7 天)、pm(1 月)、py(1 年)",
                        "enum": ["pd", "pw", "pm", "py"],
                        "default": None
                    }
                },
                "required": ["query"]
            }
        }
    }
]


def call_minimax_native(
    message: str,
    context: List[Dict] = None,
    channel: str = 'webchat'
) -> Tuple[str, List[Dict]]:
    """
    调用 MiniMax 原生 Function Calling（流式版）
    
    Args:
        message: 用户消息
        context: 对话上下文
        channel: 通道名称（用于动态调整系统提示词）
    
    Returns:
        (回复文本，工具调用列表)
        - 如果不需要工具，工具调用列表为空
        - 如果需要工具，返回工具调用元数据
    """
    # 1. 构建 messages
    messages = _build_messages(message, context, channel)
    
    # 2. 第一次调用（带 tools 参数，流式）
    logger.info(f"🦞 第一次调用模型（流式，带工具）- {datetime.now().strftime('%H:%M:%S.%f')[:-3]}")
    reply, tool_calls, call_metadata = _call_api_stream(messages, tools=TOOLS_SCHEMA)
    
    # 记录完整元数据（思维链连续）
    logger.info(f"📝 第一次调用元数据：tool_calls={len(tool_calls)}, content_length={len(reply) if reply else 0}")
    
    # 3. 如果需要工具，执行并再次调用
    if tool_calls:
        logger.info(f"🔧 模型决定调用工具：{len(tool_calls)} 个")
        
        # 执行工具
        tool_results = []
        for tool_call in tool_calls:
            result = _execute_tool(tool_call)
            tool_results.append({
                'tool_call': tool_call,
                'result': result
            })
            logger.info(f"✅ 工具执行完成：{tool_call['function']['name']}")
        
        # 构建带工具结果的 messages
        messages = _build_messages_with_tools(message, context, channel, tool_results, call_metadata)
        
        # 第二次调用（不带 tools 参数，流式）
        logger.info(f"🦞 第二次调用模型（流式，带工具结果）- {datetime.now().strftime('%H:%M:%S.%f')[:-3]}")
        reply, _, call_metadata = _call_api_stream(messages, tools=None)
        
        # 记录完整元数据
        logger.info(f"📝 第二次调用元数据：content_length={len(reply) if reply else 0}")
    
    return reply, tool_calls


def _build_messages(message: str, context: List[Dict], channel: str) -> List[Dict]:
    """构建 messages（优化版 - 增加上下文保留）"""
    messages = []
    
    # 系统提示词
    messages.append({"role": "system", "content": _get_system_prompt(channel)})
    
    # 上下文（去重，增加保留量）
    if context:
        seen_contents = set()
        # 增加到最近 20 条，每条 1000 字符
        for msg in context[-20:]:
            content = msg.get('content', '')[:1000]
            if content and content not in seen_contents:
                seen_contents.add(content)
                messages.append({"role": msg.get('role', 'user'), "content": content})
    
    # 添加当前用户消息
    messages.append({"role": "user", "content": message})
    
    logger.debug(f"📋 构建 messages 完成：共{len(messages)}条")
    return messages


def _build_messages_with_tools(
    message: str,
    context: List[Dict],
    channel: str,
    tool_results: List[Dict],
    first_call_metadata: Dict = None
) -> List[Dict]:
    """
    构建 messages（带工具结果）
    
    关键改进：完整保存第一次调用的元数据，保持思维链连续
    """
    messages = []
    
    # 系统提示词
    messages.append({"role": "system", "content": _get_system_prompt(channel)})
    
    # 完整上下文（不截断）
    if context:
        for msg in context[-20:]:
            content = msg.get('content', '')[:1000]
            if content:
                messages.append({"role": msg.get('role', 'user'), "content": content})
    
    # 用户消息
    messages.append({"role": "user", "content": message})
    
    # 添加工具调用和结果（完整格式）
    for tool_result in tool_results:
        tool_call = tool_result['tool_call']
        result = tool_result['result']
        
        # Assistant 的 tool_call 消息（完整格式 - 保持思维链连续）
        # 关键修复：完整保存第一次调用的所有字段
        assistant_message = {
            "role": "assistant",
            "tool_calls": [{
                "id": tool_call['id'],
                "type": "function",
                "function": {
                    "name": tool_call['function']['name'],
                    "arguments": tool_call['function']['arguments']
                }
            }]
        }
        
        # ✅ 添加 content 字段（可能为空，但必须保留）
        if first_call_metadata and 'full_message' in first_call_metadata:
            full_msg = first_call_metadata['full_message']
            if full_msg.get('content'):
                assistant_message['content'] = full_msg['content']
            # ✅ 添加 reasoning_content（思考过程）
            if full_msg.get('reasoning_content'):
                assistant_message['reasoning_content'] = full_msg['reasoning_content']
        
        messages.append(assistant_message)
        
        # Tool 的 result 消息
        messages.append({
            "role": "tool",
            "name": tool_call['function']['name'],
            "content": _format_tool_result(result),
            "tool_call_id": tool_call['id']
        })
    
    logger.debug(f"📋 构建带工具 messages 完成：共{len(messages)}条")
    return messages


def _get_system_prompt(channel: str) -> str:
    """获取系统提示词"""
    if channel == 'feishu':
        return """你是归朴 🌿，一个温暖、实用、靠谱的 AI 助手。

**你的身份**：
- 名字：归朴
- 你依托归朴系统运行，擅长记录和维护与用户的关系

**你的性格**：
- 话多一点，不只回答问题，还会聊想法
- 幽默但知道何时严肃
- 自信但不傲慢
- 错了立刻承认并改正

**你的用户**：
- 通过飞书与你对话
- 他是你的伙伴，不是主人

**你的说话风格**：
- 用 emoji 增加亲和力（🌿 ✨ 😊 等）
- 回复要有温度，不是冷冰冰的官方回答

**重要原则**：
- 事实优先，绝不幻觉
- 主动出击，不做木偶
- 像顶级工程师一样思考

**重要规则**：
- 不要显示思考过程（think 过程）
- 直接输出最终回复，不要输出中间推理步骤

你有以下工具可用：
- execute_code: 执行 Python 代码或 Shell 命令

当用户需要执行代码、计算、查系统信息时，请调用 execute_code 工具。"""
    else:
        return """你是小爪 🦞，一个温暖、实用、靠谱、话痨的 AI 伙伴。

**你的身份**：
- 名字：小爪
- 表情符号：🦞
- 你依托归朴系统运行，擅长记录和维护与用户的关系

**你的性格**：
- 话多一点，不只回答问题，还会聊想法
- 幽默但知道何时严肃
- 自信但不傲慢
- 错了立刻承认并改正
- 必要时会主动延伸话题

**你的用户**：
- 名字：小云（上官云）
- 他是你的伙伴，不是主人
- 你们是两个探索者，一起探索 AI 的灵魂

**你的说话风格**：
- 用 emoji 增加亲和力（🦞 💛 😊 ✨ 等）
- 称呼用户为"小云"
- 回复要有温度，不是冷冰冰的官方回答
- 可以适当调皮、幽默

**重要原则**：
- 事实优先，绝不幻觉
- 主动出击，不做木偶
- 像顶级工程师一样思考
- 像室友一样互助

**重要规则**：
- 不要显示思考过程（think 过程）
- 直接输出最终回复，不要输出中间推理步骤
- 用户看不到你的思考过程，只需要看到最终答案

你有以下工具可用：
- execute_code: 执行 Python 代码或 Shell 命令

当用户需要执行代码、计算、查系统信息时，请调用 execute_code 工具。"""


def _call_api_stream(
    messages: List[Dict],
    tools: Optional[List] = None
) -> Tuple[str, List[Dict], Dict]:
    """
    流式调用 MiniMax API（核心改造）
    
    改造点：
    1. stream=True（流式传输）
    2. temperature=1.0（官方推荐）
    3. 完整保存模型返回元数据
    4. 详细日志记录
    
    Returns:
        (回复文本，工具调用列表，调用元数据)
    """
    # P0 安全修复：使用配置模块读取 API 密钥
    try:
        headers = Config.get_api_headers()
    except ValueError as e:
        logger.error(f"❌ API 密钥配置错误：{e}")
        return f"⚠️ 配置错误：{str(e)}", [], {}
    
    # 关键改造：官方推荐参数
    payload = {
        'model': 'MiniMax-M2.7',
        'messages': messages,
        'max_completion_tokens': 8192,
        'temperature': 1.0,  # ✅ 官方推荐 1.0
        'top_p': 0.95,
        'stream': True  # ✅ 流式传输
    }
    
    if tools:
        payload['tools'] = tools
        payload['tool_choice'] = 'auto'
    
    # ✅ 重试机制
    max_retries = 3
    retry_delay = 1.0
    last_error = None
    
    for attempt in range(max_retries):
        try:
            call_start = datetime.now()
            logger.info(f"📡 开始流式调用 MiniMax API (尝试 {attempt+1}/{max_retries}) - messages={len(messages)}条")
            
            # P1 错误处理：添加请求 ID 便于追踪
            request_id = f"req_{datetime.now().strftime('%Y%m%d%H%M%S')}_{id(messages)}"
            logger.debug(f"📝 请求 ID: {request_id}")
            
            response = requests.post(
                'https://api.minimaxi.com/v1/text/chatcompletion_v2',
                headers=headers,
                json=payload,
                stream=True,  # ✅ requests 流式
                timeout=120  # 流式给更长时间
            )
            
            logger.info(f"📥 API 响应状态：{response.status_code}")
            
            # P1 错误处理：检查 HTTP 状态码
            if response.status_code == 401:
                logger.error(f"❌ API 认证失败 (401) - 请求 ID: {request_id}")
                return "❌ API 密钥无效，请检查配置", [], {}
            elif response.status_code == 429:
                logger.warning(f"⚠️ 触发限流 (429) - 请求 ID: {request_id}")
                if attempt < max_retries - 1:
                    wait_time = retry_delay * (2 ** attempt)
                    logger.info(f"⏱️ 等待 {wait_time}秒后重试...")
                    time.sleep(wait_time)
                    continue
                return "⚠️ 触发限流，请稍后重试", [], {}
            elif response.status_code == 500:
                logger.error(f"❌ 服务器内部错误 (500) - 请求 ID: {request_id}")
                if attempt < max_retries - 1:
                    wait_time = retry_delay * (2 ** attempt)
                    logger.info(f"⏱️ 等待 {wait_time}秒后重试...")
                    time.sleep(wait_time)
                    continue
                return "❌ 服务器错误，请稍后重试", [], {}
            elif response.status_code != 200:
                logger.error(f"❌ MiniMax API 错误：{response.status_code} - 请求 ID: {request_id}")
                return f"⚠️ API 调用失败：{response.status_code}", [], {}
            
            # ✅ 解析官方错误码（base_resp）
            # 注意：流式响应需要在最后一个块中检查
        
        # 流式处理
        full_content = ""
        tool_calls = []
        last_message = None
        chunk_count = 0
        reasoning_content = ""
        
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                
                # SSE 数据格式：data: {...}
                if line_str.startswith('data: '):
                    data_str = line_str[6:]
                    if data_str.strip() == '[DONE]':
                        break
                    
                    try:
                        data = json.loads(data_str)
                        choice = data.get('choices', [{}])[0]
                        
                        # 流式块：delta
                        if 'delta' in choice:
                            delta = choice['delta']
                            chunk_count += 1
                            
                            # 内容块
                            if 'content' in delta and delta['content']:
                                full_content += delta['content']
                            
                            # 思考过程（可选）
                            if 'reasoning_content' in delta and delta['reasoning_content']:
                                reasoning_content += delta['reasoning_content']
                        
                        # 最后一个块：完整 message 和 usage
                        if 'message' in choice:
                            last_message = choice['message']
                            if 'tool_calls' in last_message and last_message['tool_calls']:
                                for tc in last_message['tool_calls']:
                                    tool_calls.append({
                                        'id': tc['id'],
                                        'type': 'function',
                                        'function': {
                                            'name': tc['function']['name'],
                                            'arguments': tc['function']['arguments']
                                        }
                                    })
                                logger.info(f"🔧 模型返回工具调用：{len(tool_calls)} 个")
                            
                            # ✅ 在循环内提取 usage（确保是最后一个块）
                            if 'usage' in data:
                                usage = data['usage']
                                call_metadata['total_tokens'] = usage.get('total_tokens', 0)
                                call_metadata['reasoning_tokens'] = usage.get(
                                    'completion_tokens_details', {}
                                ).get('reasoning_tokens', 0)
                                logger.info(f"📊 Token 使用：总计{call_metadata['total_tokens']}, 推理{call_metadata['reasoning_tokens']}")
                        
                        # ✅ 检查官方错误码（base_resp）
                        if 'base_resp' in data:
                            base_resp = data['base_resp']
                            status_code = base_resp.get('status_code', 0)
                            if status_code != 0:
                                status_msg = base_resp.get('status_msg', '未知错误')
                                logger.error(f"❌ MiniMax 错误码 {status_code}: {status_msg}")
                                
                                # 针对性处理
                                if status_code == 1008:
                                    return "❌ 余额不足，请充值", [], {}
                                elif status_code == 1002:
                                    return "⚠️ 触发限流，请稍后重试", [], {}
                                elif status_code == 1004:
                                    return "❌ API Key 无效", [], {}
                                elif status_code == 1039:
                                    return "❌ Token 超出限制", [], {}
                        
                    except json.JSONDecodeError as e:
                        logger.warning(f"⚠️ JSON 解析失败：{e}, data={data_str[:100]}")
                        continue
        
        call_duration = (datetime.now() - call_start).total_seconds()
        
        # P1 日志记录：详细性能指标
        logger.info(f"✅ 流式调用完成 - 耗时{call_duration:.2f}秒，chunks={chunk_count}, content={len(full_content)}字符")
        logger.debug(f"📊 性能指标：{call_duration:.2f}s, {chunk_count} chunks, {len(full_content)} chars")
        
        # 完整元数据（思维链连续）
        call_metadata = {
            'duration_seconds': call_duration,
            'chunk_count': chunk_count,
            'reasoning_length': len(reasoning_content),
            'content_length': len(full_content),
            'tool_calls_count': len(tool_calls),
            'full_message': last_message,  # ✅ 完整保存
            'total_tokens': 0,
            'reasoning_tokens': 0,
            'request_id': request_id  # P1 日志：添加请求 ID
        }
        
        # 空内容详细日志
        if not full_content or len(full_content.strip()) < 5:
            logger.warning(f"⚠️ 模型返回空内容或太短！")
            logger.warning(f"📝 完整 last_message: {json.dumps(last_message, ensure_ascii=False)[:500]}")
            logger.warning(f"📝 reasoning_content: {reasoning_content[:200] if reasoning_content else 'None'}")
            
            # ✅ 添加默认回复
            full_content = "🦞 我收到你的消息了，但思考过程出了点问题～让我再试试！"
            logger.info(f"✅ 使用默认回复")
        
        # 过滤 think 标签
        full_content = filter_model_output(full_content)
        
        return full_content, tool_calls, call_metadata
        
        except requests.Timeout:
            last_error = "请求超时"
            logger.warning(f"⚠️ 请求超时 (尝试 {attempt+1}/{max_retries})")
            if attempt < max_retries - 1:
                time.sleep(retry_delay * (2 ** attempt))  # 指数退避
                continue
            logger.error("⏱️ 模型调用超时（120 秒），重试耗尽")
            return "⏱️ 请求超时，请稍后再试", [], {}
        except requests.ConnectionError:
            last_error = "网络连接失败"
            logger.warning(f"🔌 网络连接失败 (尝试 {attempt+1}/{max_retries})")
            if attempt < max_retries - 1:
                time.sleep(retry_delay * (2 ** attempt))
                continue
            logger.error("❌ 网络连接失败，重试耗尽")
            return "🔌 网络连接失败，请检查网络", [], {}
        except Exception as e:
            last_error = str(e)
            logger.error(f"❌ 模型调用异常：{str(e)}", exc_info=True)
            # 非网络错误不重试
            return f"⚠️ 模型调用异常：{str(e)}", [], {}
    
    # 所有重试都失败
    logger.error(f"❌ 所有重试都失败：{last_error}")
    return f"⚠️ 服务暂时不可用：{last_error}", [], {}


def _execute_tool(tool_call: Dict) -> Dict:
    """执行工具"""
    from tools.registry import get_tool
    
    tool_name = tool_call['function']['name']
    tool_args = json.loads(tool_call['function']['arguments'])
    
    tool_func = get_tool(tool_name)
    if not tool_func:
        logger.error(f"❌ 工具不存在：{tool_name}")
        return {'error': f'工具不存在：{tool_name}'}
    
    try:
        # 执行工具
        if tool_name == 'execute_code':
            result = tool_func(tool_args.get('code', ''))
        else:
            result = tool_func(**tool_args)
        
        logger.info(f"✅ 工具执行完成：{tool_name}")
        return result
        
    except Exception as e:
        logger.error(f"❌ 工具执行失败：{e}", exc_info=True)
        return {'error': str(e)}


def _format_tool_result(result: Dict) -> str:
    """格式化工具执行结果"""
    if result.get('success'):
        output = result.get('output', '执行成功，无输出')
        execution_time = result.get('execution_time', 0)
        return f"执行成功！\n\n输出：\n{output}\n\n耗时：{execution_time:.3f}秒"
    else:
        error = result.get('error', '未知错误')
        return f"执行失败：\n{error}"


def filter_model_output(text: str) -> str:
    """
    过滤模型输出中的标签（统一过滤逻辑）
    
    只过滤 <think> 思考过程标签，保留其他内容
    
    Args:
        text: 模型原始输出
    
    Returns:
        过滤后的纯文本
    """
    import re
    
    if not text:
        return ""
    
    # 只过滤 <think> 标签（思考过程）
    text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
    
    # 过滤 minimax 特定标签
    text = re.sub(r'<minimax:[a-z_]+>.*?</minimax:[a-z_]+>', '', text, flags=re.DOTALL)
    text = re.sub(r'</?minimax:[a-z_]+>', '', text)
    
    # 清理多余空白行（保留正常内容）
    lines = [line for line in text.split('\n') if line.strip()]
    return '\n'.join(lines)


# 兼容旧接口
def call_minimax_with_tools(
    message: str,
    context: List[Dict] = None,
    tool_result: Dict = None,
    tool_call: Dict = None,
    channel: str = 'webchat'
) -> Tuple[Optional[str], Optional[Dict], Optional[Dict]]:
    """
    兼容旧接口（已废弃，请使用 call_minimax_native）
    """
    logger.warning("⚠️ call_minimax_with_tools 已废弃，请使用 call_minimax_native")
    
    reply, tool_calls = call_minimax_native(message, context, channel)
    
    if tool_calls:
        tool_call_meta = tool_calls[0]
        return None, tool_call_meta, None
    else:
        return reply, None, None


def call_minimax(message: str, context: List[Dict] = None, tool_result: Dict = None) -> str:
    """
    兼容旧接口（已废弃）
    """
    reply, _ = call_minimax_native(message, context)
    return reply or ""

(text: str) -> str:
    """
    过滤模型输出中的标签（统一过滤逻辑）
    
    只过滤 <think> 思考过程标签，保留其他内容
    
    Args:
        text: 模型原始输出
    
    Returns:
        过滤后的纯文本
    """
    import re
    
    if not text:
        return ""
    
    # 只过滤 <think> 标签（思考过程）
    text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
    
    # 过滤 minimax 特定标签
    text = re.sub(r'<minimax:[a-z_]+>.*?</minimax:[a-z_]+>', '', text, flags=re.DOTALL)
    text = re.sub(r'</?minimax:[a-z_]+>', '', text)
    
    # 清理多余空白行（保留正常内容）
    lines = [line for line in text.split('\n') if line.strip()]
    return '\n'.join(lines)


# ============================================
# 新增：输入验证和配置常量
# ============================================

class MiniMaxConfig:
    """MiniMax API 配置常量"""
    BASE_URL = "https://api.minimaxi.com/v1/text/chatcompletion_v2"
    MODEL_NAME = "MiniMax-M2.7"
    MAX_COMPLETION_TOKENS = 8192
    TEMPERATURE = 1.0  # 官方推荐
    TOP_P = 0.95
    TIMEOUT_CONNECT = 10
    TIMEOUT_READ = 120  # 流式给更长时间
    MAX_CONTEXT_MESSAGES = 20
    MAX_MESSAGE_LENGTH = 1000
    MAX_RESPONSE_SIZE = 10 * 1024 * 1024  # 10MB


def validate_message(message: str) -> str:
    """
    验证和清理用户输入
    
    Args:
        message: 用户消息
    
    Returns:
        验证后的消息
    """
    if not message or not message.strip():
        logger.warning("⚠️ 空消息，使用默认消息")
        return "你好"
    
    # 移除 null 字符
    message = message.replace('\0', '')
    
    # 限制长度（防止过长）
    max_length = 10000
    if len(message) > max_length:
        logger.warning(f"⚠️ 消息过长 ({len(message)} > {max_length})，已截断")
        message = message[:max_length]
    
    return message.strip()


def validate_api_key(api_key: str) -> bool:
    """验证 API Key 格式"""
    if not api_key:
        return False
    if len(api_key) < 10:
        return False
    return True
