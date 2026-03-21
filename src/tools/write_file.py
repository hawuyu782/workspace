"""
归朴 - 文件写入工具

写入专属文件、memory 文件等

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

# 允许写入的目录白名单
ALLOWED_WRITE_DIRS = [
    Path('/归朴/return/shared-memory'),          # 共同记忆
    Path('/归朴/return/daily-logs'),             # 日常日志
    Path(GUIPU_MEMORY_DIR),                      # 小爪记忆（可配置）
]

# 禁止写入的文件黑名单
FORBIDDEN_FILES = [
    # 核心配置文件
    Path('/归朴/return/config/config.yaml'),
    # 身份文件（防止误改）
    Path('/归朴/return/identity/ai/xiaozhua-exclusive.md'),
    Path('/归朴/return/identity/user/USER.md'),
]


def write_file(file_path: str, content: str, mode: str = 'write', 
               append_text: str = None) -> Dict[str, Any]:
    """
    写入文件内容
    
    Args:
        file_path: 文件路径
        content: 要写入的内容
        mode: 写入模式
            - 'write': 覆盖写入
            - 'append': 追加写入
            - 'insert': 在文件开头插入
        append_text: 追加模式下的分隔文本（可选）
    
    Returns:
        {
            'success': bool,
            'file_path': str,
            'bytes_written': int,
            'mode': str,
            'backup_path': str,
            'error': str,
            'timestamp': str
        }
    """
    logger.info(f"写入文件：{file_path} (模式：{mode})")
    
    result = {
        'success': False,
        'file_path': file_path,
        'bytes_written': 0,
        'mode': mode,
        'backup_path': None,
        'error': '',
        'timestamp': datetime.now().isoformat()
    }
    
    try:
        # 安全检查：验证路径是否在白名单内
        path = Path(file_path).resolve()
        if not _is_write_allowed(path):
            result['error'] = f'权限拒绝：文件路径不在允许写入范围内\n允许的路径：{[str(d) for d in ALLOWED_WRITE_DIRS]}'
            logger.warning(f"写入权限拒绝：{path}")
            return result
        
        # 检查黑名单
        if path in FORBIDDEN_FILES:
            result['error'] = f'禁止写入：该文件在黑名单中\n文件：{path}'
            logger.warning(f"写入黑名单文件：{path}")
            return result
        
        # 确保父目录存在
        path.parent.mkdir(parents=True, exist_ok=True)
        
        # 如果是覆盖写入，先备份现有文件
        backup_path = None
        if mode == 'write' and path.exists():
            backup_path = path.with_suffix(path.suffix + f'.backup.{datetime.now().strftime("%Y%m%d%H%M%S")}')
            import shutil
            shutil.copy2(path, backup_path)
            result['backup_path'] = str(backup_path)
            logger.info(f"已备份文件：{backup_path}")
        
        # 写入文件
        if mode == 'write':
            # 覆盖写入
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            result['bytes_written'] = len(content.encode('utf-8'))
            
        elif mode == 'append':
            # 追加写入
            with open(path, 'a', encoding='utf-8') as f:
                if append_text and path.stat().st_size > 0:
                    f.write(f'\n{append_text}\n')
                f.write(content)
            result['bytes_written'] = len(content.encode('utf-8'))
            
        elif mode == 'insert':
            # 在文件开头插入
            if path.exists():
                with open(path, 'r', encoding='utf-8') as f:
                    existing_content = f.read()
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
                    f.write('\n')
                    f.write(existing_content)
            else:
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
            result['bytes_written'] = len(content.encode('utf-8'))
        
        else:
            result['error'] = f'未知的写入模式：{mode}'
            return result
        
        result['success'] = True
        logger.info(f"文件写入成功：{path} ({result['bytes_written']} 字节)")
        
    except PermissionError as e:
        result['error'] = f'权限拒绝：{str(e)}'
        logger.error(f"权限拒绝：{e}")
    
    except Exception as e:
        # 如果写入失败且有备份，恢复备份
        if result['backup_path']:
            try:
                import shutil
                shutil.copy2(result['backup_path'], path)
                logger.info(f"已恢复备份：{path}")
            except:
                logger.error(f"恢复备份失败")
        
        result['error'] = f'{type(e).__name__}: {str(e)}'
        logger.error(f"写入失败：{e}", exc_info=True)
    
    return result


def _is_write_allowed(path: Path) -> bool:
    """检查路径是否允许写入"""
    for allowed_dir in ALLOWED_WRITE_DIRS:
        try:
            # 检查路径是否是允许目录的子目录
            path.relative_to(allowed_dir.resolve())
            return True
        except ValueError:
            continue
    
    return False


def create_backup(file_path: str) -> Dict[str, Any]:
    """
    创建文件备份
    
    Args:
        file_path: 文件路径
    
    Returns:
        {
            'success': bool,
            'backup_path': str,
            'error': str
        }
    """
    logger.info(f"创建备份：{file_path}")
    
    result = {
        'success': False,
        'backup_path': None,
        'error': ''
    }
    
    try:
        path = Path(file_path).resolve()
        
        if not path.exists():
            result['error'] = f'文件不存在：{path}'
            return result
        
        # 创建备份
        backup_path = path.with_suffix(path.suffix + f'.backup.{datetime.now().strftime("%Y%m%d%H%M%S")}')
        import shutil
        shutil.copy2(path, backup_path)
        
        result['success'] = True
        result['backup_path'] = str(backup_path)
        logger.info(f"备份创建成功：{backup_path}")
        
    except Exception as e:
        result['error'] = f'{type(e).__name__}: {str(e)}'
        logger.error(f"创建备份失败：{e}", exc_info=True)
    
    return result
