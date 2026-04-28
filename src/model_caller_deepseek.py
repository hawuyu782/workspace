"""
归朴 DeepSeek 模型调用 - 流式版本，支持思考模式 + 工具调用

参考：https://api-docs.deepseek.com/zh-cn/guides/thinking_mode
"""

import os
import json
import logging
import traceback
from typing import List, Dict, Optional, Tuple, Any, Generator, Callable

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logging.error("openai 未安装")

from src.config import SOUL_FILE, USER_FILE

logger = logging.getLogger(__name__)

# DeepSeek API 配置
DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY', 'DEEPSEEK_API_KEY_REMOVED')
DEEPSEEK_BASE_URL = 'https://api.deepseek.com'
DEEPSEEK_MODEL = 'deepseek-v4-pro'  # V4 专业版（思考模式）

class DeepSeekCaller:
    """DeepSeek 模型调用类（流式 + 思考模式 + 工具调用）"""
    
    def __init__(self):
        if not OPENAI_AVAILABLE:
            raise RuntimeError("openai SDK 未安装")
        
        self.api_key = DEEPSEEK_API_KEY
        self.base_url = DEEPSEEK_BASE_URL
        self.model = DEEPSEEK_MODEL
        
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )
        
        logger.info(f"✅ DeepSeek 流式调用器初始化成功")
        logger.info(f"   模型: {self.model}")
        logger.info(f"   模式: 思考模式 (reasoner)")
    
    def stream_call(self, messages: List[Dict], 
                   on_reasoning: Optional[Callable] = None,
                   on_content: Optional[Callable] = None,
                   on_tool_call: Optional[Callable] = None) -> Tuple[str, Optional[Dict]]:
        """
        流式调用 DeepSeek 模型（支持思考模式）
        
        Args:
            messages: 消息列表
            on_reasoning: 思维链回调 (reasoning_content -> None)
            on_content: 内容回调 (content_chunk -> None)
            on_tool_call: 工具调用回调 (tool_calls -> None)
        
        Returns:
            (完整回复, 元数据)
        """
        if not self.client:
            return "❌ DeepSeek 客户端未初始化", None
        
        full_reasoning = ""
        full_content = ""
        tool_calls_cache = []
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                stream=True,
                reasoning_effort="high",
                extra_body={"thinking": {"type": "enabled"}}
            )
            
            for chunk in response:
                delta = chunk.choices[0].delta
                
                # 处理思维链
                if hasattr(delta, 'reasoning_content') and delta.reasoning_content:
                    full_reasoning += delta.reasoning_content
                    if on_reasoning:
                        on_reasoning(delta.reasoning_content)
                
                # 处理内容
                if hasattr(delta, 'content') and delta.content:
                    full_content += delta.content
                    if on_content:
                        on_content(delta.content)
                
                # 处理工具调用
                if hasattr(delta, 'tool_calls') and delta.tool_calls:
                    for tc in delta.tool_calls:
                        tool_calls_cache.append(tc)
            
            # 所有 chunk 处理完毕
            if tool_calls_cache:
                if on_tool_call:
                    on_tool_call(tool_calls_cache)
                return full_content, {'reasoning_content': full_reasoning, 'tool_calls': tool_calls_cache}
            else:
                return full_content, {'reasoning_content': full_reasoning}
        
        except Exception as e:
            logger.error(f"[DeepSeek] 流式调用失败: {e}")
            return f"⚠️ DeepSeek 调用失败：{e}", None
    
    def call_with_tools_stream(self, messages: List[Dict], tools: List[Dict],
                               tool_map: Dict[str, callable],
                               on_reasoning: Optional[Callable] = None,
                               on_content: Optional[Callable] = None,
                               max_turns: int = 10) -> Tuple[str, Optional[Dict]]:
        """
        流式调用 + 工具调用（思考模式）
        
        在 Turn 内：需要回传 reasoning_content
        Turn 之间：需要清除 reasoning_content
        """
        if not self.client:
            return "❌ DeepSeek 客户端未初始化", None
        
        turn = 0
        while turn < max_turns:
            turn += 1
            logger.info(f"[DeepSeek] Turn {turn}: 流式调用...")
            
            full_reasoning = ""
            full_content = ""
            tool_calls_cache = []
            is_first_chunk = True
            
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    stream=True,
                reasoning_effort="high",
                extra_body={"thinking": {"type": "enabled"}}
                )
                
                for chunk in response:
                    delta = chunk.choices[0].delta
                    
                    # 思维链
                    if hasattr(delta, 'reasoning_content') and delta.reasoning_content:
                        full_reasoning += delta.reasoning_content
                        if on_reasoning:
                            on_reasoning(delta.reasoning_content)
                    
                    # 内容
                    if hasattr(delta, 'content') and delta.content:
                        full_content += delta.content
                        if on_content:
                            on_content(delta.content)
                    
                    # 工具调用
                    if hasattr(delta, 'tool_calls') and delta.tool_calls:
                        for tc in delta.tool_calls:
                            tool_calls_cache.append(tc)
                
                # Turn 结束，构建 assistant 消息
                assistant_msg = {
                    "role": "assistant",
                    "content": full_content,
                    "reasoning_content": full_reasoning,
                    "tool_calls": tool_calls_cache if tool_calls_cache else None
                }
                
                if tool_calls_cache:
                    # 有工具调用，需要处理
                    messages.append(assistant_msg)
                    logger.info(f"[DeepSeek] Turn {turn}: 执行 {len(tool_calls_cache)} 个工具")
                    
                    for tc in tool_calls_cache:
                        func_name = tc.function.name
                        func_args = json.loads(tc.function.arguments) if tc.function.arguments else {}
                        tool_call_id = tc.id
                        
                        if func_name in tool_map:
                            try:
                                if func_args:
                                    tool_result = tool_map[func_name](**func_args)
                                else:
                                    tool_result = tool_map[func_name]()
                            except Exception as e:
                                tool_result = f"工具错误: {e}"
                        else:
                            tool_result = f"未知工具: {func_name}"
                        
                        # 工具结果不需要 reasoning_content
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call_id,
                            "content": str(tool_result)
                        })
                    
                    # 继续下一轮
                    continue
                else:
                    # 无工具调用，返回结果
                    messages.append(assistant_msg)
                    return full_content, {'reasoning_content': full_reasoning, 'turns': turn}
            
            except Exception as e:
                logger.error(f"[DeepSeek] Turn {turn} 失败: {e}")
                return f"⚠️ DeepSeek 调用失败：{e}", None
        
        return f"⚠️ 超过最大轮数 ({max_turns})", None

# 全局实例
_deepseek_caller = None

def get_deepseek_caller() -> DeepSeekCaller:
    global _deepseek_caller
    if _deepseek_caller is None:
        _deepseek_caller = DeepSeekCaller()
    return _deepseek_caller

def call_deepseek_stream(messages: List[Dict],
                        on_reasoning: Optional[Callable] = None,
                        on_content: Optional[Callable] = None) -> Tuple[str, Optional[Dict]]:
    """流式调用 DeepSeek"""
    caller = get_deepseek_caller()
    return caller.stream_call(messages, on_reasoning, on_content)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    def print_reasoning(r):
        print(f"[思维链] {r}", end="", flush=True)
    
    def print_content(c):
        print(f"[回复] {c}", end="", flush=True)
    
    messages = [{"role": "user", "content": "9.11 和 9.8 哪个更大？"}]
    
    print("\n=== 流式测试 ===")
    reply, meta = call_deepseek_stream(messages, print_reasoning, print_content)
    print(f"\n\n✅ 完整回复: {reply[:100]}...")
    print(f"✅ 思维链: {meta.get('reasoning_content', '无')[:100] if meta else '无'}...")
