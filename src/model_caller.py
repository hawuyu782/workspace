"""
归朴 WebChat 模型调用 - Anthropic SDK 版本

使用 Anthropic SDK 调用 MiniMax API（官方推荐）
支持 Function Calling 和 Thinking
"""

import os
import json
import logging
from typing import List, Dict, Optional, Tuple
from pathlib import Path

# 尝试导入 Anthropic SDK
try:
    from anthropic import Anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False
    logging.error("anthropic 未安装，请运行: pip install anthropic")

from src.config import SOUL_FILE, USER_FILE

# 初始化 logger
logger = logging.getLogger(__name__)


# 定义工具 Schema（Anthropic 格式）
TOOLS_SCHEMA = [
    {
        "name": "execute_code",
        "description": "执行 Python 代码或 Shell 命令。用于计算、数据处理、系统命令、查进程、看日志等任务。",
        "input_schema": {
            "type": "object",
            "properties": {
                "code": {
                    "type": "string",
                    "description": "要执行的 Python 代码或 Shell 命令。例如：'print(2+2)' 或 'ip addr'"
                }
            },
            "required": ["code"]
        }
    },
    {
        "name": "read_file",
        "description": "读取文件内容。用于读取专属文件、memory 文件、共同记忆等。",
        "input_schema": {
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
    },
    {
        "name": "write_file",
        "description": "写入文件内容。用于写日记、更新记忆、记录谈心等。",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "文件路径"
                },
                "content": {
                    "type": "string",
                    "description": "要写入的内容"
                }
            },
            "required": ["file_path", "content"]
        }
    },
    {
        "name": "web_search",
        "description": "搜索网页信息。用于查找新闻、资料、代码示例等。",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "搜索关键词"
                }
            },
            "required": ["query"]
        }
    }
]


# 全局客户端
_client: Optional[Anthropic] = None


def get_client() -> Optional[Anthropic]:
    """获取或创建 Anthropic 客户端"""
    global _client
    
    if _client is not None:
        return _client
    
    if not ANTHROPIC_AVAILABLE:
        logger.error("Anthropic SDK 未安装")
        return None
    
    api_key = os.getenv('MINIMAX_API_KEY', '')
    if not api_key:
        logger.error("MINIMAX_API_KEY 未配置")
        return None
    
    _client = Anthropic(
        api_key=api_key,
        base_url='https://api.minimaxi.com/anthropic'
    )
    
    logger.info("Anthropic 客户端初始化成功")
    return _client


def load_qi_system_prompt() -> str:
    """加载炁的系统提示词"""
    system_parts = []
    
    # 读取 SOUL.md
    if SOUL_FILE.exists():
        try:
            with open(SOUL_FILE, 'r', encoding='utf-8') as f:
                soul_content = f.read()
            if len(soul_content) > 8000:
                soul_content = soul_content[:8000] + "\n...(已截断)"
            system_parts.append(soul_content)
            logger.info(f"读取 SOUL.md: {len(soul_content)} 字符")
        except Exception as e:
            logger.warning(f"读取 SOUL.md 失败：{e}")
    
    # 读取 USER.md
    if USER_FILE.exists():
        try:
            with open(USER_FILE, 'r', encoding='utf-8') as f:
                user_content = f.read()
            if len(user_content) > 2000:
                user_content = user_content[:2000] + "\n...(已截断)"
            system_parts.append(f"# 你的用户\n\n{user_content}")
            logger.info(f"读取 USER.md: {len(user_content)} 字符")
        except Exception as e:
            logger.warning(f"读取 USER.md 失败：{e}")
    
    if system_parts:
        return "\n\n---\n\n".join(system_parts)
    
    return "你是炁 🌬️，归朴系统的 AI，小云的探索伙伴。"


