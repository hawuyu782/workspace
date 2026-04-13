"""
归朴 DeepSeek 模型调用 - 支持 deepseek-reasoner 思考模式 + 工具调用

参考：https://api-docs.deepseek.com/zh-cn/guides/thinking_mode
关键特性：
- reasoning_content 思维链（需要回传，但不能跨 Turn 保留）
- tool_calls 工具调用（支持多轮思考+调用）
"""

import os
import json
import logging
import traceback
from typing import List, Dict, Optional, Tuple, Any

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
DEEPSEEK_MODEL = 'deepseek-reasoner'  # 思考模式

class DeepSeekCaller:
    """DeepSeek 模型调用类（支持思考模式 + 工具调用）"""
    
    def __init__(self):
        if not OPENAI_AVAILABLE:
            raise RuntimeError("openai SDK 未安装")
        
        self.api_key = DEEPSEEK_API_KEY
        self.base_url = DEEPSEEK_BASE_URL
        self.model = DEEPSEEK_MODEL
        
        # 创建客户端
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )
        
        logger.info(f"✅ DeepSeek 模型调用器初始化成功")
        logger.info(f"   模型: {self.model}")
        logger.info(f"   模式: 思考模式 (reasoner)")
    
    def clear_reasoning_content(self, messages: List[Dict]) -> None:
        """清除消息中的 reasoning_content（在新 Turn 开始时调用）"""
        for msg in messages:
            if 'reasoning_content' in msg:
                msg['reasoning_content'] = None
    
    def call_with_tools(self, messages: List[Dict], tools: List[Dict], 
                       tool_map: Dict[str, callable], max_turns: int = 10) -> Tuple[str, Optional[Dict]]:
        """
        调用 DeepSeek 模型，支持工具调用（思考模式）
        
        Args:
            messages: 消息列表（注意：会直接修改）
            tools: 工具定义列表
            tool_map: 工具名 -> 函数映射
            max_turns: 最大调用轮数
        
        Returns:
            (最终回复, 工具调用元数据)
        """
        if not self.client:
            return "❌ DeepSeek 客户端未初始化", None
        
        turn = 0
        while turn < max_turns:
            turn += 1
            logger.info(f"[DeepSeek] Turn {turn}: 调用模型...")
            
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    tools=tools,
                    # DeepSeek 思考模式通过 model 参数启用
                )
                
                assistant_msg = response.choices[0].message
                reasoning_content = assistant_msg.reasoning_content
                content = assistant_msg.content
                tool_calls = assistant_msg.tool_calls
                
                logger.info(f"[DeepSeek] Turn {turn} reasoning: {str(reasoning_content)[:100]}...")
                logger.info(f"[DeepSeek] Turn {turn} content: {str(content)[:100]}...")
                logger.info(f"[DeepSeek] Turn {turn} tool_calls: {tool_calls}")
                
                # 方式1：直接 append 整个消息对象（保留 reasoning_content）
                messages.append(assistant_msg)
                
                # 如果没有工具调用，返回最终结果
                if tool_calls is None:
                    logger.info(f"[DeepSeek] Turn {turn}: 无工具调用，返回最终结果")
                    return content or "", {'reasoning_content': reasoning_content, 'turns': turn}
                
                # 处理工具调用
                logger.info(f"[DeepSeek] Turn {turn}: 处理 {len(tool_calls)} 个工具调用")
                for tool_call in tool_calls:
                    func_name = tool_call.function.name
                    func_args = json.loads(tool_call.function.arguments)
                    tool_call_id = tool_call.id
                    
                    logger.info(f"[DeepSeek] 执行工具: {func_name}({func_args})")
                    
                    # 获取工具函数
                    if func_name not in tool_map:
                        tool_result = f"错误：未知工具 {func_name}"
                    else:
                        try:
                            tool_func = tool_map[func_name]
                            if func_args:
                                tool_result = tool_func(**func_args)
                            else:
                                tool_result = tool_func()
                        except Exception as e:
                            tool_result = f"工具执行错误: {e}"
                    
                    logger.info(f"[DeepSeek] 工具结果: {str(tool_result)[:100]}...")
                    
                    # 添加工具结果到消息（注意：不需要传 reasoning_content）
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call_id,
                        "content": str(tool_result)
                    })
                
                # 继续下一轮...
                
            except Exception as e:
                error_info = str(e)
                if hasattr(e, 'body') and e.body:
                    error_info += f", body: {e.body}"
                logger.error(f"[DeepSeek] API 调用失败: {error_info}")
                logger.error(traceback.format_exc())
                return f"⚠️ DeepSeek 模型调用失败：{e}", None
        
        return f"⚠️ 工具调用超过最大轮数 ({max_turns})", None
    
    def call_simple(self, messages: List[Dict], stream: bool = False) -> Tuple[str, Optional[Dict], Optional[Any]]:
        """
        简单调用（无工具调用）
        """
        if not self.client:
            return "❌ DeepSeek 客户端未初始化", None, None
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                stream=stream
            )
            
            if stream:
                full_content = ""
                for chunk in response:
                    if chunk.choices and chunk.choices[0].delta.content:
                        full_content += chunk.choices[0].delta.content
                return full_content, None, response
            else:
                message = response.choices[0].message
                return message.content or "", {'reasoning_content': message.reasoning_content}, response
        
        except Exception as e:
            logger.error(f"[DeepSeek] API 调用失败: {e}")
            return f"⚠️ DeepSeek 模型调用失败：{e}", None, None

# 全局实例
_deepseek_caller = None

def get_deepseek_caller() -> DeepSeekCaller:
    """获取 DeepSeek 调用器实例（单例）"""
    global _deepseek_caller
    if _deepseek_caller is None:
        _deepseek_caller = DeepSeekCaller()
    return _deepseek_caller

def call_deepseek(messages: List[Dict], stream: bool = False) -> Tuple[str, Optional[Dict], Optional[Any]]:
    """便捷函数：简单调用 DeepSeek 模型"""
    caller = get_deepseek_caller()
    return caller.call_simple(messages, stream)

def call_deepseek_with_tools(messages: List[Dict], tools: List[Dict], 
                              tool_map: Dict[str, callable], max_turns: int = 10) -> Tuple[str, Optional[Dict]]:
    """便捷函数：带工具调用"""
    caller = get_deepseek_caller()
    return caller.call_with_tools(messages, tools, tool_map, max_turns)

if __name__ == "__main__":
    # 测试
    logging.basicConfig(level=logging.INFO)
    
    # 简单测试
    messages = [
        {"role": "system", "content": "你是一个有帮助的AI助手"},
        {"role": "user", "content": "你好，请介绍一下你自己"}
    ]
    
    reply, meta, raw = call_deepseek(messages)
    print(f"✅ 简单调用成功！")
    print(f"回复: {reply[:200]}")
    print(f"思维链: {meta.get('reasoning_content', '无')[:100] if meta else '无'}...")
