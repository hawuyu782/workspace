"""
归朴 WebChat 模型调用 - OpenAI SDK 版本（严格按官方指南实现）

参考：https://platform.minimaxi.com/docs/llms.txt
官方要求：始终传 tools，完整保留 response_message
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
    api_key = os.getenv('DEEPSEEK_API_KEY', '')
    if not api_key:
        return None
    _client = OpenAI(
        api_key=api_key,
        base_url='https://api.deepseek.com'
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
    解析 MiniMax 响应
    
    返回: (reply, tool_call_meta)
    - reply: 展示给用户的文本
    - tool_call_meta: 工具调用信息（如果有）
    """
    # 1. SDK 已解析的标准格式（tool_calls）
    # 调试日志：无论是否为空都记录 tool_calls 内容
    logger.info(f"[DEBUG] message.tool_calls: {message.tool_calls}")
    if message.tool_calls:
        tc = message.tool_calls[0]
        logger.info(f"标准 Function Calling: {tc.function.name}")
        return message.content or "", {
            'tool_id': tc.id,
            'tool_name': tc.function.name,
            'tool_args': json.loads(tc.function.arguments)
        }
    
    # 2. 解析 XML 格式（兼容 M2.7 XML bug）
    content = message.content or ""
    
    # 匹配 <minimax:tool_call> XML 格式
    pattern = r'<minimax:tool_call>\s*<invoke name="(\w+)">\s*(<parameter[^>]*>[\s\S]*?</parameter>\s*)+</invoke>\s*</minimax:tool_call>'
    
    if re.search(pattern, content):
        logger.info("检测到 XML 格式的 Function Calling")
        
        name_match = re.search(r'<invoke name="(\w+)">', content)
        if name_match:
            tool_name = name_match.group(1)
            
            params = {}
            param_pattern = r'<parameter name="(\w+)">([\s\S]*?)</parameter>'
            for match in re.finditer(param_pattern, content):
                param_name = match.group(1)
                param_value = match.group(2).strip()
                params[param_name] = param_value
            
            # 清理 XML
            clean_content = re.sub(pattern, '', content).strip()
            
            logger.info(f"XML 解析: {tool_name}({params})")
            return clean_content, {
                'tool_id': f'xml_{tool_name}',
                'tool_name': tool_name,
                'tool_args': params
            }
    
    # 3. 普通回复
    return content, None


