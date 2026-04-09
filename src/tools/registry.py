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
        trust_threshold: 信任度门槛(1-10)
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
        trust_level: 当前信任度(1-10)
    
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
# 初始化保护标志
_initialized = False

def init_tools():
    """初始化工具注册表"""
    global _initialized
    if _initialized:
        return  # 避免重复初始化
    from tools.execute_code import execute_code
    from tools.read_file import read_file, list_directory
    from tools.write_file import write_file, create_backup
    from tools.web_search import web_search, search_news, search_code
    from tools.memory_tools import memory_search, memory_read
    from tools.message_tools import send_message
    from tools.session_tools import create_subagent
    from tools.multimodal import register_multimodal_tools
    
    # 注册代码执行工具
    register_tool(
        name='execute_code',
        func=execute_code,
        description='执行 Python 代码或 Shell 命令，返回输出结果。适用于计算、数据处理、算法测试、系统命令等场景。',
        requires_trust=False,
        trust_threshold=0
    )
    
    # 注册文件读取工具
    register_tool(
        name='read_file',
        func=read_file,
        description='读取文件内容。支持读取专属文件、memory 文件、共同记忆等。有安全白名单限制。',
        requires_trust=False,
        trust_threshold=0
    )
    
    # 注册文件写入工具
    register_tool(
        name='write_file',
        func=write_file,
        description='写入文件内容。支持覆盖、追加、插入三种模式。有安全白名单和黑名单限制。',
        requires_trust=True,
        trust_threshold=3  # 需要一定信任度
    )
    
    # 注册网页搜索工具
    register_tool(
        name='web_search',
        func=web_search,
        description='搜索网页信息。支持时间过滤、新闻搜索、代码搜索等。',
        requires_trust=False,
        trust_threshold=0
    )
    
    # 注册记忆工具
    register_tool(
        name='memory_search',
        func=memory_search,
        description='搜索归朴的记忆，包括谈心记录、里程碑、日常日志等',
        requires_trust=False,
        trust_threshold=0
    )
    
    register_tool(
        name='memory_read',
        func=memory_read,
        description='读取指定的记忆文件',
        requires_trust=False,
        trust_threshold=0
    )
    
    # 注册消息工具
    register_tool(
        name='send_message',
        func=send_message,
        description='向小云发送消息',
        requires_trust=False,
        trust_threshold=0
    )
    
    # 注册会话工具
    register_tool(
        name='create_subagent',
        func=create_subagent,
        description='创建子代理来处理专门任务',
        requires_trust=True,
        trust_threshold=5
    )
    
    register_multimodal_tools()
    logger.info(f"工具注册完成，共 {len(tools_registry)} 个工具")


def execute_tool(tool_call: Dict) -> Dict:
    """
    执行工具
    
    Args:
        tool_call: 工具调用元数据
            {
                "tool_name": "execute_code",
                "tool_args": {"code": "echo Hello"}
            }
    
    Returns:
        工具执行结果
    """
    tool_name = tool_call['tool_name']
    tool_args = tool_call['tool_args']
    
    tool = tools_registry.get(tool_name)
    if not tool:
        return {'success': False, 'error': f'工具不存在：{tool_name}'}
    
    try:
        result = tool['func'](**tool_args)
        return result
    except Exception as e:
        return {'success': False, 'error': str(e)}


# 自动初始化(带保护)
init_tools()