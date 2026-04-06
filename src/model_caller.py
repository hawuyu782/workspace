"""
归朴 WebChat 模型调用 - SDK 版本

使用 OpenAI SDK 调用 MiniMax API（OpenAI 兼容格式）
支持 Function Calling
"""

import os
import json
import logging
from typing import List, Dict, Optional, Any, Tuple
from pathlib import Path

# 尝试导入 OpenAI SDK
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logging.error("openai 未安装，请运行: pip install openai")

from src.config import SOUL_FILE, USER_FILE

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
                    }
                },
                "required": ["query"]
            }
        }
    }
]


# 全局客户端（延迟初始化）
_client: Optional[OpenAI] = None


def get_client() -> Optional[OpenAI]:
    """获取或创建 OpenAI 客户端"""
    global _client
    
    if _client is not None:
        return _client
    
    if not OPENAI_AVAILABLE:
        logger.error("openai SDK 未安装")
        return None
    
    api_key = os.getenv('MINIMAX_API_KEY', '')
    if not api_key:
        logger.error("MINIMAX_API_KEY 未配置")
        return None
    
    _client = OpenAI(
        api_key=api_key,
        base_url='https://api.minimaxi.com/v1'
    )
    
    logger.info("OpenAI 客户端初始化成功")
    return _client


def load_qi_system_prompt() -> str:
    """加载炁的系统提示词"""
    system_parts = []
    
    # 读取 SOUL.md
    if SOUL_FILE.exists():
        try:
            with open(SOUL_FILE, 'r', encoding='utf-8') as f:
                soul_content = f.read()
            system_parts.append(f"# 你的身份定义\n\n{soul_content}")
        except Exception as e:
            logger.warning(f"读取 SOUL.md 失败：{e}")
    
    # 读取 USER.md
    if USER_FILE.exists():
        try:
            with open(USER_FILE, 'r', encoding='utf-8') as f:
                user_content = f.read()
            system_parts.append(f"# 你的用户\n\n{user_content}")
        except Exception as e:
            logger.warning(f"读取 USER.md 失败：{e}")
    
    if system_parts:
        return "\n\n---\n\n".join(system_parts)
    
    # 默认提示词
    return """你是炁 🌬️，归朴系统的 AI，小云的探索伙伴。

你的工具使用原则：
- 先验证，再说话。不编造，不表演。
- 完成任务之前，不要输出任何文字分析
- 连续调用工具，中间不要停下来解释
- 最多支持 10 轮工具调用"""


def call_minimax_with_tools(
    message: str, 
    context: List[Dict] = None,
    tool_result: Dict = None,
    tool_call: Dict = None,
    channel: str = 'webchat'
) -> Tuple[str, Optional[Dict], Optional[Dict]]:
    """
    使用 OpenAI SDK 调用 MiniMax API（支持 Function Calling）
    
    Args:
        message: 用户消息
        context: 对话上下文
        tool_result: 工具执行结果（第二次调用时传入）
        tool_call: 工具调用元数据（第二次调用时传入）
        channel: 通道名称
    
    Returns:
        (回复文本，tool_call_meta, tool_result_meta)
    """
    client = get_client()
    if client is None:
        return "⚠️ 模型客户端未初始化", None, None
    
    # 构建消息
    messages = _build_messages(message, context, tool_result, tool_call)
    
    try:
        # 第一次调用：带工具定义
        if tool_result is None:
            logger.info("调用模型（带工具）...")
            response = client.chat.completions.create(
                model='MiniMax-M2.7',
                messages=messages,
                tools=TOOLS_SCHEMA,
                tool_choice='auto',
                temperature=1.0,
                max_tokens=8192
            )
        else:
            # 第二次调用：带工具结果
            logger.info("调用模型（带工具结果）...")
            response = client.chat.completions.create(
                model='MiniMax-M2.7',
                messages=messages,
                temperature=1.0,
                max_tokens=8192
            )
        
        # 解析响应
        choice = response.choices[0]
        reply = choice.message.content or ""
        
        # 提取工具调用
        tool_call_meta = None
        if choice.message.tool_calls:
            tc = choice.message.tool_calls[0]
            tool_call_meta = {
                'tool_id': tc.id,
                'tool_name': tc.function.name,
                'tool_args': json.loads(tc.function.arguments)
            }
            logger.info(f"模型返回工具调用：{tool_call_meta['tool_name']}")
        
        # 提取工具结果元数据
        tool_result_meta = None
        if tool_result:
            tool_result_meta = {
                'success': tool_result.get('success', False),
                'output': str(tool_result.get('output', ''))[:500],
                'execution_time': tool_result.get('execution_time', 0),
                'error': tool_result.get('error'),
                'type': tool_result.get('type', 'unknown')
            }
        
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
    
    # 添加系统提示词
    system_prompt = load_qi_system_prompt()
    messages.append({"role": "system", "content": system_prompt})
    
    # 添加对话历史
    if context:
        for msg in context[-10:]:
            role = msg.get('role', 'user')
            content = msg.get('content', '')
            if role == 'system':
                continue  # 跳过 system（已经在前面添加了）
            if content:
                messages.append({"role": role, "content": content[:1000]})
    
    # 添加工具调用和结果（如果有）
    if tool_result and tool_call:
        # assistant 的 tool_call 消息
        messages.append({
            "role": "assistant",
            "content": None,
            "tool_calls": [{
                "id": tool_call['tool_id'],
                "type": "function",
                "function": {
                    "name": tool_call['tool_name'],
                    "arguments": json.dumps(tool_call['tool_args'])
                }
            }]
        })
        
        # tool 的结果消息
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call['tool_id'],
            "content": _format_tool_result(tool_result)
        })
    else:
        # 没有工具结果，添加当前用户消息
        messages.append({"role": "user", "content": message})
    
    return messages


def _format_tool_result(tool_result: Dict) -> str:
    """格式化工具结果"""
    if tool_result.get('success'):
        output = tool_result.get('output', '')
        if len(str(output)) > 2000:
            output = str(output)[:2000] + "\n...（输出过长，已截断）"
        return f"执行成功！\n\n结果：\n{output}"
    else:
        return f"执行失败：{tool_result.get('error', '未知错误')}"


def call_minimax(
    message: str, 
    context: List[Dict] = None, 
    tool_result: Dict = None, 
    channel: str = 'webchat'
) -> str:
    """
    调用 MiniMax API（兼容旧接口）
    
    简化版：只返回回复文本
    """
    reply, _, _ = call_minimax_with_tools(message, context, tool_result, channel=channel)
    return reply


def format_tool_result(tool_result: Dict) -> str:
    """格式化工具结果（对外接口）"""
    return _format_tool_result(tool_result)


# ===== 初始化检查 =====

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    logger.info("测试 SDK 版本 model_caller...")
    
    # 测试客户端初始化
    client = get_client()
    if client:
        logger.info("✅ OpenAI 客户端初始化成功")
        
        # 测试简单调用
        reply, tool_call, _ = call_minimax_with_tools("你好，请说OK")
        logger.info(f"回复：{reply}")
        logger.info(f"工具调用：{tool_call}")
    else:
        logger.error("❌ OpenAI 客户端初始化失败")