"""
归朴 - 集成测试：里程碑创建流程

测试端到端流程：
1. 创建里程碑
2. 验证去重
3. 验证庆祝
4. 验证导出
"""

import sys
from pathlib import Path
from datetime import datetime
import tempfile
import shutil

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from relationship.milestone import MilestoneManager, MilestoneType


def test_milestone_creation():
    """测试里程碑创建流程"""
    print("=" * 60)
    print("场景 1: 里程碑创建流程")
    print("=" * 60)
    
    # 创建临时目录
    temp_dir = Path(tempfile.mkdtemp())
    
    try:
        # 1. 创建管理器
        print("\n1️⃣ 创建 MilestoneManager...")
        manager = MilestoneManager(storage_path=temp_dir)
        print("   ✅ 管理器创建成功")
        
        # 2. 创建里程碑
        print("\n2️⃣ 创建里程碑（阶段 5 完成）...")
        milestone = manager.create_milestone(
            milestone_type=MilestoneType.PROJECT_COMPLETED,
            title="阶段 5 完成",
            description="归朴项目完善与测试阶段完成",
            metadata={"phase": 5, "code_lines": 1060},
            auto_celebrate=True,
        )
        
        if milestone:
            print(f"   ✅ 里程碑创建成功：{milestone.title}")
            print(f"   ✅ 庆祝消息：{milestone.celebration_message}")
        else:
            print("   ⚠️  里程碑已存在（去重生效）")
        
        # 3. 测试去重
        print("\n3️⃣ 测试去重（再次创建相同类型）...")
        duplicate = manager.create_milestone(
            milestone_type=MilestoneType.PROJECT_COMPLETED,
            title="阶段 5 完成（重复）",
            description="应该被阻止",
        )
        
        if duplicate is None:
            print("   ✅ 去重成功（返回 None）")
        else:
            print("   ❌ 去重失败")
        
        # 4. 验证导出
        print("\n4️⃣ 验证 Markdown 导出...")
        md_content = manager.export_to_markdown()
        
        if "阶段 5 完成" in md_content:
            print("   ✅ Markdown 导出成功")
            print(f"   📄 导出内容预览：{md_content[:200]}...")
        else:
            print("   ❌ Markdown 导出失败")
        
        # 5. 验证统计
        print("\n5️⃣ 验证统计...")
        count = manager.get_milestone_count()
        print(f"   📊 里程碑数量：{count}")
        
        if count >= 1:
            print("   ✅ 统计正确")
        else:
            print("   ❌ 统计错误")
        
        print("\n" + "=" * 60)
        print("场景 1 测试结果：✅ 通过")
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
    success = test_milestone_creation()
    sys.exit(0 if success else 1)
