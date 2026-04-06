"""
归朴 WebChat 模型调用 - OpenAI SDK 版本（含 M2.7 兼容层）

参考：https://platform.minimaxi.com/docs/llms.txt
兼容 M2.7 的 XML Function Calling bug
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
    
    返回: (reply, tool_call_meta)
    """
    # 1. SDK 已解析的标准格式
    if message.tool_calls:
        tc = message.tool_calls[0]
        logger.info(f"标准 Function Calling: {tc.function.name}")
        return message.content or "", {
            'tool_id': tc.id,
            'tool_name': tc.function.name,
            'tool_args': json.loads(tc.function.arguments)
        }
    
    # 2. 解析 content 中的 XML 格式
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
            
            # 清理 content 中的 XML
            clean_content = re.sub(pattern, '', content).strip()
            
            logger.info(f"XML 解析: {tool_name}({params})")
            return clean_content, {
                'tool_id': f'xml_{tool_name}',
                'tool_name': tool_name,
                'tool_args': params
            }
    
    # 3. 普通回复
    return content, None


def call_minimax_with_tools(message, context=None, tool_result=None, tool_call=None, channel='webchat'):
    client = get_client()
    if not client:
        return "⚠️ 客户端未初始化", None, None
    
    messages = _build_messages(message, context, tool_result, tool_call)
    system_prompt = load_qi_system_prompt()
    
    if system_prompt:
        messages.insert(0, {"role": "system", "content": system_prompt})
    
    logger.info(f"调用模型，消息数: {len(messages)}")
    
    try:
        if tool_result is None:
            logger.info("第一次调用（带工具）")
            response = client.chat.completions.create(
                model='MiniMax-M2.7',
                messages=messages,
                tools=TOOLS_SCHEMA,
                tool_choice='auto',
                temperature=1.0,
                max_tokens=2048,
                extra_body={"reasoning_split": True}
            )
        else:
            logger.info("第二次调用（带工具结果）")
            response = client.chat.completions.create(
                model='MiniMax-M2.7',
                messages=messages,
                temperature=1.0,
                max_tokens=2048,
                extra_body={"reasoning_split": True}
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
        
        # 使用兼容层解析响应
        reply, tool_call_meta = parse_minimax_response(choice.message)
        
        # 检查思考内容
        if hasattr(choice.message, 'reasoning_details') and choice.message.reasoning_details:
            logger.info(f"思考内容: {str(choice.message.reasoning_details[0])[:100]}...")
        
        tool_result_meta = None
        if tool_result:
            tool_result_meta = {'success': tool_result.get('success', False)}
        
        logger.info(f"回复长度: {len(reply)}, 工具调用: {tool_call_meta}")
        return reply, tool_call_meta, tool_result_meta
    
    except Exception as e:
        logger.error(f"API 调用失败: {e}")
        logger.error(traceback.format_exc())
        return f"⚠️ 模型调用失败：{e}", None, None

def _build_messages(message, context=None, tool_result=None, tool_call=None):
    messages = []
    
    if context:
        for msg in context[-3:]:
            role = msg.get('role', 'user')
            content = msg.get('content', '')
            if role != 'system' and content:
                messages.append({"role": role, "content": content[:300]})
    
    if tool_result and tool_call:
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
        tool_content = _format_tool_result(tool_result)
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call['tool_id'],
            "content": tool_content
        })
    else:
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