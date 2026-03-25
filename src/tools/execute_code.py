"""
归朴 - 代码执行工具

执行 Python 代码和 Shell 命令，返回结果
"""

import sys
import io
import traceback
import subprocess
from typing import Dict, Any, Optional
from pathlib import Path
from datetime import datetime
from loguru import logger


def execute_code(code: str, timeout: int = 30) -> Dict[str, Any]:
    """
    执行 Python 代码或 Shell 命令
    
    Args:
        code: 要执行的 Python 代码或 Shell 命令
        timeout: 超时时间（秒）
    
    Returns:
        执行结果字典
    """
    logger.info(f"执行代码/命令：{code[:100]}...")
    
    # 判断是 Shell 命令还是 Python 代码
    is_shell_command = any(cmd in code.strip() for cmd in ['ipconfig', 'ifconfig', 'ip addr', 'ping', 'curl', 'wget', 'ls ', 'cd ', 'pwd', 'cat ', 'echo '])
    
    if is_shell_command:
        return execute_shell_command(code, timeout)
    else:
        return execute_python_code(code, timeout)


def execute_python_code(code: str, timeout: int = 30) -> Dict[str, Any]:
    """
    执行 Python 代码
    
    Args:
        code: 要执行的 Python 代码
        timeout: 超时时间（秒）
    
    Returns:
        执行结果字典
    """
    # 捕获输出
    old_stdout = sys.stdout
    old_stderr = sys.stderr
    stdout_buffer = io.StringIO()
    stderr_buffer = io.StringIO()
    
    result = {
        'success': False,
        'output': '',
        'error': '',
        'execution_time': 0,
        'timestamp': datetime.now().isoformat(),
        'type': 'python'
    }
    
    try:
        # 重定向输出
        sys.stdout = stdout_buffer
        sys.stderr = stderr_buffer
        
        # 执行代码
        start_time = datetime.now()
        
        # 创建执行环境
        exec_env = {
            '__builtins__': __builtins__,
            'print': print,
            'len': len,
            'str': str,
            'int': int,
            'float': float,
            'list': list,
            'dict': dict,
            'set': set,
            'tuple': tuple,
            'range': range,
            'sum': sum,
            'min': min,
            'max': max,
            'abs': abs,
            'round': round,
            'sorted': sorted,
            'enumerate': enumerate,
            'zip': zip,
            'map': map,
            'filter': filter,
            'datetime': datetime,
            'Path': Path,
            # 添加常用库
            'os': __import__('os'),
            'sys': sys,
            'json': __import__('json'),
            're': __import__('re'),
            'math': __import__('math'),
            'random': __import__('random'),
            'subprocess': __import__('subprocess'),
        }
        
        # 执行代码
        exec(code, exec_env)
        
        end_time = datetime.now()
        result['execution_time'] = (end_time - start_time).total_seconds()
        result['success'] = True
        result['output'] = stdout_buffer.getvalue()
        
        logger.info(f"Python 代码执行成功，耗时：{result['execution_time']}秒")
        
    except Exception as e:
        result['error'] = f"{type(e).__name__}: {str(e)}\n\n{traceback.format_exc()}"
        logger.error(f"Python 代码执行失败：{result['error']}")
        
    finally:
        # 恢复输出
        sys.stdout = old_stdout
        sys.stderr = old_stderr
    
    return result


def execute_shell_command(command: str, timeout: int = 30) -> Dict[str, Any]:
    """
    执行 Shell 命令
    
    Args:
        command: Shell 命令
        timeout: 超时时间（秒）
    
    Returns:
        执行结果字典
    """
    result = {
        'success': False,
        'output': '',
        'error': '',
        'execution_time': 0,
        'timestamp': datetime.now().isoformat(),
        'type': 'shell'
    }
    
    try:
        start_time = datetime.now()
        
        # 执行命令
        process = subprocess.Popen(
            command,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        try:
            stdout, stderr = process.communicate(timeout=timeout)
            result['output'] = stdout
            if stderr:
                result['error'] = stderr
            result['success'] = (process.returncode == 0)
            
        except subprocess.TimeoutExpired:
            process.kill()
            result['error'] = f'命令执行超时（{timeout}秒）'
            logger.error(result['error'])
        
        end_time = datetime.now()
        result['execution_time'] = (end_time - start_time).total_seconds()
        
        logger.info(f"Shell 命令执行完成，耗时：{result['execution_time']}秒")
        
    except Exception as e:
        result['error'] = f"{type(e).__name__}: {str(e)}"
        logger.error(f"Shell 命令执行失败：{result['error']}")
    
    return result
