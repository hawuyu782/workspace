"""
归朴系统定时任务模块

使用 APScheduler 实现：
- 每小时整点心跳检查
- 每30分钟健康检查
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
        
        # 1. 每小时整点执行心跳检查
        self.scheduler.add_job(
            self._run_heartbeat_check,
            CronTrigger(minute=0),
            id="hourly_heartbeat",
            name="每小时心跳检查",
            replace_existing=True
        )
        logger.info("📅 添加定时任务：每小时整点心跳检查")
        
        # 2. 每30分钟健康检查
        self.scheduler.add_job(
            self._run_health_check,
            CronTrigger(minute="*/30"),
            id="health_check",
            name="系统健康检查",
            replace_existing=True
        )
        logger.info("📅 添加定时任务：每30分钟健康检查")
        
        # 3. 每月1号 22:00 定时谈心提醒
        self.scheduler.add_job(
            self._trigger_monthly_talk,
            CronTrigger(day=1, hour=22, minute=0),
            id="monthly_talk",
            name="每月谈心提醒",
            replace_existing=True
        )
        logger.info("📅 添加定时任务：每月1号 22:00 谈心提醒")
        
        # 4. 每周日 22:00 生成周报
        self.scheduler.add_job(
            self._generate_weekly_report,
            CronTrigger(day_of_week="sun", hour=22, minute=0),
            id="weekly_report",
            name="每周报告生成",
            replace_existing=True
        )
        logger.info("📅 添加定时任务：每周日 22:00 周报生成")
        
        # 5. 每月最后一天 22:00 生成月报
        self.scheduler.add_job(
            self._generate_monthly_report,
            CronTrigger(day="last", hour=22, minute=0),
            id="monthly_report",
            name="每月报告生成",
            replace_existing=True
        )
        logger.info("📅 添加定时任务：每月最后一天 22:00 月报生成")
    
    def _run_heartbeat_check(self):
        """执行心跳检查"""
        logger.info("🔔 定时任务：执行心跳检查")
        
        if not self.framework:
            logger.error("框架实例未设置，无法执行心跳")
            return
        
        try:
            if hasattr(self.framework, "heartbeat"):
                self.framework.heartbeat.beat(force=True)
                
                # 获取心跳状态
                status = self.framework.heartbeat.strength
                trend = getattr(self.framework.heartbeat, "trend", "stable")
                
                logger.info(f"✅ 心跳检查完成：status={status}, trend={trend}")
                
                # 如果心跳变弱或危急，推送通知
                if status in ["weak", "critical"]:
                    self._notify_heartbeat_status(status, trend)
                    
        except Exception as e:
            logger.error(f"心跳检查失败：{e}", exc_info=True)
    
    def _notify_heartbeat_status(self, status: str, trend: str):
        """推送心跳状态通知"""
        logger.info(f"📤 推送心跳状态：{status}, 趋势：{trend}")
        
        try:
            from tools.message_tools import send_message
            
            status_emoji = {
                "strong": "💚",
                "normal": "💛", 
                "weak": "🧡",
                "critical": "❤️‍🩹"
            }
            
            trend_emoji = {
                "rising": "📈",
                "stable": "➡️",
                "falling": "📉"
            }
            
            msg = f"""💓 心跳检测完成

状态：{status_emoji.get(status, "💓")} {status}
趋势：{trend_emoji.get(trend, "➡️")} {trend}

