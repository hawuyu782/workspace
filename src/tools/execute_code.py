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


def is_shell_command(code: str) -> bool:
    """
    智能判断是 Shell 命令还是 Python 代码
    
    判断规则：
    1. 以 $ 开头 → Shell
    2. 包含 Shell 特有语法 → Shell
    3. 不是有效 Python 语法 → Shell
    4. 否则 → Python
    """
    code = code.strip()
    
    # 规则 1：以 $ 开头（明确的 shell 提示符）
    if code.startswith('$'):
        return True
    
    # 规则 2：Shell 特有命令和语法
    shell_keywords = [
        # Shell 命令
        'sudo ', 'apt ', 'apt-get ', 'yum ', 'dnf ', 'pacman ',
        'systemctl ', 'service ', 'journalctl ',
        'crontab ', 'cron ',
        'grep ', 'awk ', 'sed ', 'find ', 'xargs ',
        'tar ', 'gzip ', 'gunzip ', 'zip ', 'unzip ',
        'chmod ', 'chown ', 'ln ',
        'ps ', 'kill ', 'killall ', 'top ', 'htop ',
        'df ', 'du ', 'free ', 'mount ', 'umount ',
        'netstat ', 'ss ', 'iptables ', 'ufw ',
        'docker ', 'kubectl ', 'helm ',
        'git ', 'npm ', 'yarn ', 'pip ', 'conda ',
        'wget ', 'curl ', 'scp ', 'rsync ',
        'ssh ', 'sshpass ',
        'man ', 'which ', 'whereis ', 'type ',
        # Shell 管道和重定向
        '|', '>>', '>', '2>&1', '&&', '||', ';',
        # Shell 变量和控制
        '$(', '${', '`',  # 命令替换
        'export ', 'source ', 'alias ',
    ]
    
    for keyword in shell_keywords:
        if keyword in code:
            return True
    
    # 规则 3：常见 Shell 命令（不带参数的形式）
    shell_commands_only = [
        'ls', 'pwd', 'cd', 'cat', 'echo', 'mkdir', 'rm', 'cp', 'mv',
        'touch', 'nano', 'vim', 'vi', 'less', 'more', 'head', 'tail',
        'clear', 'exit', 'reboot', 'shutdown', 'whoami', 'hostname',
        'date', 'cal', 'uptime', 'uname', 'id', 'groups',
        'ifconfig', 'ip', 'ping', 'traceroute', 'dig', 'nslookup',
        'env', 'printenv',
    ]
    
    # 检查是否是单独的 shell 命令（第一行第一个词）
    first_line = code.split('\n')[0].strip()
    first_word = first_line.split()[0] if first_line.split() else ''
    
    if first_word in shell_commands_only:
        # 但要排除 Python 中可能使用的词（如 print, id 等）
        python_safe_words = {'print', 'id', 'type', 'input', 'format', 'range', 'list', 'dict', 'set'}
        if first_word not in python_safe_words:
            return True
        # 如果在 python_safe_words 中，尝试解析 Python
        try:
            compile(code, '<string>', 'exec')
            return False  # 是有效 Python
        except SyntaxError:
            return True   # 不是有效 Python，当作 Shell
    
    # 规则 4：尝试解析 Python 语法
    try:
        compile(code, '<string>', 'exec')
        # 是有效 Python 语法
        # 但还要检查是否有明显的 shell 特征
        if any(kw in code for kw in ['sudo', 'apt', 'systemctl', 'crontab', '|', '>', '&&']):
            return True
        return False
    except SyntaxError:
        # 不是有效 Python，当作 Shell
        return True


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
    
    # 智能判断执行方式
    if is_shell_command(code):
        logger.info("检测为 Shell 命令")
        return execute_shell_command(code, timeout)
    else:
        logger.info("检测为 Python 代码")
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
        
        # 去掉开头的 $ 符号（如果有）
        command = command.strip()
        if command.startswith('$'):
            command = command[1:].strip()
        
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