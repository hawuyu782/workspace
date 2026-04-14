"""
MCP 客户端封装

负责：
- MCP 服务连接管理
- 工具调用封装
- 错误处理
"""

import subprocess
import json
import os
import logging
from typing import Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class MCPToolError(Exception):
    """MCP 工具调用错误"""
    pass


def get_env():
    """获取环境变量"""
    env_path = Path(__file__).parent.parent / '.env'
    env_vars = {}
    
    if env_path.exists():
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and '=' in line and not line.startswith('#'):
                    key, value = line.split('=', 1)
                    env_vars[key] = value.strip()
    
    # 从环境变量或 .env 文件获取
    return {
        'MINIMAX_API_KEY': os.environ.get('MINIMAX_API_KEY', env_vars.get('MINIMAX_API_KEY', '')),
        'MINIMAX_API_HOST': os.environ.get('MINIMAX_API_HOST', 'https://api.minimaxi.com'),
    }


def call_mcp_tool(tool_name: str, args: Dict[str, Any], timeout: int = 30) -> Dict[str, Any]:
    """
    调用 MCP 工具（通过 uvx 执行）
    
    Args:
        tool_name: 工具名（如 web_search, understand_image）
        args: 工具参数
        timeout: 超时时间（秒）
    
    Returns:
        工具返回结果
    """
    env = get_env()
    
    if not env['MINIMAX_API_KEY']:
        return {'success': False, 'error': 'MINIMAX_API_KEY 未配置'}
    
    # 构建命令
    cmd = [
        'uvx',
        'minimax-coding-plan-mcp',
        '--tool', tool_name
    ]
    
    # 添加参数
    for key, value in args.items():
        cmd.extend([f'--{key}', str(value)])
    
    logger.info(f"执行 MCP 命令: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            env={**os.environ, **env}
        )
        
        if result.returncode != 0:
            logger.error(f"MCP 工具执行失败: {result.stderr}")
            return {'success': False, 'error': result.stderr}
        
        # 尝试解析 JSON 返回
        try:
            return {'success': True, 'result': json.loads(result.stdout)}
        except json.JSONDecodeError:
            # 如果不是 JSON，直接返回文本
            return {'success': True, 'result': result.stdout}
            
    except subprocess.TimeoutExpired:
        logger.error(f"MCP 工具执行超时: {tool_name}")
        return {'success': False, 'error': f'执行超时（{timeout}秒）'}
    except Exception as e:
        logger.error(f"MCP 工具执行异常: {e}")
        return {'success': False, 'error': str(e)}


def web_search(query: str, timeout: int = 30) -> Dict[str, Any]:
    """
    网络搜索工具
    
    Args:
        query: 搜索查询词
        timeout: 超时时间
    
    Returns:
        搜索结果
    """
    return call_mcp_tool('web_search', {'query': query}, timeout)


def understand_image(prompt: str, image_url: str, timeout: int = 60) -> Dict[str, Any]:
    """
    图片理解工具
    
    Args:
        prompt: 对图片的提问或分析要求
        image_url: 图片 URL 或本地路径
        timeout: 超时时间
    
    Returns:
        图片理解结果
    """
    return call_mcp_tool('understand_image', {
        'prompt': prompt,
        'image_url': image_url
    }, timeout)


# 导出所有工具
MCP_TOOLS = {
    'mcp_web_search': {
        'name': 'mcp_web_search',
        'description': '使用 MiniMax MCP 进行网络搜索',
        'parameters': {
            'type': 'object',
            'properties': {
                'query': {
                    'type': 'string',
                    'description': '搜索查询词'
                }
            },
            'required': ['query']
        },
        'executor': web_search
    },
    'mcp_understand_image': {
        'name': 'mcp_understand_image',
        'description': '使用 MiniMax MCP 理解图片内容',
        'parameters': {
            'type': 'object',
            'properties': {
                'prompt': {
                    'type': 'string',
                    'description': '对图片的提问或分析要求'
                },
                'image_url': {
                    'type': 'string',
                    'description': '图片 URL 或本地文件路径'
                }
            },
            'required': ['prompt', 'image_url']
        },
        'executor': understand_image
    }
}


if __name__ == '__main__':
    # 测试代码
    print("MCP 工具模块已加载")
    print(f"可用工具: {list(MCP_TOOLS.keys())}")
