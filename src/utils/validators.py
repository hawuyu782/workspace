"""
归朴 - 输入验证模块

验证和清理用户输入，防止注入攻击
"""
import re
from typing import Optional


class InputValidator:
    """输入验证器"""
    
    # 最大输入长度
    MAX_INPUT_LENGTH = 10000
    
    # 危险模式（防止提示注入）
    DANGEROUS_PATTERNS = [
        r'(?i)(system|assistant|user)\s*:',  # 假装成系统/助手/用户
        r'<\|.*\|>',  # 特殊标记
        r'\{.*\}',  # JSON 注入
        r'(?i)ignore\s+previous',  # 忽略之前的指令
        r'(?i)you\s+are\s+now',  # 重新定义角色
    ]
    
    @classmethod
    def validate(cls, user_input: str) -> str:
        """
        验证和清理用户输入
        
        Args:
            user_input: 用户输入
            
        Returns:
            清理后的输入
            
        Raises:
            ValueError: 输入不合法
        """
        if not isinstance(user_input, str):
            raise ValueError("输入必须是字符串")
        
        # 空输入处理
        if not user_input or not user_input.strip():
            raise ValueError("输入不能为空")
        
        # 长度限制
        if len(user_input) > cls.MAX_INPUT_LENGTH:
            raise ValueError(f"输入过长（最大{cls.MAX_INPUT_LENGTH}字符）")
        
        # 检查危险模式
        for pattern in cls.DANGEROUS_PATTERNS:
            if re.search(pattern, user_input):
                logger.warning(f"⚠️ 检测到潜在的注入攻击：{pattern}")
                # 不直接拒绝，而是清理危险内容
                user_input = re.sub(pattern, '[FILTERED]', user_input)
        
        return user_input.strip()
    
    @classmethod
    def is_safe(cls, user_input: str) -> bool:
        """
        检查输入是否安全
        
        Args:
            user_input: 用户输入
            
        Returns:
            是否安全
        """
        try:
            cls.validate(user_input)
            return True
        except ValueError:
            return False


# 快捷函数
def validate_input(user_input: str) -> str:
    """验证用户输入（快捷函数）"""
    return InputValidator.validate(user_input)


def is_input_safe(user_input: str) -> bool:
    """检查输入是否安全（快捷函数）"""
    return InputValidator.is_safe(user_input)
