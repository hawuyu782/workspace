"""
归朴 DeepSeek 模型调用 - 支持 deepseek-reasoner 思考模式

基于 OpenAI SDK，兼容 DeepSeek API
"""

import os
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

# DeepSeek API 配置
DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY', 'DEEPSEEK_API_KEY_REMOVED')
DEEPSEEK_BASE_URL = 'https://api.deepseek.com'
DEEPSEEK_MODEL = 'deepseek-reasoner'  # 思考模式

class DeepSeekCaller:
    """DeepSeek 模型调用类"""
    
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
    
    def call(self, messages: List[Dict], stream: bool = False) -> Tuple[str, Optional[Dict], Optional[object]]:
        """
        调用 DeepSeek 模型
        
        Args:
            messages: 消息列表
            stream: 是否使用流式输出
        
        Returns:
            reply: 模型回复
            tool_call_meta: 工具调用信息
            raw_response: 原始响应
        """
        if not self.client:
            return "❌ DeepSeek 客户端未初始化", None, None
        
        try:
            logger.info(f"[DeepSeek] 开始调用模型: {self.model}")
            logger.info(f"[DeepSeek] 消息数量: {len(messages)}")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                stream=stream
            )
            
            if stream:
                # 流式输出处理
                full_content = ""
                for chunk in response:
                    if chunk.choices and chunk.choices[0].delta.content:
                        full_content += chunk.choices[0].delta.content
                return full_content, None, response
            else:
                # 非流式输出
                message = response.choices[0].message
                content = message.content or ""
                
                logger.info(f"[DeepSeek] 原始回复: {content[:200]}...")
                
                return content, None, response
        
        except Exception as e:
            error_info = str(e)
            if hasattr(e, 'body') and e.body:
                error_info += f", body: {e.body}"
            if hasattr(e, 'request') and e.request:
                error_info += f", request: {e.request}"
            logger.error(f"[DeepSeek] API 调用失败: {error_info}")
            logger.error(traceback.format_exc())
            return f"⚠️ DeepSeek 模型调用失败：{e}", None, None

# 全局实例
_deepseek_caller = None

def get_deepseek_caller() -> DeepSeekCaller:
    """获取 DeepSeek 调用器实例（单例）"""
    global _deepseek_caller
    if _deepseek_caller is None:
        _deepseek_caller = DeepSeekCaller()
    return _deepseek_caller

def call_deepseek(messages: List[Dict], stream: bool = False) -> Tuple[str, Optional[Dict], Optional[object]]:
    """便捷函数：调用 DeepSeek 模型"""
    caller = get_deepseek_caller()
    return caller.call(messages, stream)

if __name__ == "__main__":
    # 测试
    logging.basicConfig(level=logging.INFO)
    
    messages = [
        {"role": "system", "content": "你是一个有帮助的AI助手"},
        {"role": "user", "content": "你好，请介绍一下你自己"}
    ]
    
    reply, tool_meta, raw = call_deepseek(messages)
    print(f"回复: {reply[:300]}")
