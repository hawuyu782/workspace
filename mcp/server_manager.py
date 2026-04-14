"""
MCP 服务管理器

负责：
- MCP 服务进程管理（启动/停止/重启）
- 后台运行
- 健康检查
"""

import subprocess
import os
import signal
import time
import logging
import atexit
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

MCP_ENV_VAR = 'MINIMAX_API_KEY'
MCP_HOST_VAR = 'MINIMAX_API_HOST'
MCP_HOST = 'https://api.minimaxi.com'
MCP_COMMAND = ['uvx', 'minimax-coding-plan-mcp']
PID_FILE = '/归朴/return/mcp/mcp_server.pid'
LOG_FILE = '/归朴/return/logs/mcp.log'


def get_api_key() -> Optional[str]:
    """从 .env 文件获取 API Key"""
    env_path = Path('/归朴/return/.env')
    if env_path.exists():
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line.startswith(MCP_ENV_VAR + '='):
                    return line.split('=', 1)[1].strip()
    return os.environ.get(MCP_ENV_VAR)


class MCPServerManager:
    """MCP 服务管理器"""
    
    def __init__(self):
        self.process: Optional[subprocess.Popen] = None
        self.pid_file = Path(PID_FILE)
        self.log_file = Path(LOG_FILE)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
    
    def is_running(self) -> bool:
        """检查服务是否运行"""
        if self.pid_file.exists():
            try:
                pid = int(self.pid_file.read_text().strip())
                os.kill(pid, 0)  # 检查进程是否存在
                return True
            except (ValueError, ProcessLookupError):
                self.pid_file.unlink()
        return False
    
    def start(self, background: bool = True) -> bool:
        """启动 MCP 服务"""
        if self.is_running():
            logger.info("MCP 服务已在运行")
            return True
        
        api_key = get_api_key()
        if not api_key:
            logger.error("未找到 MINIMAX_API_KEY")
            return False
        
        env = os.environ.copy()
        env[MCP_ENV_VAR] = api_key
        env[MCP_HOST_VAR] = MCP_HOST
        
        try:
            if background:
                # 后台运行
                log_fd = open(self.log_file, 'a')
                self.process = subprocess.Popen(
                    MCP_COMMAND,
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=log_fd,
                    stderr=subprocess.STDOUT,
                    preexec_fn=os.setsid
                )
                self.pid_file.write_text(str(self.process.pid))
                logger.info(f"MCP 服务已启动 (PID: {self.process.pid})")
            else:
                # 前台运行
                self.process = subprocess.Popen(
                    MCP_COMMAND,
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1
                )
                self.pid_file.write_text(str(self.process.pid))
                logger.info(f"MCP 服务已启动 (PID: {self.process.pid})")
            
            # 注册退出清理
            atexit.register(self.stop)
            return True
            
        except Exception as e:
            logger.error(f"启动 MCP 服务失败: {e}")
            return False
    
    def stop(self):
        """停止 MCP 服务"""
        if self.pid_file.exists():
            try:
                pid = int(self.pid_file.read_text().strip())
                os.killpg(os.getpgid(pid), signal.SIGTERM)
                logger.info(f"MCP 服务已停止 (PID: {pid})")
            except (ValueError, ProcessLookupError):
                pass
            self.pid_file.unlink()
    
    def restart(self):
        """重启 MCP 服务"""
        self.stop()
        time.sleep(1)
        return self.start()
    
    def get_status(self) -> dict:
        """获取服务状态"""
        running = self.is_running()
        pid = None
        if running and self.pid_file.exists():
            pid = int(self.pid_file.read_text().strip())
        
        return {
            'running': running,
            'pid': pid,
            'log_file': str(self.log_file),
            'log_size': self.log_file.stat().st_size if self.log_file.exists() else 0
        }


# 全局实例
_server_manager: Optional[MCPServerManager] = None


def get_server_manager() -> MCPServerManager:
    global _server_manager
    if _server_manager is None:
        _server_manager = MCPServerManager()
    return _server_manager


if __name__ == '__main__':
    # 测试
    mgr = get_server_manager()
    print("状态:", mgr.get_status())
    print("启动服务...")
    mgr.start()
    print("状态:", mgr.get_status())
