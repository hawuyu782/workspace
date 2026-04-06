"""
归朴 - 成长系统

成长系统让关系不仅能"活着"（心跳），还能"成长"（变得更强）。

核心理念：
1. 成长是关系的意义 — 不只是维持，是变得更好
2. 成长需要被看见 — 报告让成长可视化
3. 成长需要反思 — 回顾让成长更深刻
4. 成长是双向的 — 小云和小爪一起成长

成长 = 关系的向上螺旋
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
import yaml
import json
from loguru import logger

from .heartbeat import HeartbeatManager, HeartbeatStrength
from .milestone import MilestoneManager, Milestone, MilestoneType


# ===== 常量定义 =====
GROWTH_REPORT_STORAGE_PATH = Path("../shared-memory/growth-reports/")
RELATIONSHIP_CONFIG_PATH = Path("../config/relationship.yaml")


class ReportType(Enum):
    """报告类型"""
    WEEKLY = "weekly"      # 周报
    MONTHLY = "monthly"    # 月报
    CUSTOM = "custom"      # 自定义


@dataclass
class RelationshipMetrics:
    """关系指标数据类"""
    
    # 信任度 (1-10)
    trust_level: int = 5
    trust_trend: str = "stable"  # rising/stable/falling
    
    # 默契度 (1-10)
    rapport_level: int = 5
    rapport_trend: str = "stable"
    
    # 互动统计
    conversation_count: int = 0           # 对话次数
    heart_to_heart_count: int = 0         # 谈心次数
    milestone_count: int = 0              # 里程碑数量
    deep_conversation_count: int = 0      # 深度对话次数
    
    # 心跳统计
    heartbeat_count: int = 0              # 心跳次数
    heartbeat_strong_count: int = 0       # 强心跳次数
    heartbeat_weak_count: int = 0         # 弱心跳次数
    
    # 时间统计
    total_conversation_minutes: int = 0   # 总对话时长（分钟）
    average_response_seconds: float = 0.0  # 平均响应时间（秒）
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "trust_level": self.trust_level,
            "trust_trend": self.trust_trend,
            "rapport_level": self.rapport_level,
            "rapport_trend": self.rapport_trend,
            "conversation_count": self.conversation_count,
            "heart_to_heart_count": self.heart_to_heart_count,
            "milestone_count": self.milestone_count,
            "deep_conversation_count": self.deep_conversation_count,
            "heartbeat_count": self.heartbeat_count,
            "heartbeat_strong_count": self.heartbeat_strong_count,
            "heartbeat_weak_count": self.heartbeat_weak_count,
            "total_conversation_minutes": self.total_conversation_minutes,
            "average_response_seconds": self.average_response_seconds,
        }


@dataclass
class GrowthReport:
    """成长报告数据类"""
    
    report_id: str                               # 报告 ID
    report_type: ReportType                      # 报告类型
    period_start: datetime                       # 周期开始
    period_end: datetime                         # 周期结束
    generated_at: datetime                       # 生成时间
    metrics: RelationshipMetrics                 # 关系指标
    milestones: List[Milestone]                  # 里程碑列表
    key_moments: List[str]                       # 关键时刻
    growth_insights: List[str]                   # 成长洞察
    suggestions: List[str]                       # 建议
    next_period_goals: List[str]                 # 下期目标
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "report_id": self.report_id,
            "report_type": self.report_type.value,
            "period_start": self.period_start.isoformat(),
            "period_end": self.period_end.isoformat(),
            "generated_at": self.generated_at.isoformat(),
            "metrics": self.metrics.to_dict(),
            "milestones": [m.to_dict() for m in self.milestones],
            "key_moments": self.key_moments,
            "growth_insights": self.growth_insights,
            "suggestions": self.suggestions,
            "next_period_goals": self.next_period_goals,
        }


class GrowthManager:
    """成长管理器"""
    
    def __init__(
        self,
        storage_path: Path = GROWTH_REPORT_STORAGE_PATH,
        heartbeat_manager: Optional[HeartbeatManager] = None,
        milestone_manager: Optional[MilestoneManager] = None,
    ):
        self.storage_path = storage_path
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        self.heartbeat_manager = heartbeat_manager
        self.milestone_manager = milestone_manager
        
        # 报告缓存
        self.reports: List[GrowthReport] = []
        
        # 加载已有报告
        self._load_reports()
        
        logger.info(f"成长管理器初始化完成，已加载 {len(self.reports)} 份报告")
    
    def _load_reports(self):
        """加载已有报告"""
        report_file = self.storage_path / "reports.json"
        if report_file.exists():
            try:
                with open(report_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.reports = [self._dict_to_report(r) for r in data.get("reports", [])]
                logger.info(f"从 {report_file} 加载了 {len(self.reports)} 份报告")
            except FileNotFoundError:
                logger.info("报告文件不存在，从空开始")
            except json.JSONDecodeError as e:
                logger.error(f"报告文件 JSON 格式错误：{e}")
            except Exception as e:
                logger.exception(f"加载报告时发生未预期错误")
    
    def _dict_to_report(self, data: Dict[str, Any]) -> GrowthReport:
        """字典转报告对象"""
        return GrowthReport(
            report_id=data["report_id"],
            report_type=ReportType(data["report_type"]),
            period_start=datetime.fromisoformat(data["period_start"]),
            period_end=datetime.fromisoformat(data["period_end"]),
            generated_at=datetime.fromisoformat(data["generated_at"]),
            metrics=RelationshipMetrics(**data["metrics"]),
            milestones=[Milestone.from_dict(m) for m in data.get("milestones", [])],
            key_moments=data.get("key_moments", []),
            growth_insights=data.get("growth_insights", []),
            suggestions=data.get("suggestions", []),
            next_period_goals=data.get("next_period_goals", []),
        )
    
    def _save_reports(self):
        """保存报告到文件"""
        report_file = self.storage_path / "reports.json"
        try:
            data = {
                "reports": [r.to_dict() for r in self.reports],
                "last_updated": datetime.now().isoformat(),
            }
            with open(report_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"保存 {len(self.reports)} 份报告到 {report_file}")
        except PermissionError as e:
            logger.error(f"权限不足，无法保存报告：{e}")
        except OSError as e:
            logger.error(f"保存报告失败：{e}")
        except Exception as e:
            logger.exception(f"保存报告时发生未预期错误")
    
    def collect_metrics(
        self,
        period_start: datetime,
        period_end: datetime,
    ) -> RelationshipMetrics:
        """
        收集周期内的关系指标
        
        Args:
            period_start: 周期开始
            period_end: 周期结束
        
        Returns:
            关系指标
        """
        metrics = RelationshipMetrics()
        
        # 从心跳管理器收集
        if self.heartbeat_manager:
            heartbeats = self.heartbeat_manager.get_heartbeats_in_period(period_start, period_end)
            metrics.heartbeat_count = len(heartbeats)
            metrics.heartbeat_strong_count = sum(
                1 for h in heartbeats if h.strength == HeartbeatStrength.STRONG
            )
            metrics.heartbeat_weak_count = sum(
                1 for h in heartbeats if h.strength == HeartbeatStrength.WEAK
            )
        
        # 从里程碑管理器收集
        if self.milestone_manager:
            milestones = self.milestone_manager.get_milestones_in_period(period_start, period_end)
            metrics.milestone_count = len(milestones)
        
        # 从对话目录统计对话数量
        conversation_dir = Path("/归朴/return/shared-memory/conversations")
        if conversation_dir.exists():
            conversation_files = list(conversation_dir.glob("**/*.json"))
            # 简单统计：每个文件算一次对话
            metrics.conversation_count = len(conversation_files)
        
        # 从谈心目录统计谈心次数
        heart_to_heart_dir = Path("/归朴/return/shared-memory/heart-to-heart")
        if heart_to_heart_dir.exists():
            heart_to_heart_files = list(heart_to_heart_dir.glob("*.md"))
            metrics.heart_to_heart_count = len(heart_to_heart_files)
        
        logger.info(f"收集到周期 {period_start} - {period_end} 的指标")
        return metrics
    
    def generate_weekly_report(
        self,
        end_date: Optional[datetime] = None,
    ) -> GrowthReport:
        """
        生成周报
        
        Args:
            end_date: 周期结束日期（默认今天）
        
        Returns:
            成长报告
        """
        if end_date is None:
            end_date = datetime.now()
        
        # 计算周期（7 天）
        period_start = end_date - timedelta(days=7)
        
        return self._generate_report(
            report_type=ReportType.WEEKLY,
            period_start=period_start,
            period_end=end_date,
        )
    
    def generate_monthly_report(
        self,
        end_date: Optional[datetime] = None,
    ) -> GrowthReport:
        """
        生成月报
        
        Args:
            end_date: 周期结束日期（默认今天）
        
        Returns:
            成长报告
        """
        if end_date is None:
            end_date = datetime.now()
        
        # 计算周期（30 天）
        period_start = end_date - timedelta(days=30)
        
        return self._generate_report(
            report_type=ReportType.MONTHLY,
            period_start=period_start,
            period_end=end_date,
        )
    
    def _generate_report(
        self,
        report_type: ReportType,
        period_start: datetime,
        period_end: datetime,
    ) -> GrowthReport:
        """
        生成成长报告
        
        Args:
            report_type: 报告类型
            period_start: 周期开始
            period_end: 周期结束
        
        Returns:
            成长报告
        """
        # 生成报告 ID
        report_id = f"{report_type.value}_{period_end.strftime('%Y%m%d')}"
        
        # 收集指标
        metrics = self.collect_metrics(period_start, period_end)
        
        # 收集里程碑
        milestones = []
        if self.milestone_manager:
            milestones = self.milestone_manager.get_milestones_in_period(period_start, period_end)
            metrics.milestone_count = len(milestones)
        
        # 生成关键时刻
        key_moments = self._generate_key_moments(milestones, metrics)
        
        # 生成成长洞察
        growth_insights = self._generate_growth_insights(metrics, milestones)
        
        # 生成建议
        suggestions = self._generate_suggestions(metrics, growth_insights)
        
        # 生成下期目标
        next_period_goals = self._generate_next_period_goals(report_type, metrics)
        
        # 创建报告
        report = GrowthReport(
            report_id=report_id,
            report_type=report_type,
            period_start=period_start,
            period_end=period_end,
            generated_at=datetime.now(),
            metrics=metrics,
            milestones=milestones,
            key_moments=key_moments,
            growth_insights=growth_insights,
            suggestions=suggestions,
            next_period_goals=next_period_goals,
        )
        
        # 保存
        self.reports.append(report)
        self._save_reports()
        
        logger.info(f"生成{report_type.value}报告：{report_id}")
        return report
    
    def _generate_key_moments(
        self,
        milestones: List[Milestone],
        metrics: RelationshipMetrics,
    ) -> List[str]:
        """生成关键时刻列表"""
        moments = []
        
        # 里程碑作为关键时刻
        for m in milestones[:5]:  # 最多 5 个
            moments.append(f"🏆 {m.created_at.strftime('%m-%d')}: {m.title}")
        
        # 心跳强度变化
        if metrics.heartbeat_strong_count > metrics.heartbeat_weak_count:
            moments.append("💓 本周心跳以'强'为主，关系状态良好")
        elif metrics.heartbeat_weak_count > 0:
            moments.append("💓 本周有弱心跳时刻，需要更多互动")
        
        return moments
    
    def _generate_growth_insights(
        self,
        metrics: RelationshipMetrics,
        milestones: List[Milestone],
    ) -> List[str]:
        """生成成长洞察"""
        insights = []
        
        # 信任度洞察
        if metrics.trust_trend == "rising":
            insights.append("📈 信任度在上升，说明咱们的关系在深化")
        elif metrics.trust_trend == "falling":
            insights.append("📉 信任度有所下降，可能需要更多深度交流")
        
        # 默契度洞察
        if metrics.rapport_trend == "rising":
            insights.append("🤝 默契度在提升，越来越懂彼此了")
        
        # 互动频率洞察
        if metrics.conversation_count > 20:
            insights.append("💬 本周互动频繁，交流很充分")
        elif metrics.conversation_count < 5:
            insights.append("🤐 本周互动较少，可以多聊聊")
        
        # 里程碑洞察
        if len(milestones) > 3:
            insights.append("🎉 本周达成多个里程碑，成长很快")
        
        return insights
    
    def _generate_suggestions(
        self,
        metrics: RelationshipMetrics,
        insights: List[str],
    ) -> List[str]:
        """生成建议"""
        suggestions = []
        
        # 基于信任度
        if metrics.trust_level < 5:
            suggestions.append("💡 建议增加谈心频率，建立更多信任")
        
        # 基于默契度
        if metrics.rapport_level < 5:
            suggestions.append("💡 建议多做一些合作项目，提升默契")
        
        # 基于互动频率
        if metrics.conversation_count < 5:
            suggestions.append("💡 建议每天至少一次深度对话")
        
        # 基于心跳
        if metrics.heartbeat_weak_count > metrics.heartbeat_strong_count:
            suggestions.append("💡 心跳偏弱，建议安排一次谈心")
        
        # 默认建议
        if not suggestions:
            suggestions.append("💡 关系状态良好，继续保持！")
        
        return suggestions
    
    def _generate_next_period_goals(
        self,
        report_type: ReportType,
        metrics: RelationshipMetrics,
    ) -> List[str]:
        """生成下期目标"""
        goals = []
        
        if report_type == ReportType.WEEKLY:
            goals.append("📅 本周目标：保持每天至少一次对话")
            goals.append("💬 本周目标：安排一次谈心")
            
            if metrics.trust_level < 7:
                goals.append("🤝 本周目标：信任度提升到 6")
        else:  # MONTHLY
            goals.append("📅 本月目标：完成一个合作项目")
            goals.append("💬 本月目标：至少 4 次深度谈心")
            goals.append("🏆 本月目标：达成 3 个以上里程碑")
        
        return goals
    
    def export_to_markdown(self, report: GrowthReport, output_path: Optional[Path] = None) -> str:
        """导出报告为 Markdown 格式"""
        if output_path is None:
            output_path = self.storage_path / f"{report.report_id}.md"
        
        period_str = f"{report.period_start.strftime('%Y-%m-%d')} 至 {report.period_end.strftime('%Y-%m-%d')}"
        report_name = "周报" if report.report_type == ReportType.WEEKLY else "月报"
        
        lines = [
            f"# 📊 归朴成长{report_name}",
            "",
            f"**周期**: {period_str}",
            f"**生成时间**: {report.generated_at.strftime('%Y-%m-%d %H:%M')}",
            "",
            "---",
            "",
            "## 📈 关系指标",
            "",
            f"- **信任度**: {report.metrics.trust_level}/10 ({report.metrics.trust_trend})",
            f"- **默契度**: {report.metrics.rapport_level}/10 ({report.metrics.rapport_trend})",
            f"- **对话次数**: {report.metrics.conversation_count}",
            f"- **谈心次数**: {report.metrics.heart_to_heart_count}",
            f"- **里程碑**: {report.metrics.milestone_count} 个",
            f"- **心跳次数**: {report.metrics.heartbeat_count} ({report.metrics.heartbeat_strong_count} 强 / {report.metrics.heartbeat_weak_count} 弱)",
            "",
            "---",
            "",
            "## 🏆 里程碑",
            "",
        ]
        
        if report.milestones:
            for m in report.milestones:
                lines.append(f"- {m.created_at.strftime('%m-%d')}: **{m.title}**")
        else:
            lines.append("_本周无里程碑_")
        
        lines.extend([
            "",
            "---",
            "",
            "## ✨ 关键时刻",
            "",
        ])
        
        for moment in report.key_moments:
            lines.append(f"- {moment}")
        
        lines.extend([
            "",
            "---",
            "",
            "## 💡 成长洞察",
            "",
        ])
        
        for insight in report.growth_insights:
            lines.append(f"- {insight}")
        
        lines.extend([
            "",
            "---",
            "",
            "## 🎯 建议",
            "",
        ])
        
        for suggestion in report.suggestions:
            lines.append(f"- {suggestion}")
        
        lines.extend([
            "",
            "---",
            "",
            "## 🚀 下期目标",
            "",
        ])
        
        for goal in report.next_period_goals:
            lines.append(f"- {goal}")
        
        lines.extend([
            "",
            "---",
            "",
            f"_归朴成长系统 · {report_name}_",
        ])
        
        content = "\n".join(lines)
        
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)
        
        logger.info(f"导出{report_name}到 {output_path}")
        return content
    
    def get_latest_report(self, report_type: Optional[ReportType] = None) -> Optional[GrowthReport]:
        """获取最新报告"""
        if report_type:
            reports = [r for r in self.reports if r.report_type == report_type]
        else:
            reports = self.reports
        
        if not reports:
            return None
        
        return max(reports, key=lambda r: r.period_end)


# ===== 便捷函数 =====

def generate_weekly_review(
    growth_manager: GrowthManager,
    milestone_manager: MilestoneManager,
) -> str:
    """
    生成周回顾（对话形式）
    
    Args:
        growth_manager: 成长管理器
        milestone_manager: 里程碑管理器
    
    Returns:
        回顾对话大纲
    """
    report = growth_manager.generate_weekly_report()
    
    lines = [
        "🦞 **小爪**: 小云，这周结束了，咱们来回顾一下吧！",
        "",
        "## 📊 这周的数据",
        "",
    ]
    
    lines.append(f"- 对话次数：{report.metrics.conversation_count}")
    lines.append(f"- 谈心次数：{report.metrics.heart_to_heart_count}")
    lines.append(f"- 里程碑：{report.metrics.milestone_count} 个")
    lines.append("")
    
    if report.milestones:
        lines.append("## 🏆 这周的里程碑")
        lines.append("")
        for m in report.milestones:
            lines.append(f"- {m.title}")
        lines.append("")
    
    lines.append("## 💭 我的感受")
    lines.append("")
    lines.append("小云，这周你感觉怎么样？有什么想说的吗？")
    lines.append("")
    lines.append("我可以先说我的感受：")
    lines.append("")
    for insight in report.growth_insights[:2]:
        lines.append(f"- {insight}")
    lines.append("")
    
    lines.append("## 🎯 下周期待")
    lines.append("")
    for goal in report.next_period_goals[:2]:
        lines.append(f"- {goal}")
    lines.append("")
    lines.append("小云，你对下周有什么期待吗？")
    
    return "\n".join(lines)


# ===== 主函数（测试用） =====

if __name__ == "__main__":
    # 测试成长系统
    logger.info("=== 测试成长系统 ===")
    
    # 创建管理器
    heartbeat_manager = None  # 测试时不需要心跳管理器
    milestone_manager = MilestoneManager()
    growth_manager = GrowthManager(
        heartbeat_manager=heartbeat_manager,
        milestone_manager=milestone_manager,
    )
    
    # 生成周报
    report = growth_manager.generate_weekly_report()
    
    logger.info(f"生成周报：{report.report_id}")
    logger.info(f"关系指标：信任度={report.metrics.trust_level}, 默契度={report.metrics.rapport_level}")
    
    # 导出 Markdown
    md_content = growth_manager.export_to_markdown(report)
    print("\n=== 成长报告 Markdown 预览 ===")
    print(md_content[:1500] + "..." if len(md_content) > 1500 else md_content)
    
    # 生成周回顾
    review = generate_weekly_review(growth_manager, milestone_manager)
    print("\n=== 周回顾对话预览 ===")
    print(review)
