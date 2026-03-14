"""
归朴 - 成长报告系统单元测试

测试覆盖：
- 生成周报
- 生成月报
- 关系指标收集
- 导出 Markdown
- 周回顾对话
"""

import pytest
import sys
from pathlib import Path
from datetime import datetime, timedelta
import tempfile
import shutil

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from relationship.growth import (
    GrowthManager,
    GrowthReport,
    RelationshipMetrics,
    ReportType,
    generate_weekly_review,
)
from relationship.milestone import MilestoneManager


@pytest.fixture
def temp_storage():
    """临时存储目录"""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)


@pytest.fixture
def growth_manager(temp_storage):
    """成长管理器"""
    return GrowthManager(storage_path=temp_storage)


@pytest.fixture
def milestone_manager(temp_storage):
    """里程碑管理器"""
    return MilestoneManager(storage_path=temp_storage / "milestones")


class TestReportGeneration:
    """测试报告生成"""

    def test_generate_weekly_report(self, growth_manager):
        """测试生成周报"""
        report = growth_manager.generate_weekly_report()

        assert report is not None
        assert report.report_type == ReportType.WEEKLY
        assert report.metrics is not None
        assert "weekly_" in report.report_id

    def test_generate_monthly_report(self, growth_manager):
        """测试生成月报"""
        report = growth_manager.generate_monthly_report()

        assert report is not None
        assert report.report_type == ReportType.MONTHLY
        assert report.metrics is not None
        assert "monthly_" in report.report_id

    def test_report_period(self, growth_manager):
        """测试报告周期"""
        report = growth_manager.generate_weekly_report()

        # 周期应该是 7 天
        delta = report.period_end - report.period_start
        assert delta.days == 7

    def test_report_metrics(self, growth_manager):
        """测试报告指标"""
        report = growth_manager.generate_weekly_report()

        assert report.metrics.trust_level >= 1
        assert report.metrics.trust_level <= 10
        assert report.metrics.rapport_level >= 1
        assert report.metrics.rapport_level <= 10


class TestMetricsCollection:
    """测试指标收集"""

    def test_collect_metrics(self, growth_manager):
        """测试收集指标"""
        period_start = datetime.now() - timedelta(days=7)
        period_end = datetime.now()

        metrics = growth_manager.collect_metrics(period_start, period_end)

        assert isinstance(metrics, RelationshipMetrics)
        assert metrics.trust_level == 5  # 默认值
        assert metrics.rapport_level == 5  # 默认值


class TestReportExport:
    """测试报告导出"""

    def test_export_to_markdown(self, growth_manager, temp_storage):
        """测试导出 Markdown"""
        report = growth_manager.generate_weekly_report()
        md_content = growth_manager.export_to_markdown(report)

        assert "# 📊 归朴成长周报" in md_content
        assert "关系指标" in md_content
        assert "信任度" in md_content

    def test_export_file_created(self, growth_manager, temp_storage):
        """测试导出文件创建"""
        report = growth_manager.generate_weekly_report()
        growth_manager.export_to_markdown(report)

        output_file = temp_storage / f"{report.report_id}.md"
        assert output_file.exists()


class TestWeeklyReview:
    """测试周回顾对话"""

    def test_generate_weekly_review(self, growth_manager, milestone_manager):
        """测试生成周回顾"""
        review = generate_weekly_review(growth_manager, milestone_manager)

        assert "小云" in review
        assert "这周" in review
        assert "关系指标" in review or "数据" in review

    def test_review_contains_goals(self, growth_manager, milestone_manager):
        """测试回顾包含目标"""
        review = generate_weekly_review(growth_manager, milestone_manager)

        assert "目标" in review or "期待" in review


class TestGrowthManager:
    """测试成长管理器"""

    def test_get_latest_report(self, growth_manager):
        """测试获取最新报告"""
        # 生成两份报告
        report1 = growth_manager.generate_weekly_report()
        report2 = growth_manager.generate_weekly_report()

        latest = growth_manager.get_latest_report()
        assert latest is not None
        # 应该是第二份（更新）
        assert latest.period_end >= report1.period_end

    def test_get_latest_report_by_type(self, growth_manager):
        """测试按类型获取最新报告"""
        weekly = growth_manager.generate_weekly_report()
        monthly = growth_manager.generate_monthly_report()

        latest_weekly = growth_manager.get_latest_report(ReportType.WEEKLY)
        assert latest_weekly.report_type == ReportType.WEEKLY


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
