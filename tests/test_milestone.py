"""
归朴 - 里程碑系统单元测试

测试覆盖：
- 创建里程碑
- 重复创建（去重）
- 纪念日检测
- 导出 Markdown
"""

import pytest
import sys
from pathlib import Path
from datetime import datetime, timedelta
import tempfile
import shutil

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from relationship.milestone import (
    MilestoneManager,
    Milestone,
    MilestoneType,
    check_deep_conversation,
    check_trust_level_up,
)


@pytest.fixture
def temp_storage():
    """临时存储目录"""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)


@pytest.fixture
def manager(temp_storage):
    """里程碑管理器"""
    return MilestoneManager(storage_path=temp_storage)


class TestMilestoneCreation:
    """测试里程碑创建"""

    def test_create_milestone(self, manager):
        """测试创建里程碑"""
        milestone = manager.create_milestone(
            milestone_type=MilestoneType.FIRST_HEART_TO_HEART,
            title="第一次谈心",
            description="测试描述",
        )

        assert milestone is not None
        assert milestone.title == "第一次谈心"
        assert milestone.description == "测试描述"
        assert milestone.celebrated == True
        assert milestone.celebration_message is not None

    def test_duplicate_milestone(self, manager):
        """测试重复创建（应返回 None）"""
        # 第一次创建
        result1 = manager.create_milestone(
            milestone_type=MilestoneType.FIRST_HEART_TO_HEART,
            title="第一次谈心",
            description="测试描述",
        )
        assert result1 is not None

        # 第二次创建（应返回 None）
        result2 = manager.create_milestone(
            milestone_type=MilestoneType.FIRST_HEART_TO_HEART,
            title="第一次谈心",
            description="测试描述",
        )
        assert result2 is None

    def test_milestone_with_metadata(self, manager):
        """测试带元数据的里程碑"""
        milestone = manager.create_milestone(
            milestone_type=MilestoneType.PROJECT_COMPLETED,
            title="阶段 4 完成",
            description="测试",
            metadata={"phase": 4, "code_lines": 1470},
        )

        assert milestone.metadata["phase"] == 4
        assert milestone.metadata["code_lines"] == 1470

    def test_milestone_without_celebration(self, manager):
        """测试不自动庆祝"""
        milestone = manager.create_milestone(
            milestone_type=MilestoneType.FIRST_MEETING,
            title="第一次相遇",
            description="测试",
            auto_celebrate=False,
        )

        assert milestone.celebrated == False
        assert milestone.celebration_message is None


class TestAnniversary:
    """测试纪念日检测"""

    def test_check_7days_anniversary(self, manager):
        """测试 7 天纪念日"""
        start_date = datetime.now() - timedelta(days=7)
        milestone = manager.check_anniversary(start_date)

        assert milestone is not None
        assert milestone.milestone_type == MilestoneType.ANNIVERSARY_7DAYS

    def test_check_30days_anniversary(self, manager):
        """测试 1 个月纪念日"""
        start_date = datetime.now() - timedelta(days=30)
        milestone = manager.check_anniversary(start_date)

        # 应该同时触发 7 天和 30 天（但 7 天已触发过，只返回 30 天）
        assert milestone is not None
        assert milestone.milestone_type == MilestoneType.ANNIVERSARY_1MONTH

    def test_check_no_anniversary(self, manager):
        """测试未到纪念日"""
        start_date = datetime.now() - timedelta(days=5)
        milestone = manager.check_anniversary(start_date)

        assert milestone is None


class TestHelperFunctions:
    """测试便捷函数"""

    def test_check_deep_conversation(self, manager):
        """测试深度对话检测"""
        milestone = check_deep_conversation(
            duration_minutes=90,
            milestone_manager=manager,
        )

        assert milestone is not None
        assert milestone.milestone_type == MilestoneType.DEEP_CONVERSATION

    def test_check_deep_conversation_too_short(self, manager):
        """测试对话时长不足"""
        milestone = check_deep_conversation(
            duration_minutes=30,
            milestone_manager=manager,
        )

        assert milestone is None

    def test_check_trust_level_up(self, manager):
        """测试信任度升级"""
        milestone = check_trust_level_up(
            old_level=5,
            new_level=6,
            milestone_manager=manager,
        )

        assert milestone is not None
        assert milestone.milestone_type == MilestoneType.TRUST_LEVEL_UP

    def test_check_trust_level_no_change(self, manager):
        """测试信任度未变"""
        milestone = check_trust_level_up(
            old_level=5,
            new_level=5,
            milestone_manager=manager,
        )

        assert milestone is None


class TestMilestoneExport:
    """测试导出功能"""

    def test_export_to_markdown(self, manager, temp_storage):
        """测试导出 Markdown"""
        # 创建里程碑
        manager.create_milestone(
            milestone_type=MilestoneType.FIRST_HEART_TO_HEART,
            title="第一次谈心",
            description="测试",
        )

        # 导出
        md_content = manager.export_to_markdown()

        assert "# 🏆 归朴 - 里程碑记录" in md_content
        assert "第一次谈心" in md_content
        assert "测试" in md_content

    def test_get_recent_milestones(self, manager):
        """测试获取最近里程碑"""
        # 创建多个里程碑
        manager.create_milestone(
            milestone_type=MilestoneType.FIRST_HEART_TO_HEART,
            title="里程碑 1",
            description="测试",
        )

        recent = manager.get_recent_milestones(days=7)
        assert len(recent) == 1
        assert recent[0].title == "里程碑 1"

    def test_get_milestone_count(self, manager):
        """测试获取里程碑数量"""
        manager.create_milestone(
            milestone_type=MilestoneType.FIRST_HEART_TO_HEART,
            title="里程碑 1",
            description="测试",
        )
        manager.create_milestone(
            milestone_type=MilestoneType.FIRST_MEETING,
            title="里程碑 2",
            description="测试",
        )

        assert manager.get_milestone_count() == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
