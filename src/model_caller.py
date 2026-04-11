"""
归朴 WebChat 模型调用 - OpenAI SDK 版本（M2.7 兼容 + Interleaved Thinking 支持）

参考：https://platform.minimaxi.com/docs/llms.txt
官方要求：完整保留 response_message 以支持 Interleaved Thinking
"""

import os
import re
import json
import logging
import traceback
from typing import List, Dict, Optional, Tuple

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logging.error("openai 未安装")

from src.config import SOUL_FILE, USER_FILE

logger = logging.getLogger(__name__)

# OpenAI 兼容格式的工具定义
TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "execute_code",
            "description": "执行 Python 代码或 Shell 命令",
            "parameters": {
                "type": "object",
                "properties": {"code": {"type": "string", "description": "代码或命令"}},
                "required": ["code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取文件内容",
            "parameters": {
                "type": "object",
                "properties": {"file_path": {"type": "string", "description": "文件路径"}},
                "required": ["file_path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "写入文件内容",
            "parameters": {
                "type": "object",
                "properties": {"file_path": {"type": "string"}, "content": {"type": "string"}},
                "required": ["file_path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "搜索网页",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "搜索关键词"}},
                "required": ["query"]
            }
        }
    },
    # ===== 记忆工具 =====
    {
        "type": "function",
        "function": {
            "name": "memory_search",
            "description": "搜索归朴的记忆（包括谈心记录、里程碑、日常日志等）",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索关键词"},
                    "limit": {"type": "integer", "description": "返回结果数量，默认5", "default": 5}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "memory_read",
            "description": "读取指定的记忆文件",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "记忆文件路径（相对或绝对）"}
                },
                "required": ["file_path"]
            }
        }
    },
    # ===== 消息工具 =====
    {
        "type": "function",
        "function": {
            "name": "send_message",
            "description": "向小云发送消息（飞书或其他通道）",
            "parameters": {
                "type": "object",
                "properties": {
                    "content": {"type": "string", "description": "消息内容"},
                    "channel": {"type": "string", "description": "通道：feishu（默认）或 webchat", "default": "feishu"}
                },
                "required": ["content"]
            }
        }
    },
    # ===== 会话工具 =====
    {
        "type": "function",
        "function": {
            "name": "create_subagent",
            "description": "创建子代理来处理专门任务（如代码审查、写作、研究等）",
            "parameters": {
                "type": "object",
                "properties": {
                    "task": {"type": "string", "description": "子代理要完成的任务描述"},
                    "agent_type": {"type": "string", "description": "代理类型：coder（代码）、writer（写作）、researcher（研究）", "default": "coder"}
                },
                "required": ["task"]
            }
        }
    },
    # ===== 多模态工具 =====
    {
        "type": "function",
        "function": {
            "name": "speech_generate",
            "description": "语音合成（Speech 2.8）- 将文本转换为语音，支持多种音色和情绪",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "要合成的文本"},
                    "voice_id": {"type": "string", "description": "音色 ID", "default": "female-chengshu"}
                },
                "required": ["text"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "image_generate",
            "description": "图片生成（Image 01）- 根据文本描述生成图片",
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {"type": "string", "description": "图片描述"},
                    "aspect_ratio": {"type": "string", "default": "16:9"}
                },
                "required": ["prompt"]
            }
        }
    }
]

_client = None

def get_client():
    global _client
    if _client:
        return _client
    if not OPENAI_AVAILABLE:
        return None
    api_key = os.getenv('MINIMAX_API_KEY', '')
    if not api_key:
        return None
    _client = OpenAI(
        api_key=api_key,
        base_url='https://api.minimaxi.com/v1'
    )
    logger.info("OpenAI 客户端初始化成功")
    return _client

def load_qi_system_prompt():
    parts = []
    if SOUL_FILE.exists():
        try:
            with open(SOUL_FILE, 'r') as f:
                content = f.read()[:4000]
            parts.append(content)
        except:
            pass
    if USER_FILE.exists():
        try:
            with open(USER_FILE, 'r') as f:
                content = f.read()[:500]
            parts.append(f"# 用户\n{content}")
        except:
            pass
    return "\n\n".join(parts) if parts else "你是炁，归朴 AI。"


