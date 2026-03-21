"""
归朴 - 主动代理模块

实现归朴的主动消息能力，在合适的时机主动联系用户
"""

import json
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from enum import Enum

logger = logging.getLogger(__name__)


class ActiveReason(Enum):
    """主动消息的触发原因"""
    HEARTBEAT_WEAK = "heartbeat_weak"  # 心跳变弱
    SERVICE_ERROR = "service_error"  # 服务异常
    SCHEDULED_TASK = "scheduled_task"  # 定时任务完成
    MILESTONE = "milestone"  # 里程碑达成
    DEEP_THINKING = "deep_thinking"  # 深度思考
    EMERGENCY = "emergency"  # 紧急情况


# 频率限制配置
FREQUENCY_LIMITS = {
    ActiveReason.HEARTBEAT_WEAK: {"max_per_day": 1, "emergency": False},
    ActiveReason.SERVICE_ERROR: {"max_per_day": -1, "emergency": True},  # -1 = 无限制
    ActiveReason.SCHEDULED_TASK: {"max_per_day": 5, "emergency": False},
    ActiveReason.MILESTONE: {"max_per_day": -1, "emergency": True},
    ActiveReason.DEEP_THINKING: {"max_per_week": 10, "emergency": False},
    ActiveReason.EMERGENCY: {"max_per_day": -1, "emergency": True},
}

# 时间窗口（9:00-24:00）
TIME_WINDOW_START = 9
TIME_WINDOW_END = 24


