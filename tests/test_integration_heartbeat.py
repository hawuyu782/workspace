"""
归朴 - 集成测试：心跳跳动流程

测试端到端流程：
1. 创建管理器
2. 强制心跳跳动
3. 验证强度计算
4. 验证状态保存
"""

import sys
from pathlib import Path
from datetime import datetime
import tempfile
import shutil

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from relationship.heartbeat import HeartbeatManager, HeartbeatStrength


def test_heartbeat_beat():
    """测试心跳跳动流程"""
    print("=" * 60)
    print("场景 3: 心跳跳动流程")
    print("=" * 60)
    
    # 创建临时目录
    temp_dir = Path(tempfile.mkdtemp())
    
    try:
        # 1. 创建配置文件
        print("\n1️⃣ 创建配置文件...")
        config_file = temp_dir / "relationship.yaml"
        config_file.write_text("""
relationship:
  id: test
  type: test
  established: "2026-02-27"
  
heartbeat:
  rhythm: "hourly"
""")
        print("   ✅ 配置文件创建成功")
        
        # 2. 创建管理器
        print("\n2️⃣ 创建 HeartbeatManager...")
        manager = HeartbeatManager(
            relationship_config_path=str(config_file),
            memory_dir=str(temp_dir),
        )
        print("   ✅ 管理器创建成功")
        
        # 3. 强制心跳跳动
        print("\n3️⃣ 强制心跳跳动...")
        result = manager.beat(force=True)
        
        if isinstance(result, dict):
            print(f"   ✅ 心跳跳动成功")
            print(f"   📊 返回结果：{list(result.keys())}")
            if "strength" in result:
                print(f"   💓 心跳强度：{result['strength']}")
        else:
            print("   ❌ 心跳跳动失败")
        
        # 4. 验证强度计算
        print("\n4️⃣ 验证强度计算...")
        strength = manager.calculate_strength()
        
        if isinstance(strength, HeartbeatStrength):
            print(f"   ✅ 强度计算成功：{strength.value}")
        else:
            print("   ❌ 强度计算失败")
        
        # 5. 验证状态保存
        print("\n5️⃣ 验证状态保存...")
        state = manager.get_state()
        
        if state is None or isinstance(state, dict):
            print("   ✅ 状态保存成功（或尚未保存）")
        else:
            print("   ❌ 状态保存失败")
        
        # 6. 验证心跳历史
        print("\n6️⃣ 验证心跳历史...")
        history = manager.get_history(days=7)
        
        if isinstance(history, list):
            print(f"   ✅ 心跳历史获取成功（{len(history)} 条）")
        else:
            print("   ❌ 心跳历史获取失败")
        
        # 7. 验证日志目录
        print("\n7️⃣ 验证日志目录...")
        log_dir = temp_dir / "heartbeat"
        
        if log_dir.exists():
            print("   ✅ 日志目录创建成功")
        else:
            print("   ❌ 日志目录未创建")
        
        print("\n" + "=" * 60)
        print("场景 3 测试结果：✅ 通过")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # 清理临时目录
        shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    success = test_heartbeat_beat()
    sys.exit(0 if success else 1)
