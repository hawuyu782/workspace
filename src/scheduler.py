"""
归朴系统定时任务模块

使用 APScheduler 实现：
- 每月1号 22:00 定时谈心提醒
- 每周日 22:00 生成周报
- 每月最后一天 22:00 生成月报
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, Callable

try:
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger
    APSCHEDULER_AVAILABLE = True
except ImportError:
    APSCHEDULER_AVAILABLE = False
    logging.error("APScheduler 未安装，定时任务不可用。请运行: pip install apscheduler")

logger = logging.getLogger(__name__)


class GuipuScheduler:
    """归朴定时任务调度器"""
    
    def __init__(self, framework=None):
        """
        初始化调度器
        
        Args:
            framework: GuipuFramework 实例
        """
        self.framework = framework
        self.scheduler: Optional[BackgroundScheduler] = None
        self.running = False
        
        if not APSCHEDULER_AVAILABLE:
            logger.error("APScheduler 未安装，定时任务不可用")
            return
        
        self.scheduler = BackgroundScheduler()
        logger.info("定时任务调度器初始化完成")
    
    def set_framework(self, framework):
        """设置框架实例"""
        self.framework = framework
    
    def start(self):
        """启动调度器"""
        if not self.scheduler:
            logger.error("调度器未初始化")
            return
        
        if self.running:
            logger.warning("调度器已在运行")
            return
        
        # 添加定时任务
        self._add_jobs()
        
        # 启动调度器
        self.scheduler.start()
        self.running = True
        logger.info("✅ 定时任务调度器已启动")
    
    def stop(self):
        """停止调度器"""
        if self.scheduler and self.running:
            self.scheduler.shutdown()
            self.running = False
            logger.info("定时任务调度器已停止")
    
    def _add_jobs(self):
        """添加所有定时任务"""
        
        # 1. 每月1号 22:00 定时谈心提醒
        self.scheduler.add_job(
            self._trigger_monthly_talk,
            CronTrigger(day=1, hour=22, minute=0),
            id='monthly_talk',
            name='每月谈心提醒',
            replace_existing=True
        )
        logger.info("📅 添加定时任务：每月1号 22:00 谈心提醒")
        
        # 2. 每周日 22:00 生成周报
        self.scheduler.add_job(
            self._generate_weekly_report,
            CronTrigger(day_of_week='sun', hour=22, minute=0),
            id='weekly_report',
            name='每周报告生成',
            replace_existing=True
        )
        logger.info("📅 添加定时任务：每周日 22:00 周报生成")
        
        # 3. 每月最后一天 22:00 生成月报
        # 使用每月最后一天的特殊 cron 表达式
        self.scheduler.add_job(
            self._generate_monthly_report,
            CronTrigger(day='last', hour=22, minute=0),
            id='monthly_report',
            name='每月报告生成',
            replace_existing=True
        )
        logger.info("📅 添加定时任务：每月最后一天 22:00 月报生成")
    
    def _trigger_monthly_talk(self):
        """触发每月谈心提醒"""
        logger.info("🔔 定时任务：每月谈心提醒触发")
        
        if not self.framework:
            logger.error("框架实例未设置，无法触发谈心")
            return
        
        try:
            # 发送谈心提醒消息到默认通道
            # 这里的实现取决于你的消息发送机制
            logger.info("💬 发送谈心提醒...")
            
            # 可以通过框架发送消息
            # result = self.framework.send_message(...)
            
            # 或者记录到谈心触发文件
            trigger_file = Path("/归朴/return/shared-memory/heart-to-heart/.pending_talk")
            trigger_file.write_text(datetime.now().isoformat())
            
            logger.info("✅ 谈心提醒已触发，等待下次对话时发起谈心")
            
        except Exception as e:
            logger.error(f"触发谈心失败：{e}")
    
    def _generate_weekly_report(self):
        """生成周报"""
        logger.info("🔔 定时任务：生成周报")
        
        if not self.framework:
            logger.error("框架实例未设置，无法生成报告")
            return
        
        try:
            if hasattr(self.framework, 'growth') and self.framework.growth:
                report = self.framework.growth.generate_weekly_report()
                logger.info(f"✅ 周报已生成: {report}")
            else:
                logger.warning("成长管理器未初始化")
        except Exception as e:
            logger.error(f"生成周报失败：{e}")
    
    def _generate_monthly_report(self):
        """生成月报"""
        logger.info("🔔 定时任务：生成月报")
        
        if not self.framework:
            logger.error("框架实例未设置，无法生成报告")
            return
        
        try:
            if hasattr(self.framework, 'growth') and self.framework.growth:
                report = self.framework.growth.generate_monthly_report()
                logger.info(f"✅ 月报已生成: {report}")
            else:
                logger.warning("成长管理器未初始化")
        except Exception as e:
            logger.error(f"生成月报失败：{e}")
    
    def get_jobs(self):
        """获取所有定时任务"""
        if not self.scheduler:
            return []
        
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                'id': job.id,
                'name': job.name,
                'next_run': str(job.next_run_time) if job.next_run_time else None
            })
        return jobs


# 全局调度器实例
_scheduler: Optional[GuipuScheduler] = None


def get_scheduler() -> Optional[GuipuScheduler]:
    """获取全局调度器实例"""
    global _scheduler
    if _scheduler is None:
        _scheduler = GuipuScheduler()
    return _scheduler


def start_scheduler(framework=None):
    """启动全局调度器"""
    global _scheduler
    if _scheduler is None:
        _scheduler = GuipuScheduler(framework)
    else:
        _scheduler.set_framework(framework)
    
    _scheduler.start()
    return _scheduler


def stop_scheduler():
    """停止全局调度器"""
    global _scheduler
    if _scheduler:
        _scheduler.stop()