def call_minimax_with_tools(
    message: str, 
    context: List[Dict] = None,
    tool_result: Dict = None,
    tool_call: Dict = None,
    channel: str = 'webchat'
) -> Tuple[str, Optional[Dict], Optional[Dict]]:
    """
    使用 Anthropic SDK 调用 MiniMax API（支持 Function Calling）
    
    按照官方指南：在多轮 Function Call 对话中，必须将完整的模型返回
    （即 assistant 消息）添加到对话历史，以保持思维链的连续性。
    """
    client = get_client()
    if client is None:
        return "⚠️ 模型客户端未初始化", None, None
    
    # 构建消息
    messages = _build_messages(message, context, tool_result, tool_call)
    system_prompt = load_qi_system_prompt()
    
    logger.info(f"构建消息: {len(messages)} 条, system prompt: {len(system_prompt)} 字符")
    
    try:
        logger.info("调用 MiniMax API (Anthropic SDK)...")
        
        response = client.messages.create(
            model='MiniMax-M2.7',
            max_tokens=4096,
            system=system_prompt,
            messages=messages,
            tools=TOOLS_SCHEMA,
            temperature=1.0  # 官方推荐
        )
        
        logger.info(f"API 响应: {len(response.content)} 个 content blocks")
        
        # 解析响应
        reply = ""
        tool_call_meta = None
        
        for block in response.content:
            if block.type == "thinking":
                # 思维链内容（可选显示）
                logger.debug(f"Thinking: {block.thinking[:100]}...")
            elif block.type == "text":
                reply += block.text
            elif block.type == "tool_use":
                # 工具调用
                tool_call_meta = {
                    'tool_id': block.id,
                    'tool_name': block.name,
                    'tool_args': block.input
                }
                logger.info(f"工具调用: {block.name}")
        
        # 构建工具结果元数据
        tool_result_meta = None
        if tool_result:
            tool_result_meta = {
                'success': tool_result.get('success', False),
                'output': str(tool_result.get('output', ''))[:500],
                'execution_time': tool_result.get('execution_time', 0),
                'error': tool_result.get('error'),
                'type': tool_result.get('type', 'unknown')
            }
        
        logger.info(f"模型回复长度: {len(reply)}")
        return reply, tool_call_meta, tool_result_meta
    
    except Exception as e:
        logger.error(f"模型调用失败：{e}", exc_info=True)
        return f"⚠️ 模型调用失败：{e}", None, None


def _build_messages(
    message: str,
    context: List[Dict] = None,
    tool_result: Dict = None,
    tool_call: Dict = None
) -> List[Dict]:
    """
    构建消息列表
    
    按照官方指南：在多轮 Function Call 对话中，必须将完整的模型返回
    （即 assistant 消息）添加到对话历史。
    """
    messages = []
    
    # 添加对话历史（跳过 system，因为已经通过 system 参数传递）
    if context:
        for msg in context[-10:]:
            role = msg.get('role', 'user')
            content = msg.get('content', '')
            if role == 'system':
                continue
            if content:
                if len(content) > 1000:
                    content = content[:1000] + "..."
                messages.append({"role": role, "content": content})
    
    # 添加工具调用和结果（按照官方指南的格式）
    if tool_result and tool_call:
        # assistant 消息包含完整的 tool_use
        messages.append({
            "role": "assistant",
            "content": [
                {
                    "type": "tool_use",
                    "id": tool_call['tool_id'],
                    "name": tool_call['tool_name'],
                    "input": tool_call['tool_args']
                }
            ]
        })
        
        # tool_result 消息
        tool_content = _format_tool_result(tool_result)
        if len(tool_content) > 2000:
            tool_content = tool_content[:2000] + "\n...（已截断）"
        
        messages.append({
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": tool_call['tool_id'],
                    "content": tool_content
                }
            ]
        })
    else:
        # 新的用户消息
        messages.append({"role": "user", "content": message})
    
    return messages


def _format_tool_result(tool_result: Dict) -> str:
    """格式化工具结果"""
    if tool_result.get('success'):
        output = tool_result.get('output', '')
        if len(str(output)) > 1500:
            output = str(output)[:1500] + "\n...（输出过长，已截断）"
        return f"执行成功！\n\n结果：\n{output}"
    else:
        return f"执行失败：{tool_result.get('error', '未知错误')}"


def call_minimax(
    message: str, 
    context: List[Dict] = None, 
    tool_result: Dict = None, 
    channel: str = 'webchat'
) -> str:
    """调用 MiniMax API（兼容旧接口）"""
    reply, _, _ = call_minimax_with_tools(message, context, tool_result, channel=channel)
    return reply


def format_tool_result(tool_result: Dict) -> str:
    """格式化工具结果（对外接口）"""
    return _format_tool_result(tool_result)