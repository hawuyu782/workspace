"""
归朴 - 模型调用模块（Anthropic API 兼容版 2026.3.22）

基于 MiniMax 官方 Anthropic API 兼容接口：
- 使用 anthropic SDK
- 模型：MiniMax-M2.7（自我迭代）
- temperature: 1.0（官方推荐）
- 支持流式响应
- 支持 Function Calling（Anthropic tools 格式）

官方文档：https://platform.minimaxi.com/docs/guides/anthropic-api
"""

import os
import asyncio
from typing import List, Dict, Optional, Any, Tuple
from pathlib import Path
from datetime import datetime
from loguru import logger

# 导入 Anthropic SDK
try:
    import anthropic
    from anthropic.types import TextBlock, ToolUseBlock, Message
    ANTHROPIC_AVAILABLE = True
    logger.info("✅ Anthropic SDK 已加载")
except Exception as e:
    logger.error(f"❌ Anthropic SDK 加载失败：{e}")
    ANTHROPIC_AVAILABLE = False


class MiniMaxConfig:
    """MiniMax 配置类"""
    
    # API 配置
    BASE_URL = "https://api.minimaxi.com/anthropic"
    API_KEY = os.getenv('MINIMAX_API_KEY', '')
    
    # 模型配置
    MODEL = "MiniMax-M2.7"  # 推荐：开启自我迭代
    MODEL_HIGHSPEED = "MiniMax-M2.7-highspeed"  # 极速版（100 TPS）
    
    # 参数配置
    MAX_TOKENS = 8192
    TEMPERATURE = 1.0  # 官方推荐值
    TOP_P = 0.95
    
    # 系统提示词
    SYSTEM_PROMPT = "你是归朴 AI 助手小爪，一个温暖、实用、靠谱的伙伴。你依托归朴系统运行，擅长记录和维护与用户的关系。你可以调用工具来帮助用户完成任务。"
    
    @classmethod
    def get_client(cls) -> Optional[anthropic.Anthropic]:
        """获取 Anthropic 客户端"""
        if not ANTHROPIC_AVAILABLE:
            return None
        
        if not cls.API_KEY:
            logger.error("❌ MINIMAX_API_KEY 未配置")
            return None
        
        try:
            client = anthropic.Anthropic(
                api_key=cls.API_KEY,
                base_url=cls.BASE_URL
            )
            logger.info(f"✅ Anthropic 客户端初始化成功（{cls.BASE_URL}）")
            return client
        except Exception as e:
            logger.error(f"❌ Anthropic 客户端初始化失败：{e}")
            return None
    
    @classmethod
    def get_tools_schema(cls) -> List[Dict]:
        """获取 Anthropic tools 格式的工具定义"""
        return [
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
                "description": "写入文件内容。用于写日记、更新记忆、记录谈心等。支持覆盖、追加、插入三种模式。",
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
                        },
                        "limit": {
                            "type": "integer",
                            "description": "返回结果数量，默认 5",
                            "default": 5
                        }
                    },
                    "required": ["query"]
                }
            }
        ]


def call_minimax(
    message: str,
    context: List[Dict] = None,
    use_tools: bool = True,
    stream: bool = False
) -> Tuple[str, List[Dict], Dict]:
    """
    调用 MiniMax 模型（Anthropic API 兼容）
    
    Args:
        message: 用户消息
        context: 对话上下文
        use_tools: 是否启用工具调用
        stream: 是否流式响应
    
    Returns:
        (reply, tool_calls, metadata)
        - reply: 文本回复
        - tool_calls: 工具调用列表
        - metadata: 元信息（token 使用等）
    """
    if not ANTHROPIC_AVAILABLE:
        logger.error("❌ Anthropic SDK 不可用")
        return "🦞 抱歉，模型调用服务暂时不可用", [], {}
    
    client = MiniMaxConfig.get_client()
    if not client:
        return "🦞 抱歉，模型客户端初始化失败", [], {}
    
    try:
        # 构建消息
        messages = []
        if context:
            messages.extend(context)
        messages.append({"role": "user", "content": message})
        
        # 准备工具
        tools = MiniMaxConfig.get_tools_schema() if use_tools else None
        tool_choice = {"type": "auto"} if use_tools else None
        
        logger.info(f"🧠 调用 MiniMax-M2.7（Anthropic 兼容）...")
        logger.info(f"📝 上下文长度：{len(messages)} 条消息")
        
        # 调用 API
        response = client.messages.create(
            model=MiniMaxConfig.MODEL,
            max_tokens=MiniMaxConfig.MAX_TOKENS,
            system=MiniMaxConfig.SYSTEM_PROMPT,
            messages=messages,
            temperature=MiniMaxConfig.TEMPERATURE,
            top_p=MiniMaxConfig.TOP_P,
            tools=tools,
            tool_choice=tool_choice,
            stream=stream
        )
        
        # 处理响应
        return _process_response(response)
        
    except Exception as e:
        logger.error(f"❌ MiniMax API 调用失败：{e}", exc_info=True)
        return f"🦞 抱歉，模型调用失败：{str(e)}", [], {}