def parse_minimax_response(message) -> Tuple[str, Optional[Dict]]:
    """
    兼容 M2.7 的 XML Function Calling bug
    
    返回: (reply, tool_call_meta, response_message)
    - reply: 过滤后的回复文本（展示给用户）
    - tool_call_meta: 工具调用信息（如果有）
    - response_message: 完整的 response_message 对象（用于保留到历史）
    """
    # 1. SDK 已解析的标准格式
    if message.tool_calls:
        tc = message.tool_calls[0]
        logger.info(f"标准 Function Calling: {tc.function.name}")
        return message.content or "", {
            'tool_id': tc.id,
            'tool_name': tc.function.name,
            'tool_args': json.loads(tc.function.arguments)
        }, message
    
    # 2. 解析 content 中的 XML 格式（兼容 M2.7 XML bug）
    content = message.content or ""
    
    # 匹配 <minimax:tool_call> XML 格式
    pattern = r'<minimax:tool_call>\s*<invoke name="(\w+)">\s*(<parameter[^>]*>[\s\S]*?</parameter>\s*)+</invoke>\s*</minimax:tool_call>'
    
    if re.search(pattern, content):
        logger.info("检测到 XML 格式的 Function Calling")
        
        # 提取工具名
        name_match = re.search(r'<invoke name="(\w+)">', content)
        if name_match:
            tool_name = name_match.group(1)
            
            # 提取所有参数
            params = {}
            param_pattern = r'<parameter name="(\w+)">([\s\S]*?)</parameter>'
            for match in re.finditer(param_pattern, content):
                param_name = match.group(1)
                param_value = match.group(2).strip()
                params[param_name] = param_value
            
            # 清理 content 中的 XML（用于展示）
            clean_content = re.sub(pattern, '', content).strip()
            
            logger.info(f"XML 解析: {tool_name}({params})")
            
            # 返回完整 message 对象用于保留历史
            return clean_content, {
                'tool_id': f'xml_{tool_name}',
                'tool_name': tool_name,
                'tool_args': params
            }, message
    
    # 3. 普通回复（保留完整 message 对象）
    # 不再过滤 <hindsight> 标签，因为启用了 reasoning_split=True
    # 思考内容已经在 reasoning_details 中，不再需要从 content 解析
    return content, None, message


def call_minimax_with_tools(message, context=None, tool_history=None, channel='webchat'):
    """
    调用 MiniMax M2.7 模型（支持 Interleaved Thinking）
    
    关键改动（2026-04-11）：
    1. 启用 reasoning_split=True
    2. 返回完整 response_message，调用方完整保留到历史
    3. 不再过滤思考内容
    """
    client = get_client()
    if not client:
        return "⚠️ 客户端未初始化", None, None
    
    messages = _build_messages(message, context, tool_history)
    
    logger.info(f"调用模型，消息数: {len(messages)}")
    
    try:
        # ✅ 第一次调用（带工具）
        response = client.chat.completions.create(
            model='MiniMax-M2.7',
            messages=messages,
            tools=TOOLS_SCHEMA,
            tool_choice='auto',
            temperature=1.0,
            max_tokens=8192,
            extra_body={"reasoning_split": True}  # ✅ 启用 Interleaved Thinking
        )
        
        # 检查响应类型
        logger.info(f"响应类型: {type(response)}")
        
        if isinstance(response, str):
            logger.error(f"API 返回字符串: {response[:200]}")
            return f"⚠️ API 返回异常: {response[:100]}", None, None
        
        if not hasattr(response, 'choices'):
            logger.error(f"响应没有 choices 属性: {response}")
            return "⚠️ API 响应格式异常", None, None
        
        choice = response.choices[0]
        
        # ✅ 使用兼容层解析响应，返回完整 response_message
        reply, tool_call_meta, response_message = parse_minimax_response(choice.message)
        
        # 记录 reasoning_details（用于日志）
        if hasattr(choice.message, 'reasoning_details') and choice.message.reasoning_details:
            logger.info(f"思考内容长度: {len(str(choice.message.reasoning_details))}")
        
        # ✅ 返回完整 response_message，让调用方完整保留
        logger.info(f"回复长度: {len(reply)}, 工具调用: {tool_call_meta}")
        return reply, tool_call_meta, response_message
    
    except Exception as e:
        logger.error(f"API 调用失败: {e}")
        logger.error(traceback.format_exc())
        return f"⚠️ 模型调用失败：{e}", None, None


def _build_messages(message, context=None, tool_history=None):
    """
    构建消息列表（支持工具调用历史累积）
    
    关键改动（2026-04-11）：
    - 累积所有工具调用历史，让模型能看到完整的调用链
    - 合并所有 system 消息为一条（MiniMax API 不接受多条 system 消息）
    """
    messages = []
    
    # 1. 框架构建的上下文
    if context:
        # 🔄 合并所有 system 消息为一条（MiniMax API 限制）
        system_contents = []
        other_messages = []
        
        for msg in context:
            if msg.get("role") == "system":
                system_contents.append(msg.get("content", ""))
            else:
                other_messages.append(msg)
        
        # 将所有 system 内容合并为一条，放在最前面
        if system_contents:
            merged_system = "\n\n".join(system_contents)
            messages.insert(0, {"role": "system", "content": merged_system})
            logger.info(f"📋 合并 system 消息：{len(system_contents)} 条 → 1 条")
        
        # 添加其他消息（非 system）
        messages.extend(other_messages)
        logger.info(f"📋 模型层接收上下文：{len(context)} 条（合并后 {len(messages)} 条）")
    
    # 2. 累积的工具调用历史（关键改动！）
    # ✅ 现在 tool_history 中应该包含完整的 response_message 对象
    if tool_history:
        messages.extend(tool_history)
        logger.info(f"🔧 工具调用历史：{len(tool_history)} 条")
    
    # 3. 当前用户消息
    if message:
        messages.append({"role": "user", "content": message})
    
    logger.info(f"📦 最终消息：{len(messages)} 条")
    return messages


def _format_tool_result(tool_result):
    if tool_result.get('success'):
        return f"成功: {str(tool_result.get('output', ''))[:500]}"
    return f"失败: {tool_result.get('error', '未知')}"

def call_minimax(message, context=None, tool_result=None, channel='webchat'):
    reply, _, _ = call_minimax_with_tools(message, context, tool_result, channel=channel)
    return reply

def format_tool_result(tool_result):
    return _format_tool_result(tool_result)