class ActiveAgent:
    """主动代理"""
    
    def __init__(self, memory_base: Path):
        """
        初始化主动代理
        
        Args:
            memory_base: 记忆库基础路径
        """
        self.memory_base = memory_base
        self.state_file = memory_base / "active_agent_state.json"
        
        # 加载状态
        self.state = self._load_state()
        
        logger.info("主动代理已初始化")
    
    def _load_state(self) -> Dict:
        """加载状态"""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r', encoding='utf-8') as f:
                    state = json.load(f)
                logger.info(f"加载主动代理状态：{state.get('enabled', True)}")
                return state
            except Exception as e:
                logger.error(f"加载状态失败：{e}")
        
        # 默认状态
        return {
            "enabled": True,  # 默认开启
            "daily_counts": {},  # 每日计数 {reason: count}
            "weekly_counts": {},  # 每周计数 {reason: count}
            "last_reset_date": None,  # 上次重置日期
            "last_send_time": None,  # 上次发送时间
        }
    
    def _save_state(self):
        """保存状态"""
        try:
            # 确保目录存在
            self.state_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(self.state_file, 'w', encoding='utf-8') as f:
                json.dump(self.state, f, ensure_ascii=False, indent=2)
            
            logger.debug("主动代理状态已保存")
        except Exception as e:
            logger.error(f"保存状态失败：{e}")
    
    def _reset_daily_counts_if_needed(self):
        """检查并重置每日计数（每天 0:00）"""
        today = datetime.now().strftime("%Y-%m-%d")
        
        if self.state.get("last_reset_date") != today:
            logger.info(f"重置每日计数：{today}")
            self.state["daily_counts"] = {}
            self.state["last_reset_date"] = today
            self._save_state()
    
    def _reset_weekly_counts_if_needed(self):
        """检查并重置每周计数（每周一 0:00）"""
        # 获取本周一的日期
        today = datetime.now()
        monday = today - timedelta(days=today.weekday())
        monday_str = monday.strftime("%Y-%m-%d")
        
        if self.state.get("last_weekly_reset") != monday_str:
            logger.info(f"重置每周计数：{monday_str}")
            self.state["weekly_counts"] = {}
            self.state["last_weekly_reset"] = monday_str
            self._save_state()
    
    def is_enabled(self) -> bool:
        """检查是否启用"""
        return self.state.get("enabled", True)
    
    def set_enabled(self, enabled: bool):
        """设置启用状态"""
        self.state["enabled"] = enabled
        self._save_state()
        logger.info(f"主动代理已{'开启' if enabled else '关闭'}")
    
    def in_time_window(self) -> bool:
        """检查当前时间是否在发送窗口内（9:00-24:00）"""
        hour = datetime.now().hour
        return TIME_WINDOW_START <= hour < TIME_WINDOW_END
    
    def should_send(self, reason: ActiveReason) -> bool:
        """
        判断是否应该发送消息
        
        Args:
            reason: 触发原因
        
        Returns:
            True=可以发送，False=跳过
        """
        # 检查开关
        if not self.is_enabled():
            logger.info(f"主动消息已跳过：主动代理已关闭")
            return False
        
        # 检查时间窗口
        if not self.in_time_window():
            # 紧急情况不受时间窗口限制
            if not FREQUENCY_LIMITS[reason]["emergency"]:
                logger.info(f"主动消息已跳过：不在时间窗口内（{reason.value}）")
                return False
        
        # 重置计数
        self._reset_daily_counts_if_needed()
        self._reset_weekly_counts_if_needed()
        
        # 检查频率限制
        limits = FREQUENCY_LIMITS[reason]
        
        # 每日限制
        max_per_day = limits.get("max_per_day", -1)
        if max_per_day >= 0:
            current_count = self.state["daily_counts"].get(reason.value, 0)
            if current_count >= max_per_day:
                logger.info(f"主动消息已跳过：达到每日上限（{reason.value}: {current_count}/{max_per_day}）")
                return False
        
        # 每周限制
        max_per_week = limits.get("max_per_week", -1)
        if max_per_week >= 0:
            current_count = self.state["weekly_counts"].get(reason.value, 0)
            if current_count >= max_per_week:
                logger.info(f"主动消息已跳过：达到每周上限（{reason.value}: {current_count}/{max_per_week}）")
                return False
        
        return True
    
    def send(self, message: str, reason: ActiveReason, send_func=None):
        """
        发送主动消息
        
        Args:
            message: 消息内容
            reason: 触发原因
            send_func: 发送函数（可选，如果不传则只记录）
        """
        if not self.should_send(reason):
            return False
        
        # 更新计数
        self._reset_daily_counts_if_needed()
        self._reset_weekly_counts_if_needed()
        
        reason_str = reason.value
        self.state["daily_counts"][reason_str] = self.state["daily_counts"].get(reason_str, 0) + 1
        
        # 每周计数
        if "max_per_week" in FREQUENCY_LIMITS[reason]:
            self.state["weekly_counts"][reason_str] = self.state["weekly_counts"].get(reason_str, 0) + 1
        
        # 记录发送时间
        self.state["last_send_time"] = datetime.now().isoformat()
        self._save_state()
        
        # 发送消息
        if send_func:
            try:
                send_func(message)
                logger.info(f"主动消息已发送：{reason.value} - {message[:50]}...")
                
                # 记录到日志
                self._log_active_message(reason, message)
                
                return True
            except Exception as e:
                logger.error(f"发送主动消息失败：{e}")
                return False
        else:
            logger.info(f"主动消息已记录（未发送）：{reason.value} - {message[:50]}...")
            self._log_active_message(reason, message)
            return True
    
    def _log_active_message(self, reason: ActiveReason, message: str):
        """记录主动消息到日志"""
        log_file = self.memory_base / "active_messages.jsonl"
        
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "reason": reason.value,
            "message": message,
            "daily_count": self.state["daily_counts"].get(reason.value, 0),
        }
        
        try:
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
        except Exception as e:
            logger.error(f"记录主动消息失败：{e}")
    
    def get_status(self) -> Dict:
        """获取状态信息"""
        self._reset_daily_counts_if_needed()
        self._reset_weekly_counts_if_needed()
        
        return {
            "enabled": self.is_enabled(),
            "in_time_window": self.in_time_window(),
            "daily_counts": self.state.get("daily_counts", {}),
            "weekly_counts": self.state.get("weekly_counts", {}),
            "last_send_time": self.state.get("last_send_time"),
        }
    
    def get_daily_usage(self, reason: ActiveReason = None) -> Dict[str, int]:
        """获取今日使用情况"""
        self._reset_daily_counts_if_needed()
        
        if reason:
            return {
                reason.value: self.state["daily_counts"].get(reason.value, 0)
            }
        else:
            return self.state.get("daily_counts", {})
    
    def get_weekly_usage(self, reason: ActiveReason = None) -> Dict[str, int]:
        """获取本周使用情况"""
        self._reset_weekly_counts_if_needed()
        
        if reason:
            return {
                reason.value: self.state["weekly_counts"].get(reason.value, 0)
            }
        else:
            return self.state.get("weekly_counts", {})
