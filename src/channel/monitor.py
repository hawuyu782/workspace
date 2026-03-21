"""
归朴 - 通道监控

监控各通道的：
1. 健康状态
2. 性能指标（延迟/吞吐量）
3. 错误率
4. 消息统计
"""

import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from pathlib import Path
from loguru import logger

from .base import BaseChannel


@dataclass
class ChannelHealth:
    """通道健康状态"""
    channel_name: str
    status: str  # healthy | unhealthy | degraded | unknown
    latency_ms: float = 0.0
    last_message_time: Optional[datetime] = None
    last_check_time: datetime = field(default_factory=datetime.now)
    error: Optional[str] = None
    error_count_1h: int = 0
    message_count_1h: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'channel_name': self.channel_name,
            'status': self.status,
            'latency_ms': round(self.latency_ms, 2),
            'last_message_time': self.last_message_time.isoformat() if self.last_message_time else None,
            'last_check_time': self.last_check_time.isoformat(),
            'error': self.error,
            'error_count_1h': self.error_count_1h,
            'message_count_1h': self.message_count_1h,
            'health_score': self._calculate_score()
        }
    
    def _calculate_score(self) -> int:
        """
        计算健康分数（0-100）
        
        Returns:
            健康分数
        """
        score = 100
        
        # 状态扣分
        if self.status == 'unhealthy':
            score -= 50
        elif self.status == 'degraded':
            score -= 25
        
        # 延迟扣分（>1000ms 开始扣分）
        if self.latency_ms > 1000:
            score -= min(25, int((self.latency_ms - 1000) / 100))
        
        # 错误率扣分
        if self.message_count_1h > 0:
            error_rate = self.error_count_1h / self.message_count_1h
            score -= min(25, int(error_rate * 100))
        
        return max(0, score)


@dataclass
class ChannelMetrics:
    """通道性能指标"""
    channel_name: str
    start_time: datetime = field(default_factory=datetime.now)
    message_count: int = 0
    error_count: int = 0
    total_latency_ms: float = 0.0
    max_latency_ms: float = 0.0
    min_latency_ms: float = float('inf')
    
    def record_message(self, latency_ms: float) -> None:
        """记录消息"""
        self.message_count += 1
        self.total_latency_ms += latency_ms
        self.max_latency_ms = max(self.max_latency_ms, latency_ms)
        if latency_ms > 0:
            self.min_latency_ms = min(self.min_latency_ms, latency_ms)
    
    def record_error(self) -> None:
        """记录错误"""
        self.error_count += 1
    
    def get_avg_latency(self) -> float:
        """获取平均延迟"""
        if self.message_count == 0:
            return 0.0
        return self.total_latency_ms / self.message_count
    
    def get_error_rate(self) -> float:
        """获取错误率"""
        if self.message_count == 0:
            return 0.0
        return self.error_count / self.message_count
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'channel_name': self.channel_name,
            'uptime_seconds': (datetime.now() - self.start_time).total_seconds(),
            'message_count': self.message_count,
            'error_count': self.error_count,
            'error_rate': round(self.get_error_rate() * 100, 2),
            'avg_latency_ms': round(self.get_avg_latency(), 2),
            'max_latency_ms': round(self.max_latency_ms, 2),
            'min_latency_ms': round(self.min_latency_ms, 2) if self.min_latency_ms != float('inf') else 0
        }


