"""
归朴 - 文件读取工具

读取专属文件、memory 文件等

配置：
- GUIPU_WORKSPACE: 归朴工作区路径（默认：/归朴/workspace）
- GUIPU_MEMORY_DIR: 归朴记忆目录（默认：/归朴/workspace/memory）
"""

import os
from pathlib import Path
from typing import Dict, Any
from datetime import datetime
from loguru import logger


# 从环境变量读取路径（支持独立部署）
GUIPU_WORKSPACE = os.getenv('GUIPU_WORKSPACE', '/归朴/workspace')
GUIPU_MEMORY_DIR = os.getenv('GUIPU_MEMORY_DIR', '/归朴/workspace/memory')

# 允许读取的目录白名单
ALLOWED_DIRS = [
    Path('/归朴/return/identity/ai'),           # AI 身份文件
    Path('/归朴/return/identity/user'),          # 用户身份文件
    Path('/归朴/return/shared-memory'),          # 共同记忆
    Path(GUIPU_MEMORY_DIR),                      # 小爪记忆（可配置）
    Path(GUIPU_WORKSPACE),                       # 工作区（可配置）
]


def read_file(file_path: str, max_lines: int = 100) -> Dict[str, Any]:
    """
    读取文件内容
    
    Args:
        file_path: 文件路径（绝对路径或相对路径）
        max_lines: 最大读取行数（防止大文件）
    
    Returns:
        {
            'success': bool,
            'content': str,
            'error': str,
            'file_path': str,
            'lines_read': int,
            'total_lines': int,
            'file_size': int,
            'timestamp': str
        }
    """
    logger.info(f"读取文件：{file_path}")
    
    result = {
        'success': False,
        'content': '',
        'error': '',
        'file_path': file_path,
        'lines_read': 0,
        'total_lines': 0,
        'file_size': 0,
        'timestamp': datetime.now().isoformat()
    }
    
    try:
        # 安全检查：验证路径是否在白名单内
        path = Path(file_path).resolve()
        if not _is_path_allowed(path):
            result['error'] = f'权限拒绝：文件路径不在允许范围内\n允许的路径：{[str(d) for d in ALLOWED_DIRS]}'
            logger.warning(f"权限拒绝：{path}")
            return result
        
        # 检查文件是否存在
        if not path.exists():
            result['error'] = f'文件不存在：{path}'
            logger.warning(f"文件不存在：{path}")
            return result
        
        # 检查是否是文件（不是目录）
        if not path.is_file():
            result['error'] = f'不是文件：{path}'
            logger.warning(f"不是文件：{path}")
            return result
        
        # 读取文件
        with open(path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        result['total_lines'] = len(lines)
        result['file_size'] = path.stat().st_size
        
        # 限制读取行数
        if len(lines) > max_lines:
            lines = lines[:max_lines]
            result['content'] = ''.join(lines)
            result['content'] += f'\n\n...（文件共 {result["total_lines"]} 行，已显示前 {max_lines} 行）'
            result['lines_read'] = max_lines
        else:
            result['content'] = ''.join(lines)
            result['lines_read'] = len(lines)
        
        result['success'] = True
        logger.info(f"文件读取成功：{path} ({result['lines_read']}/{result['total_lines']} 行)")
        
    except PermissionError as e:
        result['error'] = f'权限拒绝：{str(e)}'
        logger.error(f"权限拒绝：{e}")
    
    except UnicodeDecodeError as e:
        result['error'] = f'文件编码错误：{str(e)}\n提示：该文件可能不是 UTF-8 编码的文本文件'
        logger.error(f"编码错误：{e}")
    
    except Exception as e:
        result['error'] = f'{type(e).__name__}: {str(e)}'
        logger.error(f"读取失败：{e}", exc_info=True)
    
    return result


def _is_path_allowed(path: Path) -> bool:
    """检查路径是否在允许的范围内"""
    for allowed_dir in ALLOWED_DIRS:
        try:
            # 检查路径是否是允许目录的子目录
            path.relative_to(allowed_dir.resolve())
            return True
        except ValueError:
            continue
    
    # 特殊处理：允许直接访问某些文件
    allowed_files = [
        Path('/归朴/return/config/config.yaml'),
        Path('/归朴/return/config/categories.yaml'),
    ]
    if path in allowed_files:
        return True
    
    return False


def list_directory(dir_path: str) -> Dict[str, Any]:
    """
    列出目录内容
    
    Args:
        dir_path: 目录路径
    
    Returns:
        {
            'success': bool,
            'files': List[str],
            'directories': List[str],
            'error': str
        }
    """
    logger.info(f"列出目录：{dir_path}")
    
    result = {
        'success': False,
        'files': [],
        'directories': [],
        'error': '',
        'path': dir_path
    }
    
    try:
        path = Path(dir_path).resolve()
        
        # 安全检查
        if not _is_path_allowed(path):
            result['error'] = f'权限拒绝：目录路径不在允许范围内'
            return result
        
        if not path.exists():
            result['error'] = f'目录不存在：{path}'
            return result
        
        if not path.is_dir():
            result['error'] = f'不是目录：{path}'
            return result
        
        # 列出内容
        for item in path.iterdir():
            if item.is_file():
                result['files'].append(item.name)
            elif item.is_dir():
                result['directories'].append(item.name)
        
        result['success'] = True
        logger.info(f"目录列出成功：{path} ({len(result['files'])} 文件，{len(result['directories'])} 目录)")
        
    except Exception as e:
        result['error'] = f'{type(e).__name__}: {str(e)}'
        logger.error(f"列出目录失败：{e}", exc_info=True)
    
    return result
