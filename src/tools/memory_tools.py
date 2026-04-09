"""
归朴 - 记忆工具

搜索和读取归朴的记忆系统
"""

from pathlib import Path
from typing import Dict, Any, List
from loguru import logger
import re

MEMORY_BASE = Path("/归朴/return/shared-memory")


def memory_search(query: str, limit: int = 5) -> Dict[str, Any]:
    """
    搜索归朴的记忆
    
    Args:
        query: 搜索关键词
        limit: 返回结果数量
    
    Returns:
        搜索结果列表
    """
    logger.info(f"🔍 搜索记忆：{query}")
    
    results = []
    query_lower = query.lower()
    
    # 搜索所有 .md 文件
    search_paths = [
        MEMORY_BASE / "heart-to-heart",  # 谈心记录
        MEMORY_BASE / "milestones",      # 里程碑
        MEMORY_BASE / "daily-logs",      # 日常日志
        MEMORY_BASE / "decisions",       # 共同决定
        MEMORY_BASE / "personal",        # 个人文件
    ]
    
    for search_path in search_paths:
        if not search_path.exists():
            continue
        
        for file_path in search_path.glob("*.md"):
            try:
                content = file_path.read_text(encoding="utf-8")
                
                # 简单关键词匹配
                if query_lower in content.lower():
                    # 提取相关片段
                    lines = content.split("\n")
                    relevant_lines = []
                    for i, line in enumerate(lines):
                        if query_lower in line.lower():
                            start = max(0, i - 2)
                            end = min(len(lines), i + 3)
                            relevant_lines.append("\n".join(lines[start:end]))
                    
                    results.append({
                        "file": str(file_path.relative_to(MEMORY_BASE)),
                        "relevance": len(relevant_lines),
                        "preview": relevant_lines[0][:200] if relevant_lines else content[:200]
                    })
                    
            except Exception as e:
                logger.warning(f"读取文件失败：{file_path} - {e}")
    
    # 按相关性排序
    results.sort(key=lambda x: x["relevance"], reverse=True)
    
    return {
        "success": True,
        "query": query,
        "count": len(results[:limit]),
        "results": results[:limit]
    }


def memory_read(file_path: str) -> Dict[str, Any]:
    """
    读取指定的记忆文件
    
    Args:
        file_path: 记忆文件路径
    
    Returns:
        文件内容
    """
    logger.info(f"📖 读取记忆文件：{file_path}")
    
    # 安全校验：只允许读取 memory 目录下的文件
    full_path = MEMORY_BASE / file_path
    
    if not str(full_path.resolve()).startswith(str(MEMORY_BASE.resolve())):
        return {"success": False, "error": "无权限读取该文件"}
    
    if not full_path.exists():
        return {"success": False, "error": "文件不存在"}
    
    try:
        content = full_path.read_text(encoding="utf-8")
        return {
            "success": True,
            "file_path": file_path,
            "content": content,
            "size": len(content)
        }
    except Exception as e:
        return {"success": False, "error": str(e)}
