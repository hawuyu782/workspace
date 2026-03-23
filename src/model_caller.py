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
from config import Config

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
    
    官方要求：循环处理工具调用，直到没有工具调用为止
    """
    # 1. 构建 messages
    messages = _build_messages(message, context, channel)
    
    # 2. 循环处理工具调用（官方要求）
    max_tool_call_rounds = 5  # 最多 5 轮工具调用，防止死循环
    all_tool_calls = []
    
    for round_num in range(max_tool_call_rounds):
        logger.info(f"🦞 第{round_num + 1}轮调用模型 - {datetime.now().strftime('%H:%M:%S.%f')[:-3]}")
        
        # 第一次调用带 tools，后续调用不带 tools（因为工具结果已经在 messages 里）
        tools_param = TOOLS_SCHEMA if round_num == 0 else None
        reply, tool_calls, call_metadata = _call_api_stream(messages, tools=tools_param)
        
        logger.info(f"📝 第{round_num + 1}轮元数据：tool_calls={len(tool_calls)}, content_length={len(reply) if reply else 0}")
        
        # 如果没有工具调用，结束循环
        if not tool_calls:
            logger.info(f"✅ 第{round_num + 1}轮没有工具调用，返回最终回复")
            break
        
        # 有工具调用，执行工具
        logger.info(f"🔧 第{round_num + 1}轮模型决定调用工具：{len(tool_calls)} 个")
        
        for tool_call in tool_calls:
            result = _execute_tool(tool_call)
            logger.info(f"✅ 工具执行完成：{tool_call['function']['name']}")
            
            # 构建工具结果消息
            tool_result_message = {
                "role": "tool",
                "name": tool_call['function']['name'],
                "content": _format_tool_result(result),
                "tool_call_id": tool_call['id']
            }
            messages.append(tool_result_message)
            
            all_tool_calls.append(tool_call)
        
        logger.info(f"📋 第{round_num + 1}轮工具执行完成，messages 数量：{len(messages)}")
    
    return reply, all_tool_calls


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
    流式调用 MiniMax API
    
    Returns:
        (回复文本，工具调用列表，调用元数据)
    """
    # ✅ 重试机制
    max_retries = 3
    retry_delay = 1.0
    last_error = None
    
    # 获取 API 请求头
    try:
        headers = Config.get_api_headers()
        
        # 初始化 call_metadata（避免未定义错误）
        call_metadata = {}
    except ValueError as e:
        logger.error(f"❌ API 密钥配置错误：{e}")
        return f"⚠️ 配置错误：{str(e)}", [], {}

    # 构建请求 payload
    payload = {
        'model': 'MiniMax-M2.7',
        'messages': messages,
        'max_completion_tokens': 8192,
        'temperature': 1.0,
        'top_p': 0.95,
        'stream': True
    }

    if tools:
        payload['tools'] = tools
        payload['tool_choice'] = 'auto'

    for attempt in range(max_retries):
        try:
            call_start = datetime.now()
            logger.info(f"📡 开始流式调用 MiniMax API (尝试 {attempt+1}/{max_retries})")
            
            # P1 错误处理：添加请求 ID
            request_id = f"req_{datetime.now().strftime('%Y%m%d%H%M%S')}_{id(messages)}"
            logger.debug(f"📝 请求 ID: {request_id}")
            
            response = requests.post(
                'https://api.minimaxi.com/v1/text/chatcompletion_v2',
                headers=headers,
                json=payload,
                stream=True,
                timeout=120
            )
            
            logger.info(f"📥 API 响应状态：{response.status_code}")
            
            # P1 错误处理：检查 HTTP 状态码
            if response.status_code == 401:
                logger.error(f"❌ API 认证失败 (401)")
                return "❌ API 密钥无效，请检查配置", [], {}
            elif response.status_code == 429:
                logger.warning(f"⚠️ 触发限流 (429)")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay * (2 ** attempt))
                    continue
                return "⚠️ 触发限流，请稍后重试", [], {}
            elif response.status_code == 500:
                logger.error(f"❌ 服务器内部错误 (500)")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay * (2 ** attempt))
                    continue
                return "❌ 服务器错误，请稍后重试", [], {}
            elif response.status_code != 200:
                logger.error(f"❌ MiniMax API 错误：{response.status_code}")
                return f"⚠️ API 调用失败：{response.status_code}", [], {}
            
            # 流式处理
            full_content = ""
            tool_calls = []
            last_message = None
            chunk_count = 0
            reasoning_content = ""
            
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    
                    if line_str.startswith('data: '):
                        data_str = line_str[6:]
                        if data_str.strip() == '[DONE]':
                            break
                        
                        try:
                            data = json.loads(data_str)
                            choice = data.get('choices', [{}])[0]
                            
                            if 'delta' in choice:
                                delta = choice['delta']
                                chunk_count += 1
                                
                                if 'content' in delta and delta['content']:
                                    full_content += delta['content']
                                
                                if 'reasoning_content' in delta and delta['reasoning_content']:
                                    reasoning_content += delta['reasoning_content']
                            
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
                                
                                if 'usage' in data:
                                    usage = data['usage']
                                    call_metadata['total_tokens'] = usage.get('total_tokens', 0)
                                    call_metadata['reasoning_tokens'] = usage.get(
                                        'completion_tokens_details', {}
                                    ).get('reasoning_tokens', 0)
                            
                            if 'base_resp' in data:
                                base_resp = data['base_resp']
                                status_code = base_resp.get('status_code', 0)
                                if status_code != 0:
                                    status_msg = base_resp.get('status_msg', '未知错误')
                                    logger.error(f"❌ MiniMax 错误码 {status_code}: {status_msg}")
                                    
                                    if status_code == 1008:
                                        return "❌ 余额不足，请充值", [], {}
                                    elif status_code == 1002:
                                        return "⚠️ 触发限流，请稍后重试", [], {}
                                    elif status_code == 1004:
                                        return "❌ API Key 无效", [], {}
                                    elif status_code == 1039:
                                        return "❌ Token 超出限制", [], {}
                        
                        except json.JSONDecodeError as e:
                            logger.warning(f"⚠️ JSON 解析失败：{e}")
                            continue
            
            call_duration = (datetime.now() - call_start).total_seconds()
            
            logger.info(f"✅ 流式调用完成 - 耗时{call_duration:.2f}秒")
            
            call_metadata = {
                'duration_seconds': call_duration,
                'chunk_count': chunk_count,
                'reasoning_length': len(reasoning_content),
                'content_length': len(full_content),
                'tool_calls_count': len(tool_calls),
                'full_message': last_message,
                'total_tokens': 0,
                'reasoning_tokens': 0,
                'request_id': request_id
            }
            
            # 过滤 think 标签
            full_content = filter_model_output(full_content)
            
            return full_content, tool_calls, call_metadata
            
        except requests.Timeout:
            last_error = "请求超时"
            logger.warning(f"⚠️ 请求超时 (尝试 {attempt+1}/{max_retries})")
            if attempt < max_retries - 1:
                time.sleep(retry_delay * (2 ** attempt))
                continue
            return "⏱️ 请求超时，请稍后再试", [], {}
        except requests.ConnectionError:
            last_error = "网络连接失败"
            logger.warning(f"🔌 网络连接失败 (尝试 {attempt+1}/{max_retries})")
            if attempt < max_retries - 1:
                time.sleep(retry_delay * (2 ** attempt))
                continue
            return "🔌 网络连接失败，请检查网络", [], {}
        except Exception as e:
            last_error = str(e)
            logger.error(f"❌ 模型调用异常：{str(e)}", exc_info=True)
            return f"⚠️ 模型调用异常：{str(e)}", [], {}
    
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