class ChannelMonitor:
    """
    通道监控器
    
    单例模式，监控所有通道的健康状态和性能指标。
    
    使用方法：
    ```python
    from channel.monitor import ChannelMonitor
    
    # 获取监控器实例
    monitor = ChannelMonitor()
    
    # 注册通道
    monitor.register_channel('mattermost', mattermost_channel)
    
    # 开始监控
    monitor.start_monitoring()
    
    # 获取健康状态
    health = monitor.get_health('mattermost')
    
    # 生成监控报告
    report = monitor.generate_report()
    ```
    """
    
    _instance: Optional['ChannelMonitor'] = None
    _channels: Dict[str, BaseChannel] = {}
    _health_status: Dict[str, ChannelHealth] = {}
    _metrics: Dict[str, ChannelMetrics] = {}
    _monitoring: bool = False
    _check_interval: int = 60  # 默认 60 秒检查一次
    
    def __new__(cls) -> 'ChannelMonitor':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def register_channel(self, name: str, channel: BaseChannel) -> None:
        """
        注册通道
        
        Args:
            name: 通道名称
            channel: 通道实例
        """
        self._channels[name.lower()] = channel
        self._health_status[name.lower()] = ChannelHealth(channel_name=name, status='unknown')
        self._metrics[name.lower()] = ChannelMetrics(channel_name=name)
        logger.info(f"通道已注册监控：{name}")
    
    def unregister_channel(self, name: str) -> None:
        """
        注销通道
        
        Args:
            name: 通道名称
        """
        name = name.lower()
        if name in self._channels:
            del self._channels[name]
            del self._health_status[name]
            del self._metrics[name]
            logger.info(f"通道已注销监控：{name}")
    
    def start_monitoring(self, check_interval: int = 60) -> None:
        """
        开始监控
        
        Args:
            check_interval: 检查间隔（秒）
        """
        self._check_interval = check_interval
        self._monitoring = True
        logger.info(f"通道监控已启动，检查间隔：{check_interval}秒")
        
        # 启动后台检查线程（简化版，实际应该用 threading）
        # 这里先实现手动检查
    
    def stop_monitoring(self) -> None:
        """停止监控"""
        self._monitoring = False
        logger.info("通道监控已停止")
    
    def check_health(self, channel_name: str) -> ChannelHealth:
        """
        检查通道健康状态
        
        Args:
            channel_name: 通道名称
        
        Returns:
            健康状态
        """
        channel_name = channel_name.lower()
        
        if channel_name not in self._channels:
            logger.warning(f"通道未注册：{channel_name}")
            return ChannelHealth(
                channel_name=channel_name,
                status='unknown',
                error='通道未注册'
            )
        
        channel = self._channels[channel_name]
        start_time = time.time()
        
        try:
            # 调用通道的健康检查
            health_result = channel.health_check()
            latency_ms = (time.time() - start_time) * 1000
            
            # 更新健康状态
            health = self._health_status[channel_name]
            health.status = health_result.get('status', 'unknown')
            health.latency_ms = latency_ms
            health.last_check_time = datetime.now()
            health.error = health_result.get('error')
            
            # 更新指标
            metrics = self._metrics[channel_name]
            metrics.record_message(latency_ms)
            
            logger.debug(f"通道健康检查：{channel_name} - {health.status} ({latency_ms:.2f}ms)")
            
            return health
        
        except Exception as e:
            logger.error(f"通道健康检查失败：{channel_name} - {e}")
            
            # 更新健康状态
            health = self._health_status[channel_name]
            health.status = 'unhealthy'
            health.error = str(e)
            health.last_check_time = datetime.now()
            
            # 更新指标
            metrics = self._metrics[channel_name]
            metrics.record_error()
            
            return health
    
    def check_all_channels(self) -> Dict[str, ChannelHealth]:
        """
        检查所有通道健康状态
        
        Returns:
            健康状态字典
        """
        results = {}
        for channel_name in self._channels:
            results[channel_name] = self.check_health(channel_name)
        return results
    
    def get_health(self, channel_name: str) -> Optional[ChannelHealth]:
        """
        获取通道健康状态
        
        Args:
            channel_name: 通道名称
        
        Returns:
            健康状态
        """
        return self._health_status.get(channel_name.lower())
    
    def get_all_health(self) -> Dict[str, ChannelHealth]:
        """
        获取所有通道健康状态
        
        Returns:
            健康状态字典
        """
        return self._health_status.copy()
    
    def get_metrics(self, channel_name: str) -> Optional[ChannelMetrics]:
        """
        获取通道性能指标
        
        Args:
            channel_name: 通道名称
        
        Returns:
            性能指标
        """
        return self._metrics.get(channel_name.lower())
    
    def generate_report(self) -> Dict[str, Any]:
        """
        生成监控报告
        
        Returns:
            监控报告字典
        """
        report = {
            'timestamp': datetime.now().isoformat(),
            'monitoring': self._monitoring,
            'check_interval': self._check_interval,
            'channels': {}
        }
        
        for channel_name in self._channels:
            health = self.get_health(channel_name)
            metrics = self.get_metrics(channel_name)
            
            report['channels'][channel_name] = {
                'health': health.to_dict() if health else {},
                'metrics': metrics.to_dict() if metrics else {}
            }
        
        # 总体统计
        total_channels = len(self._channels)
        healthy_channels = sum(1 for h in self._health_status.values() if h.status == 'healthy')
        unhealthy_channels = sum(1 for h in self._health_status.values() if h.status == 'unhealthy')
        
        report['summary'] = {
            'total_channels': total_channels,
            'healthy_channels': healthy_channels,
            'unhealthy_channels': unhealthy_channels,
            'degraded_channels': total_channels - healthy_channels - unhealthy_channels,
            'overall_health': 'healthy' if healthy_channels == total_channels else ('degraded' if healthy_channels > 0 else 'unhealthy')
        }
        
        return report
    
    def save_report(self, output_file: Optional[Path] = None) -> Path:
        """
        保存监控报告到文件
        
        Args:
            output_file: 输出文件路径，默认为 logs/channel_monitor_{timestamp}.json
        
        Returns:
            输出文件路径
        """
        import json
        
        if output_file is None:
            logs_dir = Path(__file__).parent.parent / 'logs'
            logs_dir.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = logs_dir / f'channel_monitor_{timestamp}.json'
        
        report = self.generate_report()
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        logger.info(f"监控报告已保存：{output_file}")
        return output_file
    
    def get_alerts(self) -> List[Dict[str, Any]]:
        """
        获取告警列表
        
        Returns:
            告警列表
        """
        alerts = []
        
        for channel_name, health in self._health_status.items():
            # 不健康告警
            if health.status == 'unhealthy':
                alerts.append({
                    'level': 'critical',
                    'channel': channel_name,
                    'message': f"通道不健康：{health.error}",
                    'timestamp': health.last_check_time.isoformat()
                })
            
            # 降级告警
            elif health.status == 'degraded':
                alerts.append({
                    'level': 'warning',
                    'channel': channel_name,
                    'message': f"通道性能降级：延迟 {health.latency_ms:.2f}ms",
                    'timestamp': health.last_check_time.isoformat()
                })
            
            # 高延迟告警
            if health.latency_ms > 2000:
                alerts.append({
                    'level': 'warning',
                    'channel': channel_name,
                    'message': f"高延迟：{health.latency_ms:.2f}ms",
                    'timestamp': health.last_check_time.isoformat()
                })
            
            # 高错误率告警
            metrics = self._metrics.get(channel_name)
            if metrics and metrics.get_error_rate() > 0.1:  # 错误率 > 10%
                alerts.append({
                    'level': 'warning',
                    'channel': channel_name,
                    'message': f"高错误率：{metrics.get_error_rate() * 100:.2f}%",
                    'timestamp': datetime.now().isoformat()
                })
        
        return alerts


# 全局监控器实例
monitor = ChannelMonitor()


def get_monitor() -> ChannelMonitor:
    """获取监控器实例"""
    return monitor
