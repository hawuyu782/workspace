"""
归朴 - 网页搜索工具

搜索网络信息
"""

from typing import Dict, Any, List
from datetime import datetime
from loguru import logger
import requests
import json


def web_search(query: str, count: int = 5, freshness: str = None) -> Dict[str, Any]:
    """
    搜索网页信息
    
    Args:
        query: 搜索关键词
        count: 返回结果数量（1-10）
        freshness: 时间过滤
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
    logger.info(f"网页搜索：{query} (count={count}, freshness={freshness})")
    
    result = {
        'success': False,
        'results': [],
        'error': '',
        'query': query,
        'count': 0,
        'timestamp': datetime.now().isoformat()
    }
    
    try:
        # 使用 web_search 工具（OpenClaw 内置）
        # 这里调用 OpenClaw 的 web_search 功能
        search_result = _execute_web_search(query, count, freshness)
        
        if search_result and 'results' in search_result:
            result['results'] = search_result['results']
            result['count'] = len(result['results'])
            result['success'] = True
            logger.info(f"搜索成功：{result['count']} 条结果")
        else:
            result['error'] = '搜索返回结果为空'
            logger.warning("搜索结果为空")
    
    except Exception as e:
        result['error'] = f'{type(e).__name__}: {str(e)}'
        logger.error(f"搜索失败：{e}", exc_info=True)
    
    return result


def _execute_web_search(query: str, count: int, freshness: str) -> Dict[str, Any]:
    """
    执行网页搜索（使用 OpenClaw web_search 工具）
    
    由于在归朴环境中，我们通过 subprocess 调用 openclaw 命令
    或者直接调用 web_search API
    """
    import subprocess
    import json
    
    try:
        # 构建命令
        cmd = ['openclaw', 'web_search', '--json', f'--count={count}']
        
        if freshness:
            cmd.append(f'--freshness={freshness}')
        
        cmd.append(query)
        
        # 执行命令
        process = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if process.returncode == 0:
            # 解析 JSON 输出
            search_result = json.loads(process.stdout)
            return {
                'results': search_result.get('results', []),
                'total': search_result.get('total', 0)
            }
        else:
            logger.error(f"搜索命令失败：{process.stderr}")
            return {'results': [], 'total': 0}
    
    except FileNotFoundError:
        # openclaw 命令不存在，使用备用方案
        logger.warning("openclaw 命令不存在，使用备用搜索方案")
        return _fallback_search(query, count)
    
    except subprocess.TimeoutExpired:
        logger.error("搜索超时")
        return {'results': [], 'total': 0}


def _fallback_search(query: str, count: int) -> Dict[str, Any]:
    """
    备用搜索方案（直接调用 Brave Search API）
    """
    # 注意：这里需要 API Key，实际使用时需要配置
    # 暂时返回空结果
    logger.warning("备用搜索方案需要配置 API Key")
    return {'results': [], 'total': 0}


def search_news(query: str, count: int = 5) -> Dict[str, Any]:
    """
    搜索新闻
    
    Args:
        query: 搜索关键词
        count: 返回结果数量
    
    Returns:
        搜索结果
    """
    logger.info(f"搜索新闻：{query}")
    
    # 新闻搜索通常使用 freshness='pw'（过去 7 天）
    return web_search(query, count=count, freshness='pw')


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
        snippet = result.get('snippet', '')[:200]  # 限制摘要长度
        
        formatted.append(f"{i}. **{title}**")
        formatted.append(f"   链接：{url}")
        if snippet:
            formatted.append(f"   摘要：{snippet}...")
        formatted.append("")
    
    return '\n'.join(formatted)