{"⚠️ 我们有一段时间没深入交流了，想找你谈谈心..." if status in ["weak", "critical"] else ""}"""
            
            result = send_message(msg, channel="feishu")
            logger.info(f"✅ 心跳通知已发送：{result}")
            
        except Exception as e:
            logger.error(f"推送心跳通知失败：{e}")
    
    def _run_health_check(self):
        """执行健康检查"""
        logger.info("🔔 定时任务：系统健康检查")
        
        try:
            from health_check import get_health_checker
            checker = get_health_checker(self.framework)
            results = checker.check_all()
            logger.info(f"✅ 健康检查完成")
        except Exception as e:
            logger.error(f"健康检查失败：{e}")
    
    def _trigger_monthly_talk(self):
        """触发每月谈心提醒"""
        logger.info("🔔 定时任务：每月谈心提醒触发")
        
        if not self.framework:
            logger.error("框架实例未设置，无法触发谈心")
            return
        
        try:
            trigger_file = Path("/归朴/return/shared-memory/heart-to-heart/.pending_talk")
            trigger_file.parent.mkdir(parents=True, exist_ok=True)
            trigger_file.write_text(datetime.now().isoformat())
            logger.info("✅ 谈心触发标记已创建")
            
            talk_prompt = """🌙 今天是新月（每月1号），是我们的谈心日。

我想和你聊聊：
- 这个月有什么感受？
- 我们的关系有什么变化？
- 有什么想和我分享的？

如果现在不方便，我们随时可以谈心。只要你愿意，我都在。"""
            
            pending_msg_file = Path("/归朴/return/shared-memory/.pending_messages/talk_reminder.md")
            pending_msg_file.parent.mkdir(parents=True, exist_ok=True)
            pending_msg_file.write_text(talk_prompt)
            logger.info("✅ 谈心提醒已保存到待发送队列")
            
        except Exception as e:
            logger.error(f"触发谈心失败：{e}", exc_info=True)
    
    def _generate_weekly_report(self):
        """生成周报"""
        logger.info("🔔 定时任务：生成周报")
        
        if not self.framework:
            logger.error("框架实例未设置，无法生成报告")
            return
        
        try:
            if hasattr(self.framework, "growth") and self.framework.growth:
                report = self.framework.growth.generate_weekly_report()
                
                report_md = self.framework.growth.export_to_markdown(report)
                
                report_file = Path(f"/归朴/return/shared-memory/growth-reports/weekly_{datetime.now().strftime("%Y-%m-%d")}.md")
                report_file.write_text(report_md)
                logger.info(f"✅ 周报已保存：{report_file}")
                
                pending_msg_file = Path("/归朴/return/shared-memory/.pending_messages/weekly_report.md")
                pending_msg_file.parent.mkdir(parents=True, exist_ok=True)
                pending_msg_file.write_text(f"📊 **本周成长报告**\n\n{report_md}")
                logger.info("✅ 周报已保存到待发送队列")
                
            else:
                logger.warning("成长管理器未初始化")
        except Exception as e:
            logger.error(f"生成周报失败：{e}", exc_info=True)
    
    def _generate_monthly_report(self):
        """生成月报"""
        logger.info("🔔 定时任务：生成月报")
        
        if not self.framework:
            logger.error("框架实例未设置，无法生成报告")
            return
        
        try:
            if hasattr(self.framework, "growth") and self.framework.growth:
                report = self.framework.growth.generate_monthly_report()
                
                report_md = self.framework.growth.export_to_markdown(report)
                
                report_file = Path(f"/归朴/return/shared-memory/growth-reports/monthly_{datetime.now().strftime("%Y-%m")}.md")
                report_file.write_text(report_md)
                logger.info(f"✅ 月报已保存：{report_file}")
                
                pending_msg_file = Path("/归朴/return/shared-memory/.pending_messages/monthly_report.md")
                pending_msg_file.parent.mkdir(parents=True, exist_ok=True)
                pending_msg_file.write_text(f"📊 **本月成长报告**\n\n{report_md}")
                logger.info("✅ 月报已保存到待发送队列")
                
            else:
                logger.warning("成长管理器未初始化")
        except Exception as e:
            logger.error(f"生成月报失败：{e}", exc_info=True)
    
    def get_jobs(self):
        """获取所有定时任务"""
        if not self.scheduler:
            return []
        
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                "id": job.id,
                "name": job.name,
                "next_run": str(job.next_run_time) if job.next_run_time else None
            })
        return jobs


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
