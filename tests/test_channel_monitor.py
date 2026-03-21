"""
归朴 - 通道监控测试

测试通道监控功能
"""

import sys
from pathlib import Path
from datetime import datetime

# 添加路径
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

print("=" * 60)
print("归朴 - 通道监控测试")
print("=" * 60)

# ===== 测试 1：健康状态数据类 =====
print("\n[测试 1] 健康状态数据类...")
try:
    from channel.monitor import ChannelHealth
    
    # 创建健康状态
    health = ChannelHealth(
        channel_name='test_channel',
        status='healthy',
        latency_ms=123.45,
        last_message_time=datetime.now(),
        error_count_1h=2,
        message_count_1h=100
    )
    
    # 测试 to_dict
    health_dict = health.to_dict()
    assert 'channel_name' in health_dict
    assert 'health_score' in health_dict
    assert health_dict['latency_ms'] == 123.45
    print(f"  ✅ 健康状态创建成功")
    print(f"  ✅ 健康分数：{health_dict['health_score']}")
    
    # 测试分数计算
    unhealthy = ChannelHealth(
        channel_name='bad_channel',
        status='unhealthy',
        latency_ms=2000,
        error_count_1h=50,
        message_count_1h=100
    )
    unhealthy_dict = unhealthy.to_dict()
    assert unhealthy_dict['health_score'] < 50
    print(f"  ✅ 不健康通道分数低：{unhealthy_dict['health_score']}")
    
    print("\n✅ 健康状态数据类测试通过！")
    
except Exception as e:
    print(f"\n❌ 健康状态数据类测试失败：{e}")
    import traceback
    traceback.print_exc()

# ===== 测试 2：性能指标数据类 =====
print("\n[测试 2] 性能指标数据类...")
try:
    from channel.monitor import ChannelMetrics
    
    metrics = ChannelMetrics(channel_name='test_channel')
    
    # 记录消息
    metrics.record_message(100)
    metrics.record_message(200)
    metrics.record_message(150)
    
    assert metrics.message_count == 3
    assert metrics.get_avg_latency() == 150.0
    assert metrics.max_latency_ms == 200
    assert metrics.min_latency_ms == 100
    print(f"  ✅ 平均延迟：{metrics.get_avg_latency()}ms")
    print(f"  ✅ 最大延迟：{metrics.max_latency_ms}ms")
    print(f"  ✅ 最小延迟：{metrics.min_latency_ms}ms")
    
    # 记录错误
    metrics.record_error()
    assert metrics.error_count == 1
    assert abs(metrics.get_error_rate() - 0.333) < 0.01  # 1/3 ≈ 0.333
    print(f"  ✅ 错误率：{metrics.get_error_rate() * 100:.1f}%")
    
    print("\n✅ 性能指标数据类测试通过！")
    
except Exception as e:
    print(f"\n❌ 性能指标数据类测试失败：{e}")
    import traceback
    traceback.print_exc()

# ===== 测试 3：通道监控器 =====
print("\n[测试 3] 通道监控器...")
try:
    from channel.monitor import ChannelMonitor, ChannelHealth
    from channel.base import BaseChannel
    from typing import Dict, Any, Optional
    
    # 创建模拟通道
    class MockChannel(BaseChannel):
        def send_text(self, chat_id: str, text: str) -> Optional[str]:
            return "msg_123"
        
        def receive_messages(self, callback) -> None:
            pass
        
        def health_check(self) -> Dict[str, Any]:
            return {
                'status': 'healthy',
                'latency_ms': 50,
                'last_message_time': datetime.now().isoformat()
            }
    
    # 创建监控器
    monitor = ChannelMonitor()
    monitor._channels.clear()  # 清空之前的
    monitor._health_status.clear()
    monitor._metrics.clear()
    
    # 注册通道
    mock_channel = MockChannel({'name': 'mock'})
    monitor.register_channel('mock', mock_channel)
    assert 'mock' in monitor._channels
    print(f"  ✅ 通道注册成功")
    
    # 检查健康
    health = monitor.check_health('mock')
    assert health.channel_name == 'mock'
    assert health.status == 'healthy'
    print(f"  ✅ 健康检查成功：{health.status}")
    
    # 获取指标
    metrics = monitor.get_metrics('mock')
    assert metrics.message_count == 1
    print(f"  ✅ 指标记录成功：{metrics.message_count} 条消息")
    
    # 生成报告
    report = monitor.generate_report()
    assert 'channels' in report
    assert 'summary' in report
    assert report['summary']['total_channels'] == 1
    print(f"  ✅ 监控报告生成成功")
    print(f"     - 总通道数：{report['summary']['total_channels']}")
    print(f"     - 健康通道：{report['summary']['healthy_channels']}")
    print(f"     - 总体状态：{report['summary']['overall_health']}")
    
    # 获取告警
    alerts = monitor.get_alerts()
    assert isinstance(alerts, list)
    print(f"  ✅ 告警列表获取成功：{len(alerts)} 条告警")
    
    print("\n✅ 通道监控器测试通过！")
    
except Exception as e:
    print(f"\n❌ 通道监控器测试失败：{e}")
    import traceback
    traceback.print_exc()

# ===== 测试 4：保存监控报告 =====
print("\n[测试 4] 保存监控报告...")
try:
    from channel.monitor import ChannelMonitor
    
    monitor = ChannelMonitor()
    output_file = monitor.save_report()
    
    assert output_file.exists()
    print(f"  ✅ 监控报告已保存：{output_file}")
    
    # 读取并验证
    import json
    with open(output_file, 'r', encoding='utf-8') as f:
        report = json.load(f)
    
    assert 'timestamp' in report
    assert 'channels' in report
    print(f"  ✅ 报告格式验证通过")
    
    print("\n✅ 保存监控报告测试通过！")
    
except Exception as e:
    print(f"\n❌ 保存监控报告测试失败：{e}")
    import traceback
    traceback.print_exc()

# ===== 总结 =====
print("\n" + "=" * 60)
print("测试完成！")
print("=" * 60)