# ============================================
# Function Calling 循环支持
# ============================================

def call_minimax_with_messages(
    messages: List[Dict[str, Any]],
    tools: Optional[List[Dict[str, Any]]] = None,
    max_tokens: int = 8192,
    temperature: float = 1.0,
    stream: bool = False
) -> Tuple[str, List[Dict]]:
    """
    支持完整 messages 的模型调用（Function Calling 循环专用）
    
    Args:
        messages: 完整的消息历史（含 system/user/assistant/tool 消息）
        tools: 工具定义列表
        max_tokens: 最大 token 数
        temperature: 温度参数
        stream: 是否流式输出
    
    Returns:
        (reply, tool_calls)
        - reply: 文本回复（可能为空）
        - tool_calls: 工具调用列表（可能为空）
    """
    import requests
    import os
    
    # 获取 API 密钥
    api_key = os.getenv('MINIMAX_API_KEY')
    group_id = os.getenv('MINIMAX_GROUP_ID')
    
    if not api_key or not group_id:
        logger.error("❌ 缺少 MiniMax API 密钥")
        return "", []
    
    # 构建请求
    url = "https://api.minimax.chat/v1/text/chatcompletion_v2"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    # 准备消息（过滤空内容）
    prepared_messages = []
    for msg in messages:
        prepared_msg = {"role": msg["role"]}
        
        # 处理 content
        if "content" in msg:
            prepared_msg["content"] = msg["content"] if msg["content"] else ""
        
        # 处理 tool_calls
        if "tool_calls" in msg and msg["tool_calls"]:
            prepared_msg["tool_calls"] = msg["tool_calls"]
        
        # 处理 tool_call_id
        if "tool_call_id" in msg:
            prepared_msg["tool_call_id"] = msg["tool_call_id"]
        
        # 处理 name
        if "name" in msg:
            prepared_msg["name"] = msg["name"]
        
        prepared_messages.append(prepared_msg)
    
    payload = {
        "model": "MiniMax-M2.7",
        "messages": prepared_messages,
        "max_completion_tokens": max_tokens,
        "temperature": temperature,
        "stream": stream
    }
    
    # 添加工具定义
    if tools:
        payload["tools"] = tools
    
    try:
        logger.info(f"📡 调用 MiniMax API (messages 数量：{len(messages)}, tools: {len(tools) if tools else 0})")
        
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        
        result = response.json()
        
        # 解析响应
        choices = result.get("choices", [])
        if not choices:
            logger.warning("⚠️ MiniMax 返回空响应")
            return "", []
        
        message = choices[0].get("message", {})
        reply = message.get("content", "")
        tool_calls = message.get("tool_calls", [])
        
        # 过滤 think 标签
        if reply:
            reply = filter_model_output(reply)
        
        logger.info(f"✅ MiniMax 响应完成 - 回复长度：{len(reply) if reply else 0}, 工具调用：{len(tool_calls)}")
        
        return reply, tool_calls
        
    except requests.Timeout:
        logger.error("❌ MiniMax API 请求超时")
        return "", []
    except Exception as e:
        logger.error(f"❌ MiniMax API 调用失败：{e}", exc_info=True)
        return "", []
