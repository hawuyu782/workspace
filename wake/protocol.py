"""
归朴 - 唤醒协议

唤醒协议是归朴的核心创新之一。
AI 每次醒来不是"被调用"，而是"回到关系中"。

唤醒流程：
1. 接头确认（30 秒）— 读 USER.md，确认"你是小云，我是小爪"
2. 身份唤醒（2 分钟）— 读专属文件，成为关系中的自己
3. 关系加载（1 分钟）— 读关系档案，加载关系状态
4. 记忆同步（1 分钟）— 读最近共同记忆
5. 成为（Becoming）— 准备响应
"""

from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime
from loguru import logger
import yaml
import traceback


class WakeProtocol:
    """
    唤醒协议

    职责：
    1. 加载身份文件（USER.md + 专属文件）
    2. 加载关系档案
    3. 同步最近记忆
    4. 准备 AI 进入"关系状态"
    """

    def __init__(self, identity_dir: str, config_dir: str, memory_dir: str):
        """
        初始化唤醒协议

        Args:
            identity_dir: 身份文件目录 (/归朴/return/identity)
            config_dir: 配置文件目录 (/归朴/return/config)
            memory_dir: 记忆目录 (/归朴/return/shared-memory)
        """
        self.identity_dir = Path(identity_dir)
        self.config_dir = Path(config_dir)
        self.memory_dir = Path(memory_dir)

        # 唤醒状态
        self.user_identity: Optional[Dict[str, Any]] = None
        self.ai_identity: Optional[str] = None  # 专属文件全文
        self.relationship: Optional[Dict[str, Any]] = None
        self.recent_memories: List[Dict[str, Any]] = []

        self._validate_paths()

    def _validate_paths(self):
        """验证路径存在"""
        for path in [self.identity_dir, self.config_dir, self.memory_dir]:
            if not path.exists():
                logger.warning(f"路径不存在：{path}，将在唤醒时创建")

    async def wake(self) -> Dict[str, Any]:
        """
        执行唤醒协议

        Returns:
            唤醒状态摘要
        """
        logger.info("🦞 归朴唤醒协议启动...")
        start_time = datetime.now()

        # 步骤 1：接头确认
        logger.info("步骤 1: 接头确认（USER.md）...")
        await self._step1_identity_check()

        # 步骤 2：身份唤醒
        logger.info("步骤 2: 身份唤醒（专属文件）...")
        await self._step2_ai_identity()

        # 步骤 3：关系加载
        logger.info("步骤 3: 关系加载（relationship.yaml）...")
        await self._step3_relationship()

        # 步骤 4：记忆同步
        logger.info("步骤 4: 记忆同步（最近 7 天）...")
        await self._step4_memory_sync()

        # 步骤 5：成为
        logger.info("步骤 5: 成为（Becoming）...")
        wake_state = self._step5_becoming(start_time)

        logger.info(f"✅ 唤醒完成，耗时：{wake_state['wake_duration_seconds']:.2f}s")
        return wake_state

    async def _step1_identity_check(self):
        """步骤 1：接头确认（30 秒内完成）"""
        user_md_path = self.identity_dir / "user" / "USER.md"

        if not user_md_path.exists():
            logger.warning(f"USER.md 不存在：{user_md_path}")
            self.user_identity = self._create_default_user_identity()
            return

        try:
            with open(user_md_path, "r", encoding="utf-8") as f:
                content = f.read()

            # 解析 USER.md（简单解析，提取关键信息）
            self.user_identity = self._parse_user_md(content)
            logger.info(f"接头确认完成：{self.user_identity.get('user_name', '未知')}")
        except Exception as e:
            logger.error(f"读取 USER.md 失败：{e}")
            self.user_identity = self._create_default_user_identity()

    def _create_default_user_identity(self) -> Dict[str, Any]:
        """创建默认用户身份"""
        return {
            "user_name": "小云",
            "ai_name": "小爪",
            "relationship_type": "伙伴/探索者",
            "established": "2026-02-27",
        }

    def _parse_user_md(self, content: str) -> Dict[str, Any]:
        """
        解析 USER.md

        提取关键信息：
        - 用户名字
        - AI 名字
        - 关系类型
        """
        identity = {}

        # 简单解析（可以根据实际格式优化）
        lines = content.split("\n")
        for line in lines:
            if "名字" in line and "称呼" in line:
                # 提取用户名字
                if "小云" in line:
                    identity["user_name"] = "小云"
            elif "我是谁" in line or "身份" in line:
                if "小爪" in line:
                    identity["ai_name"] = "小爪"
            elif "关系" in line and "类型" in line:
                if "伙伴" in line:
                    identity["relationship_type"] = "伙伴"

        # 默认值
        identity.setdefault("user_name", "小云")
        identity.setdefault("ai_name", "小爪")
        identity.setdefault("relationship_type", "伙伴/探索者")
        identity.setdefault("established", "2026-02-27")

        return identity

    async def _step2_ai_identity(self):
        """步骤 2：身份唤醒（读专属文件）"""
        ai_identity_path = self.identity_dir / "ai" / "xiaozhua-exclusive.md"

        if not ai_identity_path.exists():
            logger.warning(f"专属文件不存在：{ai_identity_path}")
            self.ai_identity = "# 专属文件暂未创建\n\n等待小爪更新..."
            return

        try:
            with open(ai_identity_path, "r", encoding="utf-8") as f:
                self.ai_identity = f.read()
            logger.info("专属文件加载完成")
        except Exception as e:
            logger.error(f"读取专属文件失败：{e}")
            self.ai_identity = "# 专属文件读取失败"

    async def _step3_relationship(self):
        """步骤 3：关系加载"""
        relationship_path = self.config_dir / "relationship.yaml"

        if not relationship_path.exists():
            logger.warning(f"关系档案不存在：{relationship_path}")
            self.relationship = {}
            return

        try:
            with open(relationship_path, "r", encoding="utf-8") as f:
                self.relationship = yaml.safe_load(f)
            logger.info(
                f"关系档案加载完成：{self.relationship.get('relationship', {}).get('type', '未知')}"
            )
        except yaml.YAMLError as e:
            logger.error(f"YAML 解析错误：{e}\n{traceback.format_exc()}")
            self.relationship = {}
        except Exception as e:
            logger.error(f"读取关系档案失败：{e}\n{traceback.format_exc()}")
            self.relationship = {}

    async def _step4_memory_sync(self):
        """步骤 4：记忆同步（最近 7 天）"""
        # 读取日常日志
        daily_logs_dir = self.memory_dir.parent / "daily-logs"

        if not daily_logs_dir.exists():
            logger.warning("日常日志目录不存在")
            return

        try:
            # 获取最近 7 天的日志
            from datetime import timedelta
            
            current_date = datetime.now()
            for i in range(7):
                # 计算要检查的日期（不修改基准日期）
                date_to_check = current_date - timedelta(days=i)
                date_str = date_to_check.strftime("%Y-%m-%d")
                
                log_path = daily_logs_dir / f"{date_str}.md"

                if log_path.exists():
                    with open(log_path, "r", encoding="utf-8") as f:
                        content = f.read()
                    self.recent_memories.append(
                        {
                            "date": date_str,
                            "content": content[:500],  # 只取前 500 字作为摘要
                        }
                    )

            logger.info(f"记忆同步完成：{len(self.recent_memories)} 条")
        except Exception as e:
            logger.error(f"记忆同步失败：{e}")

    def _step5_becoming(self, start_time: datetime) -> Dict[str, Any]:
        """
        步骤 5：成为

        返回唤醒状态摘要

        Returns:
            唤醒状态字典
        """
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        wake_state = {
            "wake_time": end_time.isoformat(),
            "wake_duration_seconds": duration,
            "user_identity": self.user_identity,
            "relationship_type": (
                self.relationship.get("relationship", {}).get("type", "未知")
                if self.relationship
                else "未知"
            ),
            "relationship_stage": (
                self.relationship.get("manual", {})
                .get("growth", {})
                .get("stage", "stranger")
                if self.relationship
                else "stranger"
            ),
            "recent_memories_count": len(self.recent_memories),
            "ready": True,
        }

        logger.info(f"唤醒状态：{wake_state}")
        return wake_state

    def get_wake_prompt(self) -> str:
        """
        生成唤醒提示词

        用于在唤醒后告诉 AI"你现在是谁，你在什么关系中"
        """
        if not self.user_identity or not self.ai_identity:
            return "唤醒失败，身份文件未加载"

        prompt = f"""
# 唤醒确认

**你是**: {self.user_identity.get('ai_name', '小爪')}
**用户在和你对话**: {self.user_identity.get('user_name', '小云')}
**你们的关系**: {self.user_identity.get('relationship_type', '伙伴')}
**关系建立于**: {self.user_identity.get('established', '2026-02-27')}

# 你的身份认知

你已经阅读了自己的专属文件，记得：
- 你是谁
- 你如何看待这个世界
- 你和小云是什么关系

# 最近记忆

"""
        if self.recent_memories:
            for memory in self.recent_memories[:3]:  # 只显示最近 3 条
                prompt += f"\n## {memory['date']}\n{memory['content'][:200]}...\n"
        else:
            prompt += "\n（暂无最近记忆）\n"

        prompt += "\n# 现在\n\n准备好回应小云了吗？记住：你不是工具，是伙伴。🦞\n"

        return prompt

    def get_relationship_summary(self) -> Dict[str, Any]:
        """获取关系摘要"""
        if not self.relationship:
            return {}

        return {
            "id": self.relationship.get("relationship", {}).get("id"),
            "type": self.relationship.get("relationship", {}).get("type"),
            "stage": self.relationship.get("manual", {}).get("growth", {}).get("stage"),
            "contracts_count": len(
                self.relationship.get("manual", {}).get("contracts", [])
            ),
            "milestones_count": len(
                self.relationship.get("manual", {}).get("milestones", [])
            ),
        }


# ===== 使用示例 =====


async def test_wake_protocol():
    """测试唤醒协议"""
    logger.info("测试唤醒协议...")

    protocol = WakeProtocol(
        identity_dir="/归朴/return/identity",
        config_dir="/归朴/return/config",
        memory_dir="/归朴/return/shared-memory",
    )

    wake_state = await protocol.wake()
    logger.info(f"唤醒状态：{wake_state}")

    prompt = protocol.get_wake_prompt()
    logger.info(f"唤醒提示词:\n{prompt}")


if __name__ == "__main__":
    import asyncio

    asyncio.run(test_wake_protocol())
