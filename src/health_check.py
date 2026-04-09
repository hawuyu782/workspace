"""
归朴系统健康检查模块

监控：
1. 飞书连接状态
2. WebSocket 连接状态
3. 模型 API 可用性
4. 心跳服务状态

异常时：
- 记录日志
- 推送告警
"""

import logging
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

logger = logging.getLogger(__name__)


class HealthChecker:
    """归朴健康检查器"""
    
    def __init__(self, framework=None):
        self.framework = framework
        self.log_file = Path("/归朴/return/logs/health_check.log")
        
    def check_all(self) -> Dict[str, Any]:
        """执行所有健康检查"""
        results = {
            "timestamp": datetime.now().isoformat(),
            "checks": {}
        }
        
        # 1. 检查飞书进程
        results["checks"]["feishu_process"] = self._check_feishu_process()
        
        # 2. 检查 WebSocket 连接
        results["checks"]["websocket"] = self._check_websocket()
        
        # 3. 检查心跳服务
        results["checks"]["heartbeat"] = self._check_heartbeat()
        
        # 4. 检查模型 API
        results["checks"]["model_api"] = self._check_model_api()
        
        # 记录日志
        self._log_results(results)
        
        # 如果有异常，推送告警
        if self._has_issues(results):
            self._send_alert(results)
        
        return results
    
    def _check_feishu_process(self) -> Dict[str, Any]:
        """检查飞书进程"""
        try:
            result = subprocess.run(
                ["pgrep", "-f", "start_feishu_framework_streaming"],
                capture_output=True, text=True
            )
            running = len(result.stdout.strip()) > 0
            return {
                "status": "healthy" if running else "error",
                "running": running,
                "pid": result.stdout.strip() if running else None
            }
        except Exception as e:
            return {"status": "error", "error": str(e)}
    
    def _check_websocket(self) -> Dict[str, Any]:
        """检查 WebSocket 连接"""
        try:
            log_file = Path("/归朴/return/logs/feishu-framework.log")
            if not log_file.exists():
                return {"status": "unknown", "reason": "日志文件不存在"}
            
            content = subprocess.run(
                ["tail", "-100", str(log_file)],
                capture_output=True, text=True
            ).stdout
            
            connected = "connected to wss://" in content
            last_connect = None
            
            for line in content.split("\n"):
                if "connected to wss://" in line:
                    last_connect = line.split("|")[0].strip()
            
            return {
                "status": "healthy" if connected else "warning",
                "connected": connected,
                "last_connect": last_connect
            }
        except Exception as e:
            return {"status": "error", "error": str(e)}
    
    def _check_heartbeat(self) -> Dict[str, Any]:
        """检查心跳服务"""
        try:
            if not self.framework or not hasattr(self.framework, "heartbeat"):
                return {"status": "unknown", "reason": "心跳模块未初始化"}
            
            strength = self.framework.heartbeat.strength
            last_beat = getattr(self.framework.heartbeat, "last_beat_time", None)
            
            return {
                "status": "healthy" if strength in ["strong", "normal"] else "warning",
                "strength": strength,
                "last_beat": str(last_beat) if last_beat else None
            }
        except Exception as e:
            return {"status": "error", "error": str(e)}
    
    def _check_model_api(self) -> Dict[str, Any]:
        """检查模型 API"""
        try:
            log_file = Path("/归朴/return/logs/feishu-framework.log")
            if not log_file.exists():
                return {"status": "unknown", "reason": "日志文件不存在"}
            
            content = subprocess.run(
                ["tail", "-50", str(log_file)],
                capture_output=True, text=True
            ).stdout
            
            has_error = "Error code: 529" in content or "API 返回异常" in content
            
            return {
                "status": "warning" if has_error else "healthy",
                "has_recent_errors": has_error
            }
        except Exception as e:
            return {"status": "error", "error": str(e)}
    
    def _has_issues(self, results: Dict) -> bool:
        """检查是否有问题"""
        for check in results["checks"].values():
            if check.get("status") in ["error", "warning"]:
                return True
        return False
    
    def _log_results(self, results: Dict):
        """记录检查结果"""
        timestamp = results["timestamp"]
        log_msg = f"[{timestamp}] 健康检查："
        
        for name, check in results["checks"].items():
            status = check.get("status", "unknown")
            log_msg += f"\n  {name}: {status}"
        
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.log_file, "a") as f:
            f.write(log_msg + "\n")
        
        logger.info(log_msg)
    
    def _send_alert(self, results: Dict):
        """发送告警"""
        try:
            from tools.message_tools import send_message
            
            issues = []
            for name, check in results["checks"].items():
                if check.get("status") in ["error", "warning"]:
                    issues.append(f"- {name}: {check.get("status")}")
            
            msg = f"""⚠️ 归朴健康检查告警

检测到以下问题：
{chr(10).join(issues)}

时间：{results["timestamp"]}"""
            
            send_message(msg, channel="feishu")
            logger.info("✅ 健康告警已发送")
            
        except Exception as e:
            logger.error(f"发送告警失败：{e}")


_health_checker = None


def get_health_checker(framework=None) -> HealthChecker:
    """获取全局健康检查器"""
    global _health_checker
    if _health_checker is None:
        _health_checker = HealthChecker(framework)
    return _health_checker
