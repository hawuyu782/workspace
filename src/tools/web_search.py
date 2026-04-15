"""
归朴 - 网页搜索工具（MCP版本）

使用MCP服务进行网页搜索
"""

from typing import Dict, Any, List
from datetime import datetime
from loguru import logger
import subprocess
import json
import os
import time


def _load_env_config():
    """从.env文件加载配置"""
    env_path = '/归朴/return/.env'
    config = {}
    
    if os.path.exists(env_path):
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    if '=' in line:
                        key, value = line.split('=', 1)
                        config[key.strip()] = value.strip()
    
    return config


def _call_mcp_search(query: str) -> Dict[str, Any]:
    """
    调用MCP服务进行搜索
    
    Args:
        query: 搜索关键词
        
    Returns:
        MCP返回的搜索结果
    """
    # 从环境变量或.env文件获取配置
    api_key = os.environ.get('MINIMAX_API_KEY')
    api_host = os.environ.get('MINIMAX_API_HOST')
    
    if not api_key or not api_host:
        # 从.env文件读取
        config = _load_env_config()
        api_key = api_key or config.get('MINIMAX_API_KEY')
        api_host = api_host or config.get('MINIMAX_API_HOST', 'https://api.minimaxi.com')
    
    if not api_key:
        return {
            'success': False,
            'error': 'MINIMAX_API_KEY未设置（环境变量或.env文件）',
            'results': []
        }
    
    uvx_path = '/home/shangguanyun1/.local/bin/uvx'
    
    env = os.environ.copy()
    env['MINIMAX_API_KEY'] = api_key
    env['MINIMAX_API_HOST'] = api_host
    
    try:
        proc = subprocess.Popen(
            [uvx_path, 'minimax-coding-plan-mcp'],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
            bufsize=1
        )
        
        time.sleep(0.5)
        
        # 初始化
        init_request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {
                    "name": "炁-MCP搜索",
                    "version": "1.0"
                }
            }
        }
        
        proc.stdin.write(json.dumps(init_request) + '\n')
        proc.stdin.flush()
        proc.stdout.readline()  # 读取初始化响应
        
        # 搜索请求
        search_request = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "web_search",
                "arguments": {
                    "query": query
                }
            }
        }
        
        proc.stdin.write(json.dumps(search_request) + '\n')
        proc.stdin.flush()
        
        response = proc.stdout.readline()
        proc.terminate()
        
        # 解析响应
        response_data = json.loads(response)
        
        if 'result' in response_data and 'content' in response_data['result']:
            content = response_data['result']['content'][0]['text']
            search_results = json.loads(content)
            
            # 转换格式
            results = []
            if 'organic' in search_results:
                for item in search_results['organic']:
                    results.append({
                        'title': item.get('title', ''),
                        'url': item.get('link', ''),
                        'snippet': item.get('snippet', ''),
                        'date': item.get('date', '')
                    })
            
            return {
                'success': True,
                'results': results,
                'error': ''
            }
        else:
            return {
                'success': False,
                'error': f"MCP搜索失败: {response_data.get('error', '未知错误')}",
                'results': []
            }
            
    except Exception as e:
        logger.error(f"MCP搜索异常: {e}")
        return {
            'success': False,
            'error': f"MCP搜索异常: {str(e)}",
            'results': []
        }


def web_search(query: str, count: int = 5, freshness: str = None) -> Dict[str, Any]:
    """
    搜索网页信息（使用MCP服务）
    
    Args:
        query: 搜索关键词
        count: 返回结果数量（1-10）
        freshness: 时间过滤（MCP服务不支持此参数，保留接口兼容性）
            - None: 不过滤
            - 'pd': 过去 24 小时
            - 'pw': 过去 7 天
            - 'pm': 过去 1 个月
            - 'py': 过去 1 年
    
    Returns:
        {
            'success': bool,
            'results': List[Dict],
            'error': str,
            'query': str,
            'count': int,
            'timestamp': str
        }
    """
    logger.info(f"网页搜索（MCP）：{query} (count={count}, freshness={freshness})")
    
    result = {
        'success': False,
        'results': [],
        'error': '',
        'query': query,
        'count': count,
        'timestamp': datetime.now().isoformat()
    }
    
    try:
        # 调用MCP搜索
        mcp_result = _call_mcp_search(query)
        
        if mcp_result['success']:
            # 限制返回数量
            results = mcp_result['results'][:count]
            
            result['success'] = True
            result['results'] = results
            result['count'] = len(results)
            
            logger.info(f"搜索成功，找到 {len(results)} 个结果")
        else:
            result['error'] = mcp_result['error']
            logger.error(f"搜索失败：{mcp_result['error']}")
            
    except Exception as e:
        result['error'] = f"搜索异常：{str(e)}"
        logger.error(f"搜索异常：{e}")
    
    return result


def search_news(query: str, count: int = 5) -> Dict[str, Any]:
    """
    搜索新闻信息
    
    Args:
        query: 搜索关键词
        count: 返回结果数量
    
    Returns:
        搜索结果
    """
    logger.info(f"搜索新闻：{query}")
    
    # MCP服务不支持freshness参数，直接搜索
    return web_search(query, count=count)


def search_code(query: str, count: int = 5) -> Dict[str, Any]:
    """
    搜索代码示例
    
    Args:
        query: 搜索关键词
        count: 返回结果数量
    
    Returns:
        搜索结果
    """
    logger.info(f"搜索代码：{query}")
    
    # 代码搜索通常添加 site:github.com
    enhanced_query = f"{query} site:github.com OR site:stackoverflow.com"
    return web_search(enhanced_query, count=count)


def format_search_results(results: List[Dict], max_results: int = 3) -> str:
    """
    格式化搜索结果为用户友好的文本
    
    Args:
        results: 搜索结果列表
        max_results: 最大显示数量
    
    Returns:
        格式化后的文本
    """
    if not results:
        return "未找到相关结果。"
    
    formatted = []
    for i, result in enumerate(results[:max_results], 1):
        title = result.get('title', '无标题')
        url = result.get('url', '')
        snippet = result.get('snippet', '无摘要')
        date = result.get('date', '')
        
        # 清理snippet中的换行符
        snippet = snippet.replace('\n', ' ').strip()
        
        item = f"{i}. **{title}**\n"
        if url:
            item += f"   🔗 {url}\n"
        if snippet:
            item += f"   📝 {snippet}\n"
        if date:
            item += f"   📅 {date}"
        
        formatted.append(item)
    
    return "\n\n".join(formatted)