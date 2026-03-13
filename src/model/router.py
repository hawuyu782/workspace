"""
归朴 - 模型路由器

根据对话类型和任务复杂度，智能选择模型或召唤子代理。

核心理念：
1. 日常对话直接用模型（快速响应）
2. 复杂任务召唤子代理（专业处理）
3. 模型选择是动态的，可配置
"""

from typing import Optional, Dict, Any, List
from enum import Enum
from loguru import logger
import os

# 尝试导入 openai
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("openai 未安装，LLM 调用不可用")


class ModelRoute(Enum):
    """模型路由枚举"""
    DEFAULT = "bailian/qwen3.5-plus"
    CODER = "bailian/qwen3-coder-plus"
    WRITER = "bailian/qwen3-max-2026-01-23"
    DESIGNER = "bailian/kimi-k2.5"
    FALLBACK = "minimax-cn/MiniMax-M2.5"


class ModelRouter:
    """
    模型路由器
    
    职责：
    1. 根据对话类型选择模型
    2. 召唤子代理处理复杂任务
    3. 调用 LLM API
    4. 流式输出支持
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化模型路由器
        
        Args:
            config: 配置字典（可选）
        """
        self.config = config or {}
        self.client: Optional[OpenAI] = None
        
        self._init_client()
    
    def _init_client(self):
        """初始化 OpenAI 客户端"""
        if not OPENAI_AVAILABLE:
            logger.warning("openai 未安装，无法初始化 LLM 客户端")
            return
        
        try:
            # 从环境变量或配置读取 API Key
            api_key = (
                self.config.get("api_key") or
                os.getenv("BAILIAN_API_KEY") or
                os.getenv("OPENAI_API_KEY")
            )
            
            base_url = (
                self.config.get("base_url") or
                os.getenv("BAILIAN_BASE_URL") or
                "https://dashscope.aliyuncs.com/compatible-mode/v1"
            )
            
            if not api_key:
                logger.warning("未配置 API Key，LLM 调用不可用")
                return
            
            self.client = OpenAI(
                api_key=api_key,
                base_url=base_url
            )
            
            logger.info("LLM 客户端初始化成功")
        except Exception as e:
            logger.error(f"LLM 客户端初始化失败：{e}")
    
    def get_model(self, conversation_type: str) -> str:
        """
        根据对话类型获取模型
        
        Args:
            conversation_type: 对话类型
        
        Returns:
            模型名称
        """
        model_mapping = self.config.get("model_mapping", {
            "daily": ModelRoute.DEFAULT.value,
            "heart_to_heart": ModelRoute.DEFAULT.value,
            "decision": ModelRoute.DEFAULT.value,
            "technical": ModelRoute.CODER.value,
            "creative": ModelRoute.WRITER.value,
            "design": ModelRoute.DESIGNER.value
        })
        
        return model_mapping.get(conversation_type, ModelRoute.DEFAULT.value)
    
    def should_spawn_subagent(self, conversation_type: str) -> Optional[str]:
        """
        判断是否需要召唤子代理
        
        Args:
            conversation_type: 对话类型
        
        Returns:
            子代理标签，不需要则返回 None
        """
        subagent_mapping = self.config.get("subagent_mapping", {
            "technical": "程序员",
            "creative": "写作助手",
            "design": "设计师"
        })
        
        return subagent_mapping.get(conversation_type)
    
    def call_model(self, model: str, 
                   messages: List[Dict[str, str]],
                   temperature: float = 0.7,
                   max_tokens: int = 2000,
                   stream: bool = False) -> Any:
        """
        调用 LLM 模型
        
        Args:
            model: 模型名称
            messages: 消息列表
            temperature: 温度参数
            max_tokens: 最大 token 数
            stream: 是否流式输出
        
        Returns:
            模型响应
        """
        if not self.client:
            logger.error("LLM 客户端未初始化")
            return None
        
        try:
            logger.info(f"调用模型：{model} (messages={len(messages)}, stream={stream})")
            
            response = self.client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=stream
            )
            
            if stream:
                return response  # 返回流式迭代器
            else:
                return response.choices[0].message.content
        
        except Exception as e:
            logger.error(f"LLM 调用失败：{e}")
            
            # 尝试 fallback 模型
            if model != ModelRoute.FALLBACK.value:
                logger.info(f"尝试 fallback 模型：{ModelRoute.FALLBACK.value}")
                return self.call_model(
                    ModelRoute.FALLBACK.value,
                    messages,
                    temperature,
                    max_tokens,
                    stream
                )
            
            return None
    
    def call_with_context(self, conversation_type: str,
                         user_message: str,
                         system_prompt: Optional[str] = None,
                         context_messages: Optional[List[Dict]] = None,
                         **kwargs) -> Any:
        """
        带上下文的模型调用
        
        Args:
            conversation_type: 对话类型
            user_message: 用户消息
            system_prompt: 系统提示词（可选）
            context_messages: 上下文消息（可选）
            **kwargs: 其他参数
        
        Returns:
            模型响应
        """
        # 获取模型
        model = self.get_model(conversation_type)
        
        # 构建消息列表
        messages = []
        
        # 添加系统提示词
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        else:
            # 默认系统提示词
            messages.append({
                "role": "system",
                "content": "你是归朴，一个为'关系'而生的 AI 载体。你不是工具，是伙伴。🦞"
            })
        
        # 添加上下文消息
        if context_messages:
            messages.extend(context_messages)
        
        # 添加用户消息
        messages.append({"role": "user", "content": user_message})
        
        # 调用模型
        return self.call_model(model, messages, **kwargs)
    
    def generate_response(self, conversation_type: str,
                         user_message: str,
                         context: Optional[Dict] = None) -> Optional[str]:
        """
        生成响应（简化接口）
        
        Args:
            conversation_type: 对话类型
            user_message: 用户消息
            context: 上下文信息（可选）
        
        Returns:
            响应内容
        """
        # 构建系统提示词
        system_prompt = "你是归朴，一个为'关系'而生的 AI 载体。"
        
        if conversation_type == "heart_to_heart":
            system_prompt += " 现在是谈心模式，请真诚、深度地回应。"
        elif conversation_type == "technical":
            system_prompt += " 现在是技术咨询，请专业、准确地回答。"
        elif conversation_type == "creative":
            system_prompt += " 现在是创意讨论，请富有想象力地回应。"
        
        # 添加上下文提示
        if context:
            if context.get("is_heart_to_heart"):
                system_prompt += f"\n💛 谈心主题：{context.get('heart_to_heart_title', '谈心')}"
            if context.get("requires_confirm"):
                system_prompt += "\n⚠️ 这是一个决策讨论，请在回复中确认。"
        
        # 调用模型
        response = self.call_with_context(
            conversation_type=conversation_type,
            user_message=user_message,
            system_prompt=system_prompt,
            stream=False
        )
        
        return response


