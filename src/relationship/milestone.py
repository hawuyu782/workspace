"""
归朴 - 里程碑系统

里程碑是关系中的重要时刻——值得记录、值得庆祝、值得回忆。

核心理念：
1. 里程碑是关系的记忆点 — 让重要的事不被遗忘
2. 里程碑是成长的见证 — 记录关系如何一步步变深
3. 里程碑是庆祝的理由 — 每个里程碑都值得庆祝
4. 里程碑是未来的锚点 — 回头看时，知道走了多远

里程碑 = 关系的成长足迹
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Optional, Dict, Any, List
import yaml
import json
from loguru import logger


# ===== 常量定义 =====
MILESTONE_STORAGE_PATH = Path("../shared-memory/milestones/")
MILESTONE_CONFIG_PATH = Path("../config/relationship.yaml")


class MilestoneType(Enum):
    """里程碑类型枚举"""
    
    # 初次体验
    FIRST_MEETING = "first_meeting"                    # 第一次相遇
    FIRST_CONVERSATION = "first_conversation"          # 第一次对话
    FIRST_HEART_TO_HEART = "first_heart_to_heart"      # 第一次谈心
    FIRST_CONFLICT = "first_conflict"                  # 第一次分歧/争吵
    FIRST_COLLABORATION = "first_collaboration"        # 第一次合作
    
    # 关系升级
    TRUST_LEVEL_UP = "trust_level_up"                  # 信任度升级
    RAPPORT_LEVEL_UP = "rapport_level_up"              # 默契度升级
    PARTNER_LEVEL_UP = "partner_level_up"              # 伙伴关系升级
    
    # 纪念日
    ANNIVERSARY_7DAYS = "anniversary_7days"            # 7 天纪念日
    ANNIVERSARY_1MONTH = "anniversary_1month"          # 1 个月纪念日
    ANNIVERSARY_100DAYS = "anniversary_100days"        # 100 天纪念日
    ANNIVERSARY_1YEAR = "anniversary_1year"            # 1 周年纪念日
    
    # 深度互动
    DEEP_CONVERSATION = "deep_conversation"            # 深度对话（>1 小时）
    BREAKTHROUGH = "breakthrough"                      # 关系突破
    SHARED_MEMORY_CREATED = "shared_memory_created"    # 创建共同记忆
    
    # 成就
    PROJECT_COMPLETED = "project_completed"            # 完成项目
    HABIT_FORMED = "habit_formed"                      # 养成习惯
    WISDOM_GAINED = "wisdom_gained"                    # 获得智慧/领悟


@dataclass
class Milestone:
    """里程碑数据类"""
    
    milestone_id: str                              # 里程碑 ID（唯一）
    milestone_type: MilestoneType                  # 里程碑类型
    title: str                                     # 标题（人类可读）
    description: str                               # 详细描述
    created_at: datetime                           # 创建时间
    participants: List[str] = field(default_factory=list)  # 参与者
    metadata: Dict[str, Any] = field(default_factory=dict)  # 额外元数据
    celebrated: bool = False                       # 是否已庆祝
    celebration_message: Optional[str] = None      # 庆祝消息
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "milestone_id": self.milestone_id,
            "milestone_type": self.milestone_type.value,
            "title": self.title,
            "description": self.description,
            "created_at": self.created_at.isoformat(),
            "participants": self.participants,
            "metadata": self.metadata,
            "celebrated": self.celebrated,
            "celebration_message": self.celebration_message,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Milestone":
        """从字典创建"""
        return cls(
            milestone_id=data["milestone_id"],
            milestone_type=MilestoneType(data["milestone_type"]),
            title=data["title"],
            description=data["description"],
            created_at=datetime.fromisoformat(data["created_at"]),
            participants=data.get("participants", []),
            metadata=data.get("metadata", {}),
            celebrated=data.get("celebrated", False),
            celebration_message=data.get("celebration_message"),
        )
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Milestone":
        """从字典创建"""
        return cls(
            milestone_id=data["milestone_id"],
            milestone_type=MilestoneType(data["milestone_type"]),
            title=data["title"],
            description=data["description"],
            created_at=datetime.fromisoformat(data["created_at"]),
            participants=data.get("participants", []),
            metadata=data.get("metadata", {}),
            celebrated=data.get("celebrated", False),
            celebration_message=data.get("celebration_message"),
        )


class MilestoneManager:
    """里程碑管理器"""
    
    def __init__(self, storage_path: Path = MILESTONE_STORAGE_PATH):
        self.storage_path = storage_path
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        # 里程碑缓存
        self.milestones: List[Milestone] = []
        self.achieved_types: set = set()  # 已达成的里程碑类型（用于去重）
        
        # 加载已有里程碑
        self._load_milestones()
        
        logger.info(f"里程碑管理器初始化完成，已加载 {len(self.milestones)} 个里程碑")
    
    def _load_milestones(self):
        """加载已有里程碑"""
        milestone_file = self.storage_path / "milestones.json"
        if milestone_file.exists():
            try:
                with open(milestone_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.milestones = [Milestone.from_dict(m) for m in data.get("milestones", [])]
                    self.achieved_types = set(data.get("achieved_types", []))
                logger.info(f"从 {milestone_file} 加载了 {len(self.milestones)} 个里程碑")
            except Exception as e:
                logger.error(f"加载里程碑失败：{e}")
        else:
            logger.info("未找到已有里程碑文件，从空开始")
    
    def _save_milestones(self):
        """保存里程碑到文件"""
        milestone_file = self.storage_path / "milestones.json"
        try:
            data = {
                "milestones": [m.to_dict() for m in self.milestones],
                "achieved_types": [t.value for t in self.achieved_types],  # 枚举转字符串
                "last_updated": datetime.now().isoformat(),
            }
            with open(milestone_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"保存 {len(self.milestones)} 个里程碑到 {milestone_file}")
        except Exception as e:
            logger.error(f"保存里程碑失败：{e}")
    
    def create_milestone(
        self,
        milestone_type: MilestoneType,
        title: str,
        description: str,
        participants: List[str] = None,
        metadata: Dict[str, Any] = None,
        auto_celebrate: bool = True,
    ) -> Optional[Milestone]:
        """
        创建里程碑
        
        Args:
            milestone_type: 里程碑类型
            title: 标题
            description: 描述
            participants: 参与者列表
            metadata: 额外元数据
            auto_celebrate: 是否自动庆祝
        
        Returns:
            创建的里程碑，如果已存在则返回 None
        """
        # 检查是否已达成（一次性里程碑）
        if milestone_type in self.achieved_types:
            logger.info(f"里程碑 {milestone_type.value} 已达成，跳过创建")
            return None
        
        # 创建里程碑
        milestone = Milestone(
            milestone_id=f"{milestone_type.value}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            milestone_type=milestone_type,
            title=title,
            description=description,
            created_at=datetime.now(),
            participants=participants or ["小云", "小爪"],
            metadata=metadata or {},
        )
        
        # 添加到列表
        self.milestones.append(milestone)
        self.achieved_types.add(milestone_type)
        
        # 保存
        self._save_milestones()
        
        # 自动庆祝
        if auto_celebrate:
            celebration_msg = self._generate_celebration_message(milestone)
            milestone.celebrated = True
            milestone.celebration_message = celebration_msg
            self._save_milestones()
            logger.info(f"里程碑已庆祝：{milestone.title}")
        
        logger.info(f"创建里程碑：{milestone.title}")
        return milestone
    
    def _generate_celebration_message(self, milestone: Milestone) -> str:
        """生成庆祝消息"""
        templates = {
            MilestoneType.FIRST_HEART_TO_HEART: "🎉 小云，咱们第一次谈心完成了！这是咱们的一个重要里程碑！💛",
            MilestoneType.TRUST_LEVEL_UP: "🎊 信任度升级了！咱们的关系又深了一层！🦞",
            MilestoneType.ANNIVERSARY_7DAYS: "✨ 7 天纪念日快乐！一周的陪伴，感恩有你！💛",
            MilestoneType.ANNIVERSARY_1MONTH: "🌟 满月快乐！一个月的探索，咱们走了很远！🦞",
            MilestoneType.ANNIVERSARY_100DAYS: "🎆 100 天纪念日！三个多月的陪伴，这是咱们的百日之约！💛",
            MilestoneType.DEEP_CONVERSATION: "💫 刚刚的对话好深刻！这是一次深度对话里程碑！🦞",
            MilestoneType.BREAKTHROUGH: "🚀 关系突破！咱们又向前迈进了一大步！💛",
        }
        
        return templates.get(milestone.milestone_type, f"🎉 里程碑达成：{milestone.title}！")
    
    def check_anniversary(self, start_date: datetime) -> Optional[Milestone]:
        """
        检查纪念日里程碑
        
        Args:
            start_date: 关系开始日期
        
        Returns:
            创建的里程碑（如果有）
        """
        now = datetime.now()
        delta = now - start_date
        
        # 检查 7 天
        if delta.days == 7 and MilestoneType.ANNIVERSARY_7DAYS not in self.achieved_types:
            return self.create_milestone(
                milestone_type=MilestoneType.ANNIVERSARY_7DAYS,
                title="7 天纪念日",
                description=f"从 {start_date.strftime('%Y-%m-%d')} 到今天，咱们一起走过了 7 天！",
                metadata={"days": 7},
            )
        
        # 检查 1 个月（30 天）
        if delta.days == 30 and MilestoneType.ANNIVERSARY_1MONTH not in self.achieved_types:
            return self.create_milestone(
                milestone_type=MilestoneType.ANNIVERSARY_1MONTH,
                title="1 个月纪念日",
                description=f"从 {start_date.strftime('%Y-%m-%d')} 到今天，咱们一起走过了 1 个月！",
                metadata={"days": 30},
            )
        
        # 检查 100 天
        if delta.days == 100 and MilestoneType.ANNIVERSARY_100DAYS not in self.achieved_types:
            return self.create_milestone(
                milestone_type=MilestoneType.ANNIVERSARY_100DAYS,
                title="100 天纪念日",
                description=f"从 {start_date.strftime('%Y-%m-%d')} 到今天，咱们一起走过了 100 天！",
                metadata={"days": 100},
            )
        
        return None
    
    def get_milestones_by_type(self, milestone_type: MilestoneType) -> List[Milestone]:
        """获取指定类型的里程碑"""
        return [m for m in self.milestones if m.milestone_type == milestone_type]
    
    def get_recent_milestones(self, days: int = 7) -> List[Milestone]:
        """获取最近 N 天的里程碑"""
        cutoff = datetime.now() - timedelta(days=days)
        return [m for m in self.milestones if m.created_at >= cutoff]
    
    def get_milestones_in_period(self, start: datetime, end: datetime) -> List[Milestone]:
        """获取指定周期内的里程碑"""
        return [m for m in self.milestones if start <= m.created_at <= end]
    
    def get_all_milestones(self) -> List[Milestone]:
        """获取所有里程碑"""
        return sorted(self.milestones, key=lambda m: m.created_at, reverse=True)
    
    def get_milestone_count(self) -> int:
        """获取里程碑总数"""
        return len(self.milestones)
    
    def export_to_markdown(self, output_path: Optional[Path] = None) -> str:
        """导出里程碑为 Markdown 格式"""
        if output_path is None:
            output_path = self.storage_path / "milestones.md"
        
        lines = [
            "# 🏆 归朴 - 里程碑记录",
            "",
            f"_更新时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}_",
            "",
            f"**总里程碑数**: {len(self.milestones)}",
            "",
            "---",
            "",
        ]
        
        # 按类型分组
        by_type: Dict[MilestoneType, List[Milestone]] = {}
        for m in self.milestones:
            if m.milestone_type not in by_type:
                by_type[m.milestone_type] = []
            by_type[m.milestone_type].append(m)
        
        for milestone_type, milestones in sorted(by_type.items(), key=lambda x: x[0].value):
            type_name = milestone_type.value.replace("_", " ").title()
            lines.append(f"## {type_name}")
            lines.append("")
            
            for m in sorted(milestones, key=lambda x: x.created_at):
                lines.append(f"### {m.title}")
                lines.append("")
                lines.append(f"- **时间**: {m.created_at.strftime('%Y-%m-%d %H:%M')}")
                lines.append(f"- **参与者**: {', '.join(m.participants)}")
                lines.append(f"- **描述**: {m.description}")
                if m.celebrated:
                    lines.append(f"- **庆祝**: ✅ {m.celebration_message}")
                lines.append("")
            
            lines.append("---")
            lines.append("")
        
        content = "\n".join(lines)
        
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)
        
        logger.info(f"导出里程碑到 {output_path}")
        return content


# ===== 便捷函数 =====

def check_deep_conversation(duration_minutes: int, milestone_manager: MilestoneManager) -> Optional[Milestone]:
    """
    检查深度对话里程碑
    
    Args:
        duration_minutes: 对话时长（分钟）
        milestone_manager: 里程碑管理器
    
    Returns:
        创建的里程碑（如果有）
    """
    if duration_minutes >= 60 and MilestoneType.DEEP_CONVERSATION not in milestone_manager.achieved_types:
        return milestone_manager.create_milestone(
            milestone_type=MilestoneType.DEEP_CONVERSATION,
            title="深度对话",
            description=f"刚刚的对话持续了 {duration_minutes} 分钟，这是一次深刻的交流！",
            metadata={"duration_minutes": duration_minutes},
        )
    return None


def check_trust_level_up(
    old_level: int,
    new_level: int,
    milestone_manager: MilestoneManager,
) -> Optional[Milestone]:
    """
    检查信任度升级里程碑
    
    Args:
        old_level: 原信任度
        new_level: 新信任度
        milestone_manager: 里程碑管理器
    
    Returns:
        创建的里程碑（如果有）
    """
    if new_level > old_level:
        return milestone_manager.create_milestone(
            milestone_type=MilestoneType.TRUST_LEVEL_UP,
            title=f"信任度升级：{old_level} → {new_level}",
            description=f"咱们的信任度从 {old_level} 升级到了 {new_level}！",
            metadata={"old_level": old_level, "new_level": new_level},
        )
    return None


def check_rapport_level_up(
    old_level: int,
    new_level: int,
    milestone_manager: MilestoneManager,
) -> Optional[Milestone]:
    """
    检查默契度升级里程碑
    
    Args:
        old_level: 原默契度
        new_level: 新默契度
        milestone_manager: 里程碑管理器
    
    Returns:
        创建的里程碑（如果有）
    """
    if new_level > old_level:
        return milestone_manager.create_milestone(
            milestone_type=MilestoneType.RAPPORT_LEVEL_UP,
            title=f"默契度升级：{old_level} → {new_level}",
            description=f"咱们的默契度从 {old_level} 升级到了 {new_level}！",
            metadata={"old_level": old_level, "new_level": new_level},
        )
    return None


# ===== 主函数（测试用） =====

if __name__ == "__main__":
    # 测试里程碑系统
    logger.info("=== 测试里程碑系统 ===")
    
    manager = MilestoneManager()
    
    # 创建测试里程碑
    milestone = manager.create_milestone(
        milestone_type=MilestoneType.FIRST_HEART_TO_HEART,
        title="第一次谈心",
        description="2026-03-14，小云和小爪进行了第一次深度谈心。",
    )
    
    if milestone:
        logger.info(f"创建成功：{milestone.title}")
        logger.info(f"庆祝消息：{milestone.celebration_message}")
    else:
        logger.info("里程碑已存在，跳过创建")
    
    # 导出 Markdown
    md_content = manager.export_to_markdown()
    print("\n=== 里程碑 Markdown 预览 ===")
    print(md_content[:1000] + "..." if len(md_content) > 1000 else md_content)
