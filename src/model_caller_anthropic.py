"""
归朴 - 模型调用模块（Anthropic API 兼容 + 多轮工具调度 2026.3.22 v2）

基于 MiniMax 官方指南：
- 多轮 Function Call 调度
- 完整回传 response.content（保持思维链连续性）
- Interleaved Thinking（思考 - 工具 - 回复）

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
    from anthropic.types import TextBlock, ToolUseBlock, ThinkingBlock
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
    MAX_TOKENS = 8192
    TEMPERATURE = 1.0  # 官方推荐值
    TOP_P = 0.95
    
    # 系统提示词
    SYSTEM_PROMPT = "你是归朴 AI 助手小爪，一个温暖、实用、靠谱的伙伴。你依托归朴系统运行，擅长记录和维护与用户的关系。你可以调用工具来帮助用户完成任务。"
    
    # 最大工具调用轮数
    MAX_TOOL_CALL_ROUNDS = 5
    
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
                "description": "执行 Python 代码或 Shell 命令",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "code": {
                            "type": "string",
                            "description": "要执行的代码或命令"
                        }
                    },
                    "required": ["code"]
                }
            }
        ]


def call_minimax_with_tool_loop(
    message: str,
    context: List[Dict] = None,
    max_rounds: int = None
) -> Tuple[str, List[Dict], Dict]:
    """
    调用 MiniMax 模型（多轮工具调用调度）
    
    官方指南核心：
    1. 必须将完整的 response.content 回传到消息历史
    2. 包含 thinking/text/tool_use 所有块
    3. 保持思维链连续性
    
    Args:
        message: 用户消息
        context: 对话上下文
        max_rounds: 最大工具调用轮数
    
    Returns:
        (reply, tool_calls, metadata)
    """
    if not ANTHROPIC_AVAILABLE:
        logger.error("❌ Anthropic SDK 不可用")
        return "🦞 抱歉，模型调用服务暂时不可用", [], {}
    
    client = MiniMaxConfig.get_client()
    if not client:
        return "🦞 抱歉，模型客户端初始化失败", [], {}
    
    max_rounds = max_rounds or MiniMaxConfig.MAX_TOOL_CALL_ROUNDS
    tools = MiniMaxConfig.get_tools_schema()
    
    # 构建消息历史
    messages = []
    if context:
        # context 现在是 List[Dict] 格式（来自 core_integration._build_context）
        messages.extend(context)
    messages.append({"role": "user", "content": message})
    
    logger.info(f"📚 上下文消息数：{len(messages)}")
    
    logger.info(f"🧠 开始多轮工具调用（最大{max_rounds}轮）...")
    
    all_tool_calls = []
    metadata = {
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "tool_call_rounds": 0
    }
    
    # 多轮工具调用循环
    for round_num in range(max_rounds):
        logger.info(f"🔄 第 {round_num + 1} 轮调用...")
        
        try:
            # 调用模型
            response = client.messages.create(
                model=MiniMaxConfig.MODEL,
                max_tokens=MiniMaxConfig.MAX_TOKENS,
                system=MiniMaxConfig.SYSTEM_PROMPT,
                messages=messages,
                temperature=MiniMaxConfig.TEMPERATURE,
                top_p=MiniMaxConfig.TOP_P,
                tools=tools  # SDK 自动决定是否调用工具
            )
            
            # 更新元信息
            if hasattr(response, 'usage'):
                metadata["input_tokens"] += getattr(response.usage, 'input_tokens', 0)
                metadata["output_tokens"] += getattr(response.usage, 'output_tokens', 0)
                metadata["total_tokens"] = metadata["input_tokens"] + metadata["output_tokens"]
            
            # ⭐ 关键：处理响应块
            has_tool_use = False
            reply_text = ""
            
            for block in response.content:
                # 安全获取 type 属性
                block_type = getattr(block, 'type', None)
                if block_type:
                    if block_type == "text":
                        # 文本内容
                        if hasattr(block, 'text'):
                            reply_text += block.text
                            logger.debug(f"📝 文本：{block.text[:50]}...")
                    
                    elif block_type == "tool_use":
                        # 工具调用
                        has_tool_use = True
                        tool_call = {
                            "tool_id": getattr(block, 'id', ''),
                            "tool_name": getattr(block, 'name', ''),
                            "tool_args": getattr(block, 'input', {})
                        }
                        all_tool_calls.append(tool_call)
                        logger.info(f"🛠️ 工具调用：{tool_call['tool_name']} - {tool_call['tool_args']}")
                    
                    elif block_type == "thinking":
                        # 思考过程
                        if hasattr(block, 'thinking'):
                            logger.debug(f"💭 思考：{block.thinking[:100]}...")
            
            # ⭐ 关键：将完整的 response.content 回传到消息历史
            messages.append({
                "role": "assistant",
                "content": response.content  # 完整回传所有块
            })
            
            # 如果没有工具调用，直接返回
            if not has_tool_use:
                logger.info(f"✅ 第{round_num + 1}轮完成，无需工具调用")
                break
            
            # 有工具调用，执行工具
            logger.info(f"🔨 执行 {len([b for b in response.content if getattr(b, 'type', None) == 'tool_use'])} 个工具...")
            
            # 执行工具并收集结果
            tool_results = []
            for block in response.content:
                if hasattr(block, 'type') and block.type == "tool_use":
                    tool_result = _execute_tool(
                        block.name,
                        block.input,
                        getattr(block, 'id', '')
                    )
                    tool_results.append(tool_result)
            
            # 添加工具结果到消息历史
            if tool_results:
                messages.append({
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": tr["tool_use_id"],
                            "content": tr["content"]
                        }
                        for tr in tool_results
                    ]
                })
                logger.info(f"📊 工具结果已添加：{len(tool_results)} 个")
            
            metadata["tool_call_rounds"] = round_num + 1
            
        except Exception as e:
            logger.error(f"❌ 第{round_num + 1}轮调用失败：{e}", exc_info=True)
            break
    
    # 提取最终回复
    final_reply = reply_text if reply_text else "🦞 抱歉，我没有理解你的问题..."
    
    logger.info(f"✅ 多轮工具调用完成：{metadata['tool_call_rounds']} 轮，{len(all_tool_calls)} 个工具调用")
    logger.info(f"📊 Token 使用：输入={metadata['input_tokens']}, 输出={metadata['output_tokens']}, 总计={metadata['total_tokens']}")
    
    return final_reply, all_tool_calls, metadata


def _execute_tool(tool_name: str, tool_args: Dict, tool_id: str) -> Dict:
    """
    执行工具
    
    Args:
        tool_name: 工具名称
        tool_args: 工具参数
        tool_id: 工具调用 ID
    
    Returns:
        {"tool_use_id": ..., "content": ...}
    """
    logger.info(f"🔨 执行工具：{tool_name}({tool_args})")
    
    try:
        if tool_name == "execute_code":
            code = tool_args.get('code', '')
            # 执行代码
            import subprocess
            result = subprocess.run(
                ['python3', '-c', code],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = result.stdout if result.stdout else result.stderr
            logger.info(f"📊 工具结果：{output[:200]}...")
            return {
                "tool_use_id": tool_id,
                "content": output
            }
        else:
            logger.warning(f"⚠️ 未知工具：{tool_name}")
            return {
                "tool_use_id": tool_id,
                "content": f"错误：未知工具 {tool_name}"
            }
    
    except Exception as e:
        logger.error(f"❌ 工具执行失败：{e}")
        return {
            "tool_use_id": tool_id,
            "content": f"错误：{str(e)}"
        }


def call_minimax(
    message: str,
    context: List[Dict] = None,
    use_tools: bool = True,
    stream: bool = False
) -> Tuple[str, List[Dict], Dict]:
    """
    调用 MiniMax 模型（兼容旧接口）
    
    Args:
        message: 用户消息
        context: 对话上下文
        use_tools: 是否启用工具调用
        stream: 是否流式响应
    
    Returns:
        (reply, tool_calls, metadata)
    """
    if use_tools:
        # 使用多轮工具调用调度
        return call_minimax_with_tool_loop(message, context)
    else:
        # 简单调用（不调用工具）
        return _call_minimax_simple(message, context)


def _call_minimax_simple(
    message: str,
    context: List[Dict] = None
) -> Tuple[str, List[Dict], Dict]:
    """简单调用（不使用工具）"""
    if not ANTHROPIC_AVAILABLE:
        return "🦞 抱歉，模型调用服务暂时不可用", [], {}
    
    client = MiniMaxConfig.get_client()
    if not client:
        return "🦞 抱歉，模型客户端初始化失败", [], {}
    
    try:
        messages = []
        if context:
            messages.extend(context)
        messages.append({"role": "user", "content": message})
        
        response = client.messages.create(
            model=MiniMaxConfig.MODEL,
            max_tokens=MiniMaxConfig.MAX_TOKENS,
            system=MiniMaxConfig.SYSTEM_PROMPT,
            messages=messages,
            temperature=MiniMaxConfig.TEMPERATURE,
            top_p=MiniMaxConfig.TOP_P
        )
        
        reply = ""
        for block in response.content:
            if hasattr(block, 'type') and block.type == "text":
                if hasattr(block, 'text'):
                    reply += block.text
        
        metadata = {
            "input_tokens": getattr(response.usage, 'input_tokens', 0),
            "output_tokens": getattr(response.usage, 'output_tokens', 0),
            "total_tokens": 0
        }
        metadata["total_tokens"] = metadata["input_tokens"] + metadata["output_tokens"]
        
        return reply, [], metadata
    
    except Exception as e:
        logger.error(f"❌ 简单调用失败：{e}", exc_info=True)
        return f"🦞 抱歉，模型调用失败：{str(e)}", [], {}


async def call_minimax_stream(
    message: str,
    context: List[Dict] = None,
    use_tools: bool = True
):
    """流式调用（暂不支持工具）"""
    if not ANTHROPIC_AVAILABLE:
        yield "🦞 抱歉，模型调用服务暂时不可用"
        return
    
    client = MiniMaxConfig.get_client()
    if not client:
        yield "🦞 抱歉，模型客户端初始化失败"
        return
    
    try:
        messages = []
        if context:
            messages.extend(context)
        messages.append({"role": "user", "content": message})
        
        tools = MiniMaxConfig.get_tools_schema() if use_tools else None
        
        with client.messages.stream(
            model=MiniMaxConfig.MODEL,
            max_tokens=MiniMaxConfig.MAX_TOKENS,
            system=MiniMaxConfig.SYSTEM_PROMPT,
            messages=messages,
            temperature=MiniMaxConfig.TEMPERATURE,
            top_p=MiniMaxConfig.TOP_P,
            tools=tools
        ) as stream:
            for chunk in stream:
                if chunk.type == "content_block_delta":
                    if hasattr(chunk, 'delta') and chunk.delta:
                        if chunk.delta.type == "text_delta":
                            new_text = chunk.delta.text
                            if new_text:
                                yield new_text
        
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
