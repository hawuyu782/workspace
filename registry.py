"""
归朴 - 工具注册中心

注册和管理所有可用工具
"""

from typing import Dict, Any, Callable, List, Optional
from loguru import logger


# 工具注册表
tools_registry: Dict[str, Dict[str, Any]] = {}


def register_tool(name: str, func: Callable, description: str, 
                  requires_trust: bool = False, trust_threshold: int = 0):
    """
    注册工具
    
    Args:
        name: 工具名称
        func: 工具函数
        description: 工具描述
        requires_trust: 是否需要信任度门槛
        trust_threshold: 信任度门槛（1-10）
    """
    tools_registry[name] = {
        'func': func,
        'description': description,
        'requires_trust': requires_trust,
        'trust_threshold': trust_threshold
    }
    logger.info(f"工具已注册：{name}")


def get_tool(name: str) -> Optional[Callable]:
    """获取工具函数"""
    tool = tools_registry.get(name)
    return tool['func'] if tool else None


def get_tool_description(name: str) -> str:
    """获取工具描述"""
    tool = tools_registry.get(name)
    return tool['description'] if tool else ''


def list_tools() -> List[Dict[str, Any]]:
    """列出所有可用工具"""
    return [
        {
            'name': name,
            'description': info['description'],
            'requires_trust': info['requires_trust'],
            'trust_threshold': info['trust_threshold']
        }
        for name, info in tools_registry.items()
    ]


def check_tool_access(name: str, trust_level: int) -> bool:
    """
    检查是否有权限使用工具
    
    Args:
        name: 工具名称
        trust_level: 当前信任度（1-10）
    
    Returns:
        是否有权限
    """
    tool = tools_registry.get(name)
    if not tool:
        return False
    
    if not tool['requires_trust']:
        return True
    
    return trust_level >= tool['trust_threshold']


# 初始化时注册所有工具
def init_tools():
    """初始化工具注册表"""
    from tools.execute_code import execute_code, execute_code_with_tools
    
    # 注册代码执行工具
    register_tool(
        name='execute_code',
        func=execute_code,
        description='执行 Python 代码，返回输出结果。适用于计算、数据处理、算法测试等场景。',
        requires_trust=False,  # 初期不设门槛
        trust_threshold=0
    )
    
    register_tool(
        name='execute_code_with_context',
        func=execute_code_with_tools,
        description='执行带上下文的 Python 代码，可以访问用户信息、信任度等归朴核心数据。',
        requires_trust=False,
        trust_threshold=0
    )
    
    logger.info(f"工具注册完成，共 {len(tools_registry)} 个工具")


# 自动初始化
init_tools()
