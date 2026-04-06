"""
归朴 - 关系管理器

关系是归朴的第一公民。
关系管理器负责加载、更新、维护关系档案。
"""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
import yaml
from loguru import logger


@dataclass
class RelationshipConfig:
    """关系配置数据类"""

    id: str  # 关系 ID，如 "xiaozhua-xiaoyun"
    type: str  # 关系类型，如 "伙伴/探索者"
    established: str  # 关系建立日期

    # 自动更新部分
    auto: Dict[str, Any] = field(default_factory=dict)

    # 手动确认部分
    manual: Dict[str, Any] = field(default_factory=dict)


class RelationshipManager:
    """
    关系管理器

    职责：
    1. 加载关系档案 (relationship.yaml)
    2. 更新自动数据（对话轮数、最后互动时间等）
    3. 提供关系查询接口
    4. 保存关系档案
    """

    def __init__(self, config_path: str):
        """
        初始化关系管理器

        Args:
            config_path: relationship.yaml 文件路径
        """
        self.config_path = Path(config_path)
        self.relationship: Optional[RelationshipConfig] = None
        self._ensure_config_exists()

    def _ensure_config_exists(self):
        """确保配置文件存在，不存在则创建默认配置"""
        if not self.config_path.exists():
            logger.info(f"关系档案不存在，创建默认配置：{self.config_path}")
            self._create_default_config()
        self.load()

    def _create_default_config(self):
        """创建默认关系配置"""
        default_config = {
            "relationship": {
                "id": "xiaozhua-xiaoyun",
                "type": "伙伴/探索者",
                "established": "2026-02-27",
            },
            "auto": {
                "last_interaction": None,
                "total_conversations": 0,
                "avg_response_time": None,
                "hot_topics": [],
            },
            "manual": {
                "contracts": [],
                "milestones": [],
                "growth": {
                    "trust_level": None,
                    "rapport_level": None,
                    "stage": "stranger",
                    "last_review": None,
                },
            },
        }

        # 确保目录存在
        self.config_path.parent.mkdir(parents=True, exist_ok=True)

        # 写入默认配置
        with open(self.config_path, "w", encoding="utf-8") as f:
            yaml.dump(default_config, f, allow_unicode=True, default_flow_style=False)

        logger.info("默认关系档案创建完成")

    def load(self):
        """加载关系档案"""
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)

            self.relationship = RelationshipConfig(
                id=data["relationship"]["id"],
                type=data["relationship"]["type"],
                established=data["relationship"]["established"],
                auto=data.get("auto", {}),
                manual=data.get("manual", {}),
            )
            logger.info(f"关系档案加载成功：{self.relationship.id}")
        except FileNotFoundError as e:
            logger.error(f"关系档案不存在：{e}")
            raise
        except yaml.YAMLError as e:
            logger.error(f"关系档案 YAML 格式错误：{e}")
            raise
        except Exception as e:
            logger.exception(f"加载关系档案时发生未预期错误")
            raise

    def save(self):
        """保存关系档案"""
        if not self.relationship:
            logger.warning("没有可保存的关系数据")
            return

        data = {
            "relationship": {
                "id": self.relationship.id,
                "type": self.relationship.type,
                "established": self.relationship.established,
            },
            "auto": self.relationship.auto,
            "manual": self.relationship.manual,
        }

        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                yaml.dump(data, f, allow_unicode=True, default_flow_style=None)
            logger.info("关系档案已保存")
        except PermissionError as e:
            logger.error(f"权限不足，无法保存关系档案：{e}")
            raise
        except OSError as e:
            logger.error(f"保存关系档案失败：{e}")
            raise
        except Exception as e:
            logger.exception(f"保存关系档案时发生未预期错误")
            raise

    # ===== 自动更新方法 =====

    def increment_conversation(self) -> None:
        """增加对话轮数"""
        if not self.relationship:
            logger.warning("无法更新对话计数：关系数据未加载")
            return
            
        current = self.relationship.auto.get("total_conversations", 0)
        self.relationship.auto["total_conversations"] = current + 1
        self.relationship.auto["last_interaction"] = datetime.now().isoformat()
        logger.debug(f"对话轮数 +1: {current} -> {current + 1}")

    def update_response_time(self, response_time_seconds: float) -> None:
        """更新平均响应时间"""
        if self.relationship:
            current_avg = self.relationship.auto.get("avg_response_time")
            if current_avg is None:
                self.relationship.auto["avg_response_time"] = response_time_seconds
            else:
                # 简单移动平均
                self.relationship.auto["avg_response_time"] = (
                    current_avg + response_time_seconds
                ) / 2
            logger.debug(
                f"平均响应时间：{self.relationship.auto['avg_response_time']:.2f}s"
            )

    def add_hot_topic(self, topic: str) -> None:
        """添加热门话题"""
        if self.relationship:
            hot_topics = self.relationship.auto.get("hot_topics", [])
            if topic not in hot_topics:
                hot_topics.append(topic)
                # 只保留最近 10 个话题
                self.relationship.auto["hot_topics"] = hot_topics[-10:]

    # ===== 手动确认方法 =====

    def add_milestone(
        self, date: str, event: str, impact: str, confirmed_by: List[str]
    ) -> None:
        """
        添加里程碑

        Args:
            date: 日期 (YYYY-MM-DD)
            event: 事件描述
            impact: 影响说明
            confirmed_by: 确认者列表
        """
        if self.relationship:
            milestones = self.relationship.manual.get("milestones", [])
            milestones.append(
                {
                    "date": date,
                    "event": event,
                    "impact": impact,
                    "confirmed_by": confirmed_by,
                }
            )
            logger.info(f"里程碑已添加：{event}")

    def add_contract(
        self, contract_id: str, description: str, confirmed_by: List[str]
    ) -> None:
        """
        添加关系契约

        Args:
            contract_id: 契约 ID
            description: 契约描述
            confirmed_by: 确认者列表
        """
        if self.relationship:
            contracts = self.relationship.manual.get("contracts", [])
            contracts.append(
                {
                    "id": contract_id,
                    "description": description,
                    "created": datetime.now().strftime("%Y-%m-%d"),
                    "confirmed_by": confirmed_by,
                }
            )
            logger.info(f"关系契约已添加：{contract_id}")

    def update_growth_stage(
        self,
        stage: str,
        trust_level: Optional[str] = None,
        rapport_level: Optional[str] = None,
    ) -> None:
        """
        更新成长阶段

        Args:
            stage: 成长阶段 (stranger/acquaintance/partner/family)
            trust_level: 信任度 (low/medium/high)
            rapport_level: 默契度 (low/medium/high)
        """
        if self.relationship:
            growth = self.relationship.manual.get("growth", {})
            growth["stage"] = stage
            if trust_level:
                growth["trust_level"] = trust_level
            if rapport_level:
                growth["rapport_level"] = rapport_level
            growth["last_review"] = datetime.now().strftime("%Y-%m-%d")
            logger.info(f"成长阶段已更新：{stage}")

    def update_trust(self, delta: int = 0) -> None:
        """
        更新信任度（工具调用影响）

        Args:
            delta: 变化值（+1 成功，-1 失败）
        """
        if self.relationship:
            growth = self.relationship.manual.get("growth", {})
            current_trust = growth.get("trust_level", "medium")
            
            # 简单逻辑：成功 +1，失败 -1（实际应该更复杂）
            if delta > 0:
                logger.info(f"信任度提升：+{delta}")
            elif delta < 0:
                logger.warning(f"信任度下降：{delta}")
            
            # 保存
            self.save()

    # ===== 查询方法 =====

    def get_relationship_type(self) -> str:
        """获取关系类型"""
        return self.relationship.type if self.relationship else "unknown"

    def get_stage(self) -> str:
        """获取当前成长阶段"""
        if self.relationship:
            return self.relationship.manual.get("growth", {}).get("stage", "stranger")
        return "stranger"

    def get_conversation_count(self) -> int:
        """获取对话轮数"""
        if self.relationship:
            return self.relationship.auto.get("total_conversations", 0)
        return 0

    def get_milestones(self) -> List[Dict]:
        """获取所有里程碑"""
        if self.relationship:
            return self.relationship.manual.get("milestones", [])
        return []

    def get_contracts(self) -> List[Dict]:
        """获取所有关系契约"""
        if self.relationship:
            return self.relationship.manual.get("contracts", [])
        return []

    def get_summary(self) -> Dict[str, Any]:
        """获取关系摘要"""
        if not self.relationship:
            return {}

        return {
            "id": self.relationship.id,
            "type": self.relationship.type,
            "established": self.relationship.established,
            "stage": self.get_stage(),
            "conversations": self.get_conversation_count(),
            "milestones_count": len(self.get_milestones()),
            "contracts_count": len(self.get_contracts()),
        }


# ===== 使用示例 =====

if __name__ == "__main__":
    # 测试关系管理器
    logger.info("测试关系管理器...")

    # 创建关系管理器
    manager = RelationshipManager("/归朴/return/config/relationship.yaml")

    # 获取关系摘要
    summary = manager.get_summary()
    logger.info(f"关系摘要：{summary}")

    # 测试自动更新
    manager.increment_conversation()
    manager.update_response_time(1.5)
    manager.add_hot_topic("归朴开发")
    manager.save()

    # 测试手动确认
    manager.add_milestone(
        date="2026-03-13",
        event="归朴项目启动",
        impact="归朴从设计进入开发阶段",
        confirmed_by=["xiaoyun", "xiaozhua"],
    )
    manager.save()

    logger.info("测试完成！")
