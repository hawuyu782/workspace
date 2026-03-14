#!/usr/bin/env python3
"""
归朴 - 定时任务脚本

功能：
- 每小时心跳跳动
- 每周日 22:00 生成周报
- 每月最后一天 22:00 生成月报

使用方法：
    python3 schedule_reports.py

部署（cron）：
    crontab -e
    0 * * * * /usr/bin/python3 /归朴/return/scripts/schedule_reports.py >> /归朴/return/logs/schedule.log 2>&1
"""

import sys
from pathlib import Path
from datetime import datetime
import schedule
import time
import logging

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from relationship.heartbeat import HeartbeatManager
from relationship.growth import GrowthManager
from relationship.milestone import MilestoneManager

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# 配置路径
CONFIG_PATH = Path(__file__).parent.parent / "config" / "relationship.yaml"
MEMORY_DIR = Path(__file__).parent.parent / "shared-memory"


def hourly_heartbeat():
    """每小时心跳跳动"""
    try:
        logger.info("❤️ 开始心跳跳动...")
        
        manager = HeartbeatManager(
            relationship_config_path=str(CONFIG_PATH),
            memory_dir=str(MEMORY_DIR),
        )
        
        result = manager.beat()
        
        if result:
            logger.info(f"✅ 心跳完成：强度={result.get('strength', 'unknown')}")
        else:
            logger.info("⏭️ 未到心跳时间，跳过")
        
    except Exception as e:
        logger.error(f"❌ 心跳失败：{e}", exc_info=True)


def weekly_report():
    """每周生成周报"""
    try:
        logger.info("📊 开始生成周报...")
        
        milestone_manager = MilestoneManager(
            storage_path=MEMORY_DIR / "milestones",
        )
        
        growth_manager = GrowthManager(
            storage_path=MEMORY_DIR / "growth-reports",
            milestone_manager=milestone_manager,
        )
        
        report = growth_manager.generate_weekly_report()
        output_path = growth_manager.export_to_markdown(report)
        
        logger.info(f"✅ 周报生成完成：{report.report_id}")
        logger.info(f"   导出到：{output_path}")
        
    except Exception as e:
        logger.error(f"❌ 周报生成失败：{e}", exc_info=True)


def monthly_report():
    """每月生成月报"""
    try:
        logger.info("📈 开始生成月报...")
        
        milestone_manager = MilestoneManager(
            storage_path=MEMORY_DIR / "milestones",
        )
        
        growth_manager = GrowthManager(
            storage_path=MEMORY_DIR / "growth-reports",
            milestone_manager=milestone_manager,
        )
        
        report = growth_manager.generate_monthly_report()
        output_path = growth_manager.export_to_markdown(report)
        
        logger.info(f"✅ 月报生成完成：{report.report_id}")
        logger.info(f"   导出到：{output_path}")
        
    except Exception as e:
        logger.error(f"❌ 月报生成失败：{e}", exc_info=True)


def check_anniversaries():
    """检查纪念日"""
    try:
        logger.info("🎉 检查纪念日...")
        
        # 关系建立日期（需要配置）
        relationship_start = datetime(2026, 2, 27)
        
        milestone_manager = MilestoneManager(
            storage_path=MEMORY_DIR / "milestones",
        )
        
        milestone = milestone_manager.check_anniversary(relationship_start)
        
        if milestone:
            logger.info(f"✅ 发现纪念日：{milestone.title}")
            logger.info(f"   庆祝消息：{milestone.celebration_message}")
        else:
            logger.info("⏭️ 今天没有纪念日")
        
    except Exception as e:
        logger.error(f"❌ 纪念日检查失败：{e}", exc_info=True)


def main():
    """主函数"""
    logger.info("🦞 归朴定时任务启动...")
    logger.info(f"   配置路径：{CONFIG_PATH}")
    logger.info(f"   记忆目录：{MEMORY_DIR}")
    
    # 注册定时任务
    schedule.every().hour.do(hourly_heartbeat)
    schedule.every().sunday.at("22:00").do(weekly_report)
    schedule.every().day.at("23:00").do(check_anniversaries)
    
    # 每月最后一天 22:00（需要特殊处理）
    # 这里简化为每天检查，如果是最后一天则生成月报
    schedule.every().day.at("22:00").do(check_and_generate_monthly)
    
    logger.info("✅ 定时任务注册完成")
    logger.info("   - 每小时：心跳跳动")
    logger.info("   - 每周日 22:00: 生成周报")
    logger.info("   - 每月最后一天 22:00: 生成月报")
    logger.info("   - 每天 23:00: 检查纪念日")
    
    # 运行循环
    while True:
        try:
            schedule.run_pending()
            time.sleep(60)  # 每分钟检查一次
        except KeyboardInterrupt:
            logger.info("👋 定时任务停止")
            break
        except Exception as e:
            logger.error(f"❌ 定时任务错误：{e}", exc_info=True)
            time.sleep(60)


def check_and_generate_monthly():
    """检查并生成月报（如果是每月最后一天）"""
    today = datetime.now()
    # 检查是否是每月最后一天
    if today.day == 28 or today.day == 29 or today.day == 30 or today.day == 31:
        # 简单判断：如果是 28 日之后，且明天是下个月
        next_day = today.replace(day=today.day + 1) if today.day < 31 else today
        if next_day.month != today.month:
            monthly_report()


if __name__ == "__main__":
    main()