def call_minimax_with_tools(message, context=None, tool_history=None, channel='webchat'):
    """
    调用 MiniMax M2.7 模型（严格按官方指南实现）
    
    官方指南核心：
    1. 始终传 tools=TOOLS_SCHEMA（让模型自己判断）
    2. 完整保留 response_message 到消息历史
    3. 启用 reasoning_split=True
    """
    client = get_client()
    if not client:
        return "⚠️ 客户端未初始化", None, None
    
    messages = _build_messages(message, context, tool_history)
    
    logger.info(f"调用模型，消息数: {len(messages)}")
    
    # ---- 悬挂 tool_call 检测 ----
    def _fix_dangling_tool_calls(msgs):
        """检测并修复所有悬挂的 tool_call：遍历全部 assistant 消息，自动补兜底"""
        fixed = list(msgs)
        for i in range(len(fixed) - 1, -1, -1):
            msg = fixed[i]
            if msg.get("role") != "assistant" or "tool_calls" not in msg or not msg["tool_calls"]:
                continue
            responded = set()
            for j in range(i + 1, len(fixed)):
                if fixed[j].get("role") == "tool" and "tool_call_id" in fixed[j]:
                    responded.add(fixed[j]["tool_call_id"])
            missing = [tc for tc in msg["tool_calls"]
                       if (tc.get("id") or tc.get("tool_call_id") or "unknown") not in responded]
            if missing:
                logger.warning(f"检测到 {len(missing)} 个悬挂 tool_call（位置 {i}），自动补兜底")
                for tc in missing:
                    tc_id = tc.get("id") or tc.get("tool_call_id") or "unknown"
                    fixed.insert(i + 1, {
                        "role": "tool",
                        "tool_call_id": tc_id,
                        "content": json.dumps({"error": "tool_call_dangling", "message": "工具调用结果丢失，自动跳过"})
                    })
        return fixed
    
    messages = _fix_dangling_tool_calls(messages)
    
    try:
        # ✅ 关键：始终传 tools=TOOLS_SCHEMA（官方要求）
        response = client.chat.completions.create(
            model='deepseek-v4-flash',
            messages=messages,
            tools=TOOLS_SCHEMA,
            tool_choice='auto',
            temperature=1.0,
            max_tokens=8192,
            reasoning_effort="high",
            extra_body={"thinking": {"type": "enabled"}}
        )
        
        if isinstance(response, str):
            logger.error(f"API 返回字符串: {response[:200]}")
            return f"⚠️ API 返回异常: {response[:100]}", None
        
        if not hasattr(response, 'choices'):
            logger.error(f"响应没有 choices 属性: {response}")
            return "⚠️ API 响应格式异常", None
        
        choice = response.choices[0]
        reply, tool_call_meta = parse_minimax_response(choice.message)
        
        # 记录 reasoning_details
        if hasattr(choice.message, 'reasoning_details') and choice.message.reasoning_details:
            logger.info(f"思考内容长度: {len(str(choice.message.reasoning_details))}")
        
        logger.info(f"回复长度: {len(reply)}, 工具调用: {tool_call_meta}")
        
        # ✅ 返回完整 response_message，让调用方完整保留
        return reply, tool_call_meta, choice.message
    
    except Exception as e:
        error_info = str(e)
        if hasattr(e, 'body') and e.body:
            error_info += f", body: {e.body}"
        if hasattr(e, 'request') and e.request:
            error_info += f", request: {e.request}"
        
        # 检查是否需要重试（429 rate limit, 500/503 server error）
        should_retry = False
        error_code = None
        
        if hasattr(e, 'body') and e.body:
            error_body = e.body
            if isinstance(error_body, dict):
                error_code = error_body.get('error', {}).get('code') or error_body.get('error', {}).get('type')
        
        if error_code in ['rate_limit_error', 'internal_error', 'server_error'] or '429' in error_info or '500' in error_info or '503' in error_info:
            should_retry = True
        
        if should_retry:
            for retry_count in range(1, 4):
                wait_time = 2 ** retry_count  # 指数退避: 2s, 4s, 8s
                logger.warning(f"API 错误 (尝试 {retry_count}/3): {error_info[:100]}, {wait_time}s 后重试...")
                import time
                time.sleep(wait_time)
                try:
                    response = client.chat.completions.create(
                        model='deepseek-v4-flash',
                        messages=messages,
                        tools=TOOLS_SCHEMA,
                        tool_choice='auto',
                        temperature=1.0,
                        max_tokens=8192,
                        reasoning_effort="high",
                        extra_body={"thinking": {"type": "enabled"}}
                    )
                    if hasattr(response, 'choices'):
                        choice = response.choices[0]
                        reply, tool_call_meta = parse_minimax_response(choice.message)
                        logger.info(f"重试成功（第 {retry_count} 次）")
                        return reply, tool_call_meta, choice.message
                except Exception as retry_e:
                    error_info = str(retry_e)
                    logger.error(f"重试失败: {error_info[:100]}")
                    continue
        
        logger.error(f"API 调用失败: {error_info}")
        logger.error(traceback.format_exc())
        return f"⚠️ 模型调用失败：{e}", None, None

def _build_messages(message, context=None, tool_history=None):
    """构建消息列表"""
    messages = []
    
    # 1. 框架构建的上下文
    if context:
        system_contents = []
        other_messages = []
        
        for msg in context:
            if msg.get("role") == "system":
                system_contents.append(msg.get("content", ""))
            else:
                other_messages.append(msg)
        
        if system_contents:
            merged_system = "\n\n".join(system_contents)
            messages.insert(0, {"role": "system", "content": merged_system})
        
        messages.extend(other_messages)
    
    # 2. 累积的工具调用历史
    if tool_history:
        messages.extend(tool_history)
        logger.info(f"🔧 工具调用历史：{len(tool_history)} 条")
    
    # 3. 当前用户消息
    if message:
        messages.append({"role": "user", "content": message})
    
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