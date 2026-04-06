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
        "description": "执行 Python 代码或 Shell 命令。",
        "input_schema": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "代码或命令"}
            },
            "required": ["code"]
        }
    },
    {
        "name": "read_file",
        "description": "读取文件内容。",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "文件路径"}
            },
            "required": ["file_path"]
        }
    },
    {
        "name": "write_file",
        "description": "写入文件内容。",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string"},
                "content": {"type": "string"}
            },
            "required": ["file_path", "content"]
        }
    },
    {
        "name": "web_search",
        "description": "搜索网页信息。",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"}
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
    parts = []
    
    if SOUL_FILE.exists():
        try:
            with open(SOUL_FILE, 'r', encoding='utf-8') as f:
                content = f.read()[:6000]
            parts.append(content)
        except Exception as e:
            logger.warning(f"读取 SOUL.md 失败：{e}")
    
    if USER_FILE.exists():
        try:
            with open(USER_FILE, 'r', encoding='utf-8') as f:
                content = f.read()[:1000]
            parts.append(f"# 用户信息\n{content}")
        except Exception as e:
            logger.warning(f"读取 USER.md 失败：{e}")
    
    if parts:
        return "\n\n".join(parts)
    
    return "你是炁 🌬️，归朴系统的 AI。"


def call_minimax_with_tools(
    message: str, 
    context: List[Dict] = None,
    tool_result: Dict = None,
    tool_call: Dict = None,
    channel: str = 'webchat'
) -> Tuple[str, Optional[Dict], Optional[Dict]]:
    """
    使用 Anthropic SDK 调用 MiniMax API
    
    MiniMax 响应包含多个 content blocks:
    - thinking: 思维过程
    - text: 文本回复
    - tool_use: 工具调用
    """
    client = get_client()
    if client is None:
        return "⚠️ 模型客户端未初始化", None, None
    
    messages = _build_messages(message, context, tool_result, tool_call)
    system_prompt = load_qi_system_prompt()
    
    logger.info(f"调用模型，消息数: {len(messages)}")
    
    try:
        response = client.messages.create(
            model='MiniMax-M2.7',
            max_tokens=4096,
            system=system_prompt,
            messages=messages,
            tools=TOOLS_SCHEMA,
            temperature=1.0
        )
        
        logger.info(f"响应: {len(response.content)} 个块")
        
        # 解析响应 - MiniMax 返回 thinking + text/tool_use
        reply = ""
        tool_call_meta = None
        thinking = ""
        
        for block in response.content:
            block_type = getattr(block, 'type', None)
            
            if block_type == "thinking":
                # 思维过程
                thinking = getattr(block, 'thinking', '')
                logger.debug(f"Thinking: {thinking[:100]}...")
                
            elif block_type == "text":
                # 文本回复
                reply += getattr(block, 'text', '')
                
            elif block_type == "tool_use":
                # 工具调用
                tool_call_meta = {
                    'tool_id': block.id,
                    'tool_name': block.name,
                    'tool_args': dict(block.input) if block.input else {}
                }
                logger.info(f"工具调用: {block.name}")
        
        # 如果没有 text 但有 tool_use，返回空（表示要执行工具）
        if not reply and tool_call_meta:
            logger.info("模型请求工具调用")
        
        # 工具结果元数据
        tool_result_meta = None
        if tool_result:
            tool_result_meta = {
                'success': tool_result.get('success', False),
                'output': str(tool_result.get('output', ''))[:500],
                'execution_time': tool_result.get('execution_time', 0),
                'error': tool_result.get('error')
            }
        
        logger.info(f"回复长度: {len(reply)}, 工具调用: {tool_call_meta}")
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
    """构建消息列表"""
    messages = []
    
    # 添加对话历史
    if context:
        for msg in context[-5:]:
            role = msg.get('role', 'user')
            content = msg.get('content', '')
            if role == 'system':
                continue
            if content:
                messages.append({"role": role, "content": content[:500]})
    
    # 添加工具调用和结果
    if tool_result and tool_call:
        messages.append({
            "role": "assistant",
            "content": [
                {"type": "tool_use", "id": tool_call['tool_id'], 
                 "name": tool_call['tool_name'], "input": tool_call['tool_args']}
            ]
        })
        
        tool_content = _format_tool_result(tool_result)
        messages.append({
            "role": "user",
            "content": [
                {"type": "tool_result", "tool_use_id": tool_call['tool_id'], "content": tool_content}
            ]
        })
    else:
        messages.append({"role": "user", "content": message})
    
    return messages


def _format_tool_result(tool_result: Dict) -> str:
    """格式化工具结果"""
    if tool_result.get('success'):
        output = str(tool_result.get('output', ''))[:1000]
        return f"成功: {output}"
    else:
        return f"失败: {tool_result.get('error', '未知错误')}"


def call_minimax(message: str, context: List[Dict] = None, tool_result: Dict = None, channel: str = 'webchat') -> str:
    """调用 MiniMax API（兼容旧接口）"""
    reply, _, _ = call_minimax_with_tools(message, context, tool_result, channel=channel)
    return reply


def format_tool_result(tool_result: Dict) -> str:
    """格式化工具结果"""
    return _format_tool_result(tool_result)