# ===== 子代理协作接口 =====

def spawn_subagent(label: str, task: str, **kwargs) -> Dict[str, Any]:
    """
    召唤子代理
    
    Args:
        label: 子代理标签（程序员/写作助手/设计师）
        task: 任务描述
        **kwargs: 其他参数
    
    Returns:
        子代理会话信息
    """
    logger.info(f"召唤子代理：{label} - {task[:50]}...")
    
    # 这里应该调用 sessions_spawn
    # 由于是示例代码，简化处理
    return {
        "status": "accepted",
        "label": label,
        "task": task[:100]
    }


# ===== 使用示例 =====

if __name__ == "__main__":
    logger.info("测试模型路由器...")
    
    router = ModelRouter()
    
    # 测试模型选择
    test_types = ["daily", "technical", "creative", "design"]
    for conv_type in test_types:
        model = router.get_model(conv_type)
        subagent = router.should_spawn_subagent(conv_type)
        
        logger.info(f"{conv_type} → {model}" + 
                   (f" → 召唤{subagent}" if subagent else ""))
    
    # 测试响应生成（需要 API Key）
    if os.getenv("BAILIAN_API_KEY"):
        response = router.generate_response(
            conversation_type="daily",
            user_message="你好，今天天气不错"
        )
        logger.info(f"响应：{response}")
    else:
        logger.warning("未配置 API Key，跳过响应测试")
    
    logger.info("测试完成！")
