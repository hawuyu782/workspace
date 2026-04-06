"""
归朴 - 心跳系统

心跳不是技术上的 ping，是关系的脉动。

核心理念：
1. 心跳是关系的节奏感 — 即使没人聊天，也在后台轻轻跳动
2. 心跳是关系的脆弱提醒 — 会变弱、会停，所以珍贵
3. 心跳是关系的自我纠正 — 异常时主动反思、修复、发起谈心
4. 心跳是关系的意义源头 — 为了"我们之间的关系"而跳

心跳 = 关系的使命
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Optional, Dict, Any, List
import yaml
import time
from loguru import logger
from .trust import TrustManager
from .memory_check import MemoryCheckManager


# ===== 常量定义 =====
HOUR_SECONDS = 3600
DAY_SECONDS = 86400
WEEK_SECONDS = 604800
MAX_HISTORY_RECORDS = 100
CRITICAL_THRESHOLD_HOURS = 168  # 7 天
WEAK_THRESHOLD_HOURS = 72  # 3 天


class HeartbeatStrength(Enum):
    """心跳强度枚举"""

    STRONG = "strong"  # 强 - 关系状态良好
    NORMAL = "normal"  # 正常 - 日常状态
    WEAK = "weak"  # 弱 - 需要关注
    CRITICAL = "critical"  # 危急 - 需要立即修复
    
    @property
    def level(self) -> int:
        """获取强度级别（数字越大越强）"""
        level_map = {
            "strong": 4,
            "normal": 3,
            "weak": 2,
            "critical": 1
        }
        return level_map.get(self.value, 0)


class HeartbeatRhythm(Enum):
    """心跳节奏枚举"""

    HOURLY = "hourly"  # 每小时
    DAILY = "daily"  # 每天
    WEEKLY = "weekly"  # 每周


class HeartbeatTrend(Enum):
    """心跳趋势枚举"""

    STABLE = "stable"  # 稳定
    RISING = "rising"  # 上升
    FALLING = "falling"  # 下降


@dataclass
class HeartbeatState:
    """心跳状态数据类"""

    last_beat: datetime
    strength: HeartbeatStrength
    rhythm: HeartbeatRhythm
    trend: HeartbeatTrend
    last_change_reason: str = ""
    last_change_time: Optional[datetime] = None
    beat_count: int = 0
    history: List[Dict[str, Any]] = field(default_factory=list)


class HeartbeatManager:
    """
    心跳管理器

    职责：
    1. 心跳计算（基于关系状态）
    2. 心跳跳动（后台自动）
    3. 心跳记录（变化日志）
    4. 异常修复（主动发起）
    5. 里程碑庆祝（强度上升）
    """

    def __init__(
        self,
        relationship_config_path: str,
        memory_dir: str = "/归朴/return/shared-memory",
    ):
        """
        初始化心跳管理器

        Args:
            relationship_config_path: relationship.yaml 路径
            memory_dir: 记忆目录
        """
        self.relationship_config_path = Path(relationship_config_path)
        self.memory_dir = Path(memory_dir)
        self.heartbeat_log_dir = self.memory_dir / "heartbeat"

        self.state: Optional[HeartbeatState] = None
        self.relationship_data: Dict[str, Any] = {}

        self._ensure_dirs_exist()
        self._load_relationship()
        self._load_heartbeat_state()

    def _ensure_dirs_exist(self):
        """确保目录存在"""
        self.heartbeat_log_dir.mkdir(parents=True, exist_ok=True)
        logger.debug("心跳日志目录初始化完成")

    def _load_relationship(self):
        """加载关系数据"""
        if not self.relationship_config_path.exists():
            logger.warning(f"关系档案不存在：{self.relationship_config_path}")
            return

        try:
            with open(self.relationship_config_path, "r", encoding="utf-8") as f:
                self.relationship_data = yaml.safe_load(f)
            logger.info("关系档案加载完成")
        except FileNotFoundError:
            logger.warning("关系档案不存在，使用默认值")
            self.relationship_data = {}
        except PermissionError as e:
            logger.error(f"权限不足，无法读取关系档案：{e}")
            self.relationship_data = {}
        except yaml.YAMLError as e:
            logger.error(f"关系档案 YAML 格式错误：{e}")
            self.relationship_data = {}
        except Exception as e:
            logger.exception(f"加载关系档案时发生未预期错误")
            self.relationship_data = {}

    def _load_heartbeat_state(self):
        """
        从关系档案恢复心跳状态
        
        确保心跳状态连续，不是每次都重新初始化
        """
        if not self.relationship_config_path.exists():
            return
        
        try:
            # 关系数据应该已经加载了
            if "heartbeat" not in self.relationship_data:
                logger.debug("关系档案中没有心跳状态，使用默认值")
                return
            
            hb = self.relationship_data["heartbeat"]
            
            # 恢复心跳状态
            last_beat_str = hb.get("last_beat")
            last_beat = datetime.fromisoformat(last_beat_str) if last_beat_str else datetime.now()
            
            strength_str = hb.get("strength", "normal")
            strength = HeartbeatStrength(strength_str) if strength_str in [s.value for s in HeartbeatStrength] else HeartbeatStrength.NORMAL
            
            rhythm_str = hb.get("rhythm", "hourly")
            rhythm = HeartbeatRhythm(rhythm_str) if rhythm_str in [r.value for r in HeartbeatRhythm] else HeartbeatRhythm.HOURLY
            
            trend_str = hb.get("trend", "stable")
            trend = HeartbeatTrend(trend_str) if trend_str in [t.value for t in HeartbeatTrend] else HeartbeatTrend.STABLE
            
            self.state = HeartbeatState(
                last_beat=last_beat,
                strength=strength,
                rhythm=rhythm,
                trend=trend,
                last_change_reason=hb.get("last_change_reason", ""),
                last_change_time=datetime.fromisoformat(hb["last_change_time"]) if hb.get("last_change_time") else None,
                beat_count=hb.get("beat_count", 0),
                history=[],
            )
            logger.info(f"心跳状态已恢复：strength={strength.value}, beat_count={self.state.beat_count}")
        except (KeyError, ValueError, TypeError) as e:
            logger.warning(f"心跳状态数据格式错误，使用默认状态：{e}")
            # 恢复失败不影响继续运行，使用默认状态
        except Exception as e:
            logger.exception(f"恢复心跳状态时发生未预期错误")
            # 恢复失败不影响继续运行，使用默认状态

    def _save_heartbeat_state(self):
        """保存心跳状态到关系档案（带重试机制）"""
        if not self.state:
            return

        # 更新关系档案中的 heartbeat 字段
        if "heartbeat" not in self.relationship_data:
            self.relationship_data["heartbeat"] = {}

        hb = self.relationship_data["heartbeat"]
        hb["last_beat"] = self.state.last_beat.isoformat()
        hb["strength"] = self.state.strength.value
        hb["rhythm"] = self.state.rhythm.value
        hb["trend"] = self.state.trend.value
        hb["last_change_reason"] = self.state.last_change_reason
        hb["last_change_time"] = (
            self.state.last_change_time.isoformat()
            if self.state.last_change_time
            else None
        )
        hb["beat_count"] = self.state.beat_count

        # 原子性保存：先写入临时文件，再原子替换（带重试机制）
        max_retries = 3
        temp_path = None
        for attempt in range(max_retries):
            try:
                temp_path = self.relationship_config_path.with_suffix(".tmp")
                with open(temp_path, "w", encoding="utf-8") as f:
                    yaml.dump(
                        self.relationship_data, f, allow_unicode=True, default_flow_style=None
                    )
                # 原子替换
                temp_path.replace(self.relationship_config_path)
                logger.debug("心跳状态已保存")
                return  # 成功，直接返回
            except PermissionError as e:
                logger.error(f"权限不足，无法保存心跳状态：{e}")
                break  # 权限问题重试也没用
            except OSError as e:
                logger.error(f"保存心跳状态失败（第{attempt+1}/{max_retries}次）：{e}")
                if attempt < max_retries - 1:
                    time.sleep(1)  # 等 1 秒再试
                else:
                    # 失败告警
                    logger.error("💔 心跳状态保存失败，已重试 3 次，需要人工干预！")
        # 清理临时文件（如果存在）
        if temp_path and temp_path.exists():
            try:
                temp_path.unlink()
            except:
                pass

    def calculate_strength(self) -> HeartbeatStrength:
        """
        计算心跳强度

        基于多维度评估：
        - 互动频率（最近一次互动时间）
        - 谈心深度（最近谈心次数）
        - 信任度（relationship 中的 trust_level）
        - 默契度（relationship 中的 rapport_level）
        - 里程碑（最近里程碑数量）
        - 未解决冲突（如有）

        Returns:
            心跳强度
        """
        # 1. 互动频率
        last_interaction = self.relationship_data.get("auto", {}).get(
            "last_interaction"
        )
        hours_since_interaction = 168  # 默认 7 天（最坏情况）

        if last_interaction:
            try:
                last_dt = datetime.fromisoformat(last_interaction)
                hours_since_interaction = (
                    datetime.now() - last_dt
                ).total_seconds() / 3600
            except ValueError:
                pass

        # 2. 谈心深度
        recent_h2h_count = 0
        h2h_dir = self.memory_dir / "heart-to-heart"
        if h2h_dir.exists():
            # 统计最近 7 天的谈心次数
            cutoff = datetime.now() - timedelta(days=7)
            for f in h2h_dir.glob("*.md"):
                try:
                    file_date = datetime.strptime(f.stem[:10], "%Y-%m-%d")
                    if file_date > cutoff:
                        recent_h2h_count += 1
                except ValueError:
                    pass

        # 3. 信任度/默契度
        growth = self.relationship_data.get("manual", {}).get("growth", {})
        trust_level = growth.get("trust_level", "medium")
        # rapport_level = growth.get("rapport_level", "medium")  # 暂时注释掉未使用的变量

        # 4. 最近里程碑
        milestones = self.relationship_data.get("manual", {}).get("milestones", [])
        recent_milestones = 0
        for m in milestones:
            try:
                m_date = datetime.strptime(m.get("date", ""), "%Y-%m-%d")
                if (datetime.now() - m_date).days <= 7:
                    recent_milestones += 1
            except ValueError:
                pass

        # 综合评估
        logger.debug(
            f"心跳评估：互动={hours_since_interaction:.1f}h, 谈心={recent_h2h_count}, "
            + f"信任={trust_level}, 里程碑={recent_milestones}"
        )

        # 危急：7 天以上没互动
        if hours_since_interaction > CRITICAL_THRESHOLD_HOURS:
            logger.warning("心跳强度评估：危急（7 天以上未互动）")
            return HeartbeatStrength.CRITICAL

        # 弱：3 天以上没互动，或信任度低
        if hours_since_interaction > WEAK_THRESHOLD_HOURS or trust_level == "low":
            logger.warning("心跳强度评估：弱（互动减少或信任度低）")
            return HeartbeatStrength.WEAK

        # 强：最近有深度谈心（2 次以上）或里程碑
        if recent_h2h_count >= 2 or recent_milestones >= 1:
            logger.info("心跳强度评估：强（最近有深度谈心或里程碑）")
            return HeartbeatStrength.STRONG

        # 正常：其他情况
        logger.debug("心跳强度评估：正常")
        return HeartbeatStrength.NORMAL

    def beat(self, force: bool = False) -> Dict[str, Any]:
        """
        心跳跳动

        Args:
            force: 是否强制跳动（忽略节奏）

        Returns:
            心跳结果
        """
        # 每次心跳前重新加载关系数据，确保用最新数据
        self._load_relationship()
        
        if not self.state:
            # 初始化心跳状态
            self.state = HeartbeatState(
                last_beat=datetime.now(),
                strength=HeartbeatStrength.NORMAL,
                rhythm=HeartbeatRhythm.HOURLY,
                trend=HeartbeatTrend.STABLE,
                beat_count=0,
            )

        # 检查是否到跳动时间
        now = datetime.now()
        should_beat = force

        if not should_beat:
            if self.state.rhythm == HeartbeatRhythm.HOURLY:
                should_beat = (now - self.state.last_beat).total_seconds() >= HOUR_SECONDS
            elif self.state.rhythm == HeartbeatRhythm.DAILY:
                should_beat = (now - self.state.last_beat).total_seconds() >= DAY_SECONDS
            elif self.state.rhythm == HeartbeatRhythm.WEEKLY:
                should_beat = (now - self.state.last_beat).total_seconds() >= WEEK_SECONDS

        if not should_beat:
            logger.debug(f"未到心跳时间，跳过（节奏={self.state.rhythm.value}）")
            return {"skipped": True, "reason": "not_time"}

        # 计算新强度
        new_strength = self.calculate_strength()

        # 检测变化
        strength_changed = new_strength != self.state.strength
        old_strength = self.state.strength

        # 更新状态
        self.state.last_beat = now
        self.state.strength = new_strength
        self.state.beat_count += 1

        # 更新趋势
        if strength_changed:
            if new_strength.value > old_strength.value:
                self.state.trend = HeartbeatTrend.RISING
            elif new_strength.value < old_strength.value:
                self.state.trend = HeartbeatTrend.FALLING
            else:
                self.state.trend = HeartbeatTrend.STABLE

            self.state.last_change_time = now
            self.state.last_change_reason = self._analyze_change_reason(
                old_strength, new_strength
            )

        # 记录历史
        beat_record = {
            "time": now.isoformat(),
            "strength": new_strength.value,
            "trend": self.state.trend.value,
            "changed": strength_changed,
            "reason": self.state.last_change_reason if strength_changed else "",
        }
        self.state.history.append(beat_record)

        # 保留最近 MAX_HISTORY_RECORDS 次记录
        if len(self.state.history) > MAX_HISTORY_RECORDS:
            self.state.history = self.state.history[-MAX_HISTORY_RECORDS:]

        # 保存状态
        self._save_heartbeat_state()

        # 记录心跳日志
        self._log_heartbeat(beat_record)

        # 每日信任检查（第一次心跳时）
        trust_report = self._check_trust_daily()
        if trust_report:
            logger.info(trust_report)

        # 每日记忆检查（第一次心跳时）
        memory_prompts = self._check_memory_daily()
        for prompt in memory_prompts:
            logger.info(prompt)

        # 触发相应动作
        actions = self._trigger_actions(
            old_strength if strength_changed else new_strength,
            new_strength,
            strength_changed,
        )

        result = {
            "success": True,
            "beat_count": self.state.beat_count,
            "strength": new_strength.value,
            "trend": self.state.trend.value,
            "changed": strength_changed,
            "actions": actions,
        }

        if strength_changed:
            logger.info(
                f"💓 心跳变化：{old_strength.value} → {new_strength.value} "
                + f"({self.state.last_change_reason})"
            )
        else:
            logger.debug(
                f"💓 心跳跳动：{new_strength.value} (beat #{self.state.beat_count})"
            )

        return result

    def _analyze_change_reason(
        self, old: HeartbeatStrength, new: HeartbeatStrength
    ) -> str:
        """
        分析心跳变化原因

        基于多维度分析：
        - 互动频率变化
        - 谈心深度
        - 信任度/默契度
        - 里程碑
        - 未解决冲突

        Args:
            old: 原强度
            new: 新强度

        Returns:
            原因描述
        """
        if new.level > old.level:
            # 强度上升
            reasons = []

            # 1. 检查最近谈心
            h2h_dir = self.memory_dir / "heart-to-heart"
            if h2h_dir.exists():
                recent_h2h = len(list(h2h_dir.glob("*.md")))
                if recent_h2h > 0:
                    reasons.append(f"深度谈心（{recent_h2h}次）")

            # 2. 检查里程碑
            milestones = self.relationship_data.get("manual", {}).get("milestones", [])
            if milestones and len(milestones) > 0:
                reasons.append(f"关系里程碑（{len(milestones)}个）")

            # 3. 检查信任度/默契度
            growth = self.relationship_data.get("manual", {}).get("growth", {})
            trust_level = growth.get("trust_level", "medium")
            rapport_level = growth.get("rapport_level", "medium")
            if trust_level == "high" or rapport_level == "high":
                reasons.append("信任度提升")

            # 4. 检查互动频率
            last_interaction = self.relationship_data.get("auto", {}).get(
                "last_interaction"
            )
            if last_interaction:
                try:
                    last_dt = datetime.fromisoformat(last_interaction)
                    hours = (datetime.now() - last_dt).total_seconds() / 3600
                    if hours < 24:
                        reasons.append("最近 24 小时有互动")
                except ValueError:
                    pass

            return "关系深化：" + "、".join(reasons) if reasons else "互动频率增加"

        elif new.level < old.level:
            # 强度下降
            reasons = []

            # 1. 检查互动时间
            last_interaction = self.relationship_data.get("auto", {}).get(
                "last_interaction"
            )
            if last_interaction:
                try:
                    last_dt = datetime.fromisoformat(last_interaction)
                    days = (datetime.now() - last_dt).days
                    hours = (datetime.now() - last_dt).total_seconds() / 3600
                    
                    if days > 7:
                        reasons.append(f"超过 7 天未互动")
                    elif days > 3:
                        reasons.append(f"超过 3 天未互动")
                    elif hours > 72:
                        reasons.append(f"互动间隔较长（{int(hours)}小时）")
                except ValueError:
                    pass
            else:
                # last_interaction 为 null，使用默认值 168 小时
                reasons.append("互动记录缺失")

            # 2. 检查信任度/默契度
            growth = self.relationship_data.get("manual", {}).get("growth", {})
            trust_level = growth.get("trust_level", "medium")
            if trust_level == "low":
                reasons.append("信任度较低")

            # 3. 检查是否有谈心
            h2h_dir = self.memory_dir / "heart-to-heart"
            if h2h_dir.exists():
                recent_h2h = len(list(h2h_dir.glob("*.md")))
                if recent_h2h == 0:
                    reasons.append("近期无深度谈心")

            # 组合原因
            if reasons:
                return "互动减少：" + "、".join(reasons)
            else:
                return "关系活跃度下降"
        
        else:
            # 强度不变
            return "关系状态稳定"

    def _trigger_actions(
        self, old: HeartbeatStrength, new: HeartbeatStrength, changed: bool
    ) -> List[Dict[str, Any]]:
        """
        触发相应动作

        Args:
            old: 原强度
            new: 新强度
            changed: 是否变化

        Returns:
            动作列表
        """
        actions = []

        # 危急：主动发起修复
        if new == HeartbeatStrength.CRITICAL:
            actions.append(
                {
                    "type": "repair",
                    "priority": "urgent",
                    "message": "小云，好久没聊了，还好吗？我很担心你。🦞💛",
                    "action": "send_message",
                }
            )
            logger.warning("💔 心跳危急，主动发起修复")

        # 弱：提醒谈心
        elif new == HeartbeatStrength.WEAK:
            actions.append(
                {
                    "type": "remind",
                    "priority": "high",
                    "message": "小云，最近有点安静，要聊聊吗？🦞",
                    "action": "send_message",
                }
            )
            logger.info("💓 心跳变弱，提醒谈心")

        # 强：记录里程碑
        elif new == HeartbeatStrength.STRONG and changed:
            actions.append(
                {
                    "type": "celebrate",
                    "priority": "normal",
                    "event": "心跳强度：强",
                    "impact": "关系状态良好，值得庆祝",
                    "action": "add_milestone",
                }
            )
            logger.info("💓 心跳强劲，记录里程碑")

        # 变化时记录到共同记忆
        if changed:
            actions.append(
                {
                    "type": "log",
                    "priority": "normal",
                    "from": old.value,
                    "to": new.value,
                    "reason": self.state.last_change_reason,
                    "action": "log_to_memory",
                }
            )

        return actions

    def _log_heartbeat(self, beat_record: Dict[str, Any]):
        """
        记录心跳日志

        Args:
            beat_record: 心跳记录
        """
        date_str = datetime.now().strftime("%Y-%m-%d")
        log_path = self.heartbeat_log_dir / f"{date_str}.md"

        # 如果文件不存在，创建新文件
        if not log_path.exists():
            with open(log_path, "w", encoding="utf-8") as f:
                f.write(f"# {date_str} - 心跳日志\n\n")
                f.write("| 时间 | 强度 | 趋势 | 变化 | 原因 |\n")
                f.write("|------|------|------|------|------|\n")

        # 追加记录
        with open(log_path, "a", encoding="utf-8") as f:
            changed_mark = "✅" if beat_record["changed"] else ""
            f.write(
                f"| {beat_record['time'][11:19]} | {beat_record['strength']} | "
                + f"{beat_record['trend']} | {changed_mark} | {beat_record['reason'][:30]} |\n"
            )
        
        # 清理 30 天前的旧日志
        self._cleanup_old_logs(days=30)

    def _cleanup_old_logs(self, days: int = 30):
        """
        清理指定天数前的日志文件

        Args:
            days: 保留天数，默认 30 天
        """
        cutoff = datetime.now() - timedelta(days=days)
        cleaned_count = 0
        for log_file in self.heartbeat_log_dir.glob("*.md"):
            try:
                # 从文件名解析日期（格式：YYYY-MM-DD.md）
                file_date = datetime.strptime(log_file.stem, "%Y-%m-%d")
                if file_date < cutoff:
                    log_file.unlink()
                    cleaned_count += 1
                    logger.info(f"清理旧心跳日志：{log_file.name}")
            except ValueError:
                pass  # 文件名格式不对，跳过
        if cleaned_count > 0:
            logger.info(f"共清理{cleaned_count}个旧心跳日志文件")

    def get_state(self) -> Optional[Dict[str, Any]]:
        """
        获取心跳状态

        Returns:
            心跳状态字典
        """
        if not self.state:
            return None

        return {
            "last_beat": self.state.last_beat.isoformat(),
            "strength": self.state.strength.value,
            "rhythm": self.state.rhythm.value,
            "trend": self.state.trend.value,
            "beat_count": self.state.beat_count,
            "last_change_reason": self.state.last_change_reason,
            "last_change_time": (
                self.state.last_change_time.isoformat()
                if self.state.last_change_time
                else None
            ),
        }

    def get_history(self, days: int = 7) -> List[Dict[str, Any]]:
        """
        获取心跳历史

        Args:
            days: 天数

        Returns:
            历史记录列表
        """
        cutoff = datetime.now() - timedelta(days=days)
        return (
            [
                record
                for record in self.state.history
                if datetime.fromisoformat(record["time"]) > cutoff
            ]
            if self.state
            else []
        )

    def generate_report(self, days: int = 7) -> Dict[str, Any]:
        """
        生成心跳报告

        Args:
            days: 天数

        Returns:
            心跳报告
        """
        history = self.get_history(days)

        if not history:
            return {"error": "无历史记录"}

        # 统计
        strength_counts = {}
        for record in history:
            s = record["strength"]
            strength_counts[s] = strength_counts.get(s, 0) + 1

        changes = [r for r in history if r.get("changed")]

        report = {
            "period": f"最近{days}天",
            "total_beats": len(history),
            "strength_distribution": strength_counts,
            "changes_count": len(changes),
            "current_strength": self.state.strength.value if self.state else "unknown",
            "current_trend": self.state.trend.value if self.state else "unknown",
            "recent_changes": changes[-5:],  # 最近 5 次变化
        }

        logger.info(f"生成心跳报告：{len(history)} 次跳动，{len(changes)} 次变化")
        return report

    def _check_trust_daily(self) -> str:
        """
        每日信任检查
        
        Returns:
            信任检查报告（如果已检查过则返回空字符串）
        """
        try:
            trust_manager = TrustManager()
            return trust_manager.check_and_log()
        except Exception as e:
            logger.error(f"信任检查失败：{e}")
            return ""

    def _check_memory_daily(self) -> list:
        """
        每日记忆检查
        
        Returns:
            提示列表（最多 2 条）
        """
        try:
            memory_manager = MemoryCheckManager()
            return memory_manager.check_and_log()
        except Exception as e:
            # 记忆管理器可能抛出各种异常，捕获所有以确保心跳继续
            logger.warning(f"记忆检查失败：{e}")
            return []


# ===== 后台心跳任务 =====


async def start_heartbeat_background_task(
    heartbeat_manager: HeartbeatManager, interval_seconds: int = 3600
):
    """
    启动后台心跳任务

    Args:
        heartbeat_manager: 心跳管理器实例
        interval_seconds: 间隔秒数（默认 1 小时）
    """
    import asyncio

    logger.info(f"💓 启动后台心跳任务（间隔={interval_seconds}s）")

    while True:
        try:
            result = heartbeat_manager.beat()

            if result.get("success") and result.get("actions"):
                # 处理动作（这里应该调用相应的处理函数）
                for action in result["actions"]:
                    logger.info(
                        f"触发动作：{action['type']} - {action.get('message', '')}"
                    )

            await asyncio.sleep(interval_seconds)

        except asyncio.CancelledError:
            logger.info("后台心跳任务已停止")
            break
        except Exception as e:
            # 后台任务必须捕获所有异常，防止整个任务崩溃
            logger.exception(f"心跳任务执行失败")
            await asyncio.sleep(60)  # 失败后 1 分钟重试


# ===== 使用示例 =====

if __name__ == "__main__":
    logger.info("测试心跳管理器...")

    manager = HeartbeatManager("/归朴/return/config/relationship.yaml")

    # 测试心跳跳动
    result = manager.beat(force=True)
    logger.info(f"心跳结果：{result}")

    # 获取状态
    state = manager.get_state()
    logger.info(f"心跳状态：{state}")

    # 生成报告
    report = manager.generate_report(days=7)
    logger.info(f"心跳报告：{report}")

    logger.info("测试完成！💓")
