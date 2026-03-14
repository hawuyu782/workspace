"""
归朴 - 心跳系统单元测试

测试覆盖：
- 心跳跳动
- 强度评估
- 异常处理
- 心跳日志
"""

import pytest
import sys
from pathlib import Path
from datetime import datetime, timedelta
import tempfile
import shutil

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from relationship.heartbeat import (
    HeartbeatManager,
    HeartbeatStrength,
    HeartbeatRhythm,
    HeartbeatTrend,
)


@pytest.fixture
def temp_storage():
    """临时存储目录"""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)


@pytest.fixture
def heartbeat_manager(temp_storage):
    """心跳管理器"""
    # 创建临时配置文件
    config_file = temp_storage / "relationship.yaml"
    config_file.write_text("""
relationship:
  id: test
  type: test
""")
    return HeartbeatManager(
        relationship_config_path=str(config_file),
        memory_dir=str(temp_storage),
    )


class TestHeartbeatBeat:
    """测试心跳跳动"""

    def test_beat(self, heartbeat_manager):
        """测试心跳跳动"""
        result = heartbeat_manager.beat()

        assert result is not None
        assert "strength" in result
        assert "timestamp" in result

    def test_beat_updates_state(self, heartbeat_manager):
        """测试心跳更新状态"""
        heartbeat_manager.beat()

        assert heartbeat_manager.last_beat is not None
        assert heartbeat_manager.beat_count > 0

    def test_beat_increments_count(self, heartbeat_manager):
        """测试心跳次数递增"""
        initial_count = heartbeat_manager.beat_count
        heartbeat_manager.beat()
        heartbeat_manager.beat()

        assert heartbeat_manager.beat_count == initial_count + 2


class TestStrengthAssessment:
    """测试强度评估"""

    def test_assess_strength_normal(self, heartbeat_manager):
        """测试正常强度"""
        # 模拟最近有互动
        heartbeat_manager.last_interaction = datetime.now()

        strength = heartbeat_manager.assess_strength()
        assert strength in [HeartbeatStrength.NORMAL, HeartbeatStrength.STRONG]

    def test_assess_strength_weak(self, heartbeat_manager):
        """测试弱强度（3 天以上没互动）"""
        # 模拟 4 天没互动
        heartbeat_manager.last_interaction = datetime.now() - timedelta(days=4)

        strength = heartbeat_manager.assess_strength()
        assert strength == HeartbeatStrength.WEAK

    def test_assess_strength_critical(self, heartbeat_manager):
        """测试危急强度（7 天以上没互动）"""
        # 模拟 8 天没互动
        heartbeat_manager.last_interaction = datetime.now() - timedelta(days=8)

        strength = heartbeat_manager.assess_strength()
        assert strength == HeartbeatStrength.CRITICAL


class TestHeartbeatLog:
    """测试心跳日志"""

    def test_log_heartbeat(self, heartbeat_manager, temp_storage):
        """测试记录心跳"""
        heartbeat_manager.beat()

        # 检查日志文件
        log_dir = temp_storage / "heartbeats"
        assert log_dir.exists()

    def test_get_heartbeats_in_period(self, heartbeat_manager):
        """测试获取周期内心跳"""
        # 跳动几次
        heartbeat_manager.beat()
        heartbeat_manager.beat()

        period_start = datetime.now() - timedelta(hours=1)
        period_end = datetime.now()

        heartbeats = heartbeat_manager.get_heartbeats_in_period(period_start, period_end)
        assert len(heartbeats) >= 2


class TestAbnormalHandling:
    """测试异常处理"""

    def test_handle_weak_heartbeat(self, heartbeat_manager):
        """测试处理弱心跳"""
        # 模拟弱心跳
        heartbeat_manager.last_interaction = datetime.now() - timedelta(days=4)
        result = heartbeat_manager.beat()

        # 应该有提醒
        assert result is not None
        # 弱心跳应该触发谈心提醒
        if result["strength"] == "weak":
            assert "action" in result

    def test_handle_critical_heartbeat(self, heartbeat_manager):
        """测试处理危急心跳"""
        # 模拟危急心跳
        heartbeat_manager.last_interaction = datetime.now() - timedelta(days=8)
        result = heartbeat_manager.beat()

        # 危急心跳应该触发修复
        assert result is not None
        if result["strength"] == "critical":
            assert "action" in result


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