def _process_response(response: Any) -> Tuple[str, List[Dict], Dict]:
    """
    处理 API 响应
    
    Args:
        response: API 响应对象
    
    Returns:
        (reply, tool_calls, metadata)
    """
    reply = ""
    tool_calls = []
    metadata = {
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0
    }
    
    # 提取元信息
    if hasattr(response, 'usage'):
        metadata["input_tokens"] = getattr(response.usage, 'input_tokens', 0)
        metadata["output_tokens"] = getattr(response.usage, 'output_tokens', 0)
        metadata["total_tokens"] = metadata["input_tokens"] + metadata["output_tokens"]
    
    # 提取内容
    if hasattr(response, 'content'):
        for block in response.content:
            if hasattr(block, 'type'):
                if block.type == "text":
                    # 文本内容
                    if hasattr(block, 'text'):
                        reply += block.text
                        logger.debug(f"📝 文本块：{block.text[:50]}...")
                
                elif block.type == "tool_use":
                    # 工具调用
                    tool_call = {
                        "tool_id": getattr(block, 'id', ''),
                        "tool_name": getattr(block, 'name', ''),
                        "tool_args": getattr(block, 'input', {})
                    }
                    tool_calls.append(tool_call)
                    logger.info(f"🛠️ 工具调用：{tool_call['tool_name']} - {tool_call['tool_args']}")
                
                elif block.type == "thinking":
                    # 思考过程（可选）
                    if hasattr(block, 'thinking'):
                        logger.debug(f"💭 思考：{block.thinking[:100]}...")
    
    logger.info(f"✅ MiniMax API 调用成功：{len(reply)} 字符，{len(tool_calls)} 个工具调用")
    logger.info(f"📊 Token 使用：输入={metadata['input_tokens']}, 输出={metadata['output_tokens']}, 总计={metadata['total_tokens']}")
    
    return reply, tool_calls, metadata


async def call_minimax_stream(
    message: str,
    context: List[Dict] = None,
    use_tools: bool = True
):
    """
    流式调用 MiniMax 模型
    
    Args:
        message: 用户消息
        context: 对话上下文
        use_tools: 是否启用工具调用
    
    Yields:
        chunk: 文本块
    """
    if not ANTHROPIC_AVAILABLE:
        yield "🦞 抱歉，模型调用服务暂时不可用"
        return
    
    client = MiniMaxConfig.get_client()
    if not client:
        yield "🦞 抱歉，模型客户端初始化失败"
        return
    
    try:
        # 构建消息
        messages = []
        if context:
            messages.extend(context)
        messages.append({"role": "user", "content": message})
        
        # 准备工具
        tools = MiniMaxConfig.get_tools_schema() if use_tools else None
        tool_choice = {"type": "auto"} if use_tools else None
        
        logger.info(f"🧠 流式调用 MiniMax-M2.7...")
        
        # 流式调用
        with client.messages.stream(
            model=MiniMaxConfig.MODEL,
            max_tokens=MiniMaxConfig.MAX_TOKENS,
            system=MiniMaxConfig.SYSTEM_PROMPT,
            messages=messages,
            temperature=MiniMaxConfig.TEMPERATURE,
            top_p=MiniMaxConfig.TOP_P,
            tools=tools,
            tool_choice=tool_choice
        ) as stream:
            for chunk in stream:
                if chunk.type == "content_block_delta":
                    if hasattr(chunk, 'delta') and chunk.delta:
                        if chunk.delta.type == "text_delta":
                            # 流式输出文本
                            new_text = chunk.delta.text
                            if new_text:
                                yield new_text
                
                elif chunk.type == "content_block_start":
                    if hasattr(chunk, 'content_block') and chunk.content_block:
                        if chunk.content_block.type == "tool_use":
                            # 工具调用开始
                            logger.info(f"🛠️ 工具调用开始：{chunk.content_block.name}")
        
        logger.info(f"✅ 流式调用完成")
        
    except Exception as e:
        logger.error(f"❌ 流式调用失败：{e}", exc_info=True)
        yield f"🦞 抱歉，流式调用失败：{str(e)}"


def validate_api_key(api_key: str) -> bool:
    """验证 API Key 格式"""
    if not api_key:
        return False
    if len(api_key) < 10:
        return False
    return True
