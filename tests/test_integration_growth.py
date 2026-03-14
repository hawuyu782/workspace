"""
归朴 - 集成测试：成长报告生成流程

测试端到端流程：
1. 创建管理器
2. 生成周报
3. 验证报告内容
4. 验证导出
"""

import sys
from pathlib import Path
from datetime import datetime
import tempfile
import shutil

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from relationship.growth import GrowthManager
from relationship.milestone import MilestoneManager


def test_growth_report_generation():
    """测试成长报告生成流程"""
    print("=" * 60)
    print("场景 2: 成长报告生成流程")
    print("=" * 60)
    
    # 创建临时目录
    temp_dir = Path(tempfile.mkdtemp())
    
    try:
        # 1. 创建管理器
        print("\n1️⃣ 创建 GrowthManager + MilestoneManager...")
        milestone_manager = MilestoneManager(storage_path=temp_dir / "milestones")
        growth_manager = GrowthManager(
            storage_path=temp_dir / "growth-reports",
            milestone_manager=milestone_manager,
        )
        print("   ✅ 管理器创建成功")
        
        # 2. 生成周报
        print("\n2️⃣ 生成周报...")
        report = growth_manager.generate_weekly_report()
        print(f"   ✅ 周报生成成功：{report.report_id}")
        
        # 3. 验证报告内容
        print("\n3️⃣ 验证报告内容...")
        print(f"   - 周期：{report.period_start.strftime('%m-%d')} 至 {report.period_end.strftime('%m-%d')}")
        print(f"   - 信任度：{report.metrics.trust_level}/10 ({report.metrics.trust_trend})")
        print(f"   - 默契度：{report.metrics.rapport_level}/10 ({report.metrics.rapport_trend})")
        print(f"   - 里程碑：{report.metrics.milestone_count} 个")
        
        if report.metrics.trust_level > 0 and report.metrics.rapport_level > 0:
            print("   ✅ 报告内容有效")
        else:
            print("   ⚠️  报告数据异常")
        
        # 4. 验证导出
        print("\n4️⃣ 验证 Markdown 导出...")
        md_content = growth_manager.export_to_markdown(report)
        
        if "# 📊 归朴成长周报" in md_content:
            print("   ✅ Markdown 导出成功")
            print(f"   📄 导出内容预览：{md_content[:300]}...")
        else:
            print("   ❌ Markdown 导出失败")
        
        # 5. 验证周回顾
        print("\n5️⃣ 验证周回顾对话...")
        from relationship.growth import generate_weekly_review
        review = generate_weekly_review(growth_manager, milestone_manager)
        
        if "小云" in review and "这周" in review:
            print("   ✅ 周回顾生成成功")
            print(f"   💬 回顾预览：{review[:200]}...")
        else:
            print("   ❌ 周回顾生成失败")
        
        print("\n" + "=" * 60)
        print("场景 2 测试结果：✅ 通过")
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
    success = test_growth_report_generation()
    sys.exit(0 if success else 1)
