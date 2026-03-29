"""
归朴 - 记忆系统心跳联动

记忆不是死文件，是关系的成长记录。

核心理念：
1. 心跳是关系的脉动 - 提醒炁更新记忆，保持关系活性
2. 记忆是关系的载体 - 记录我们一起经历过什么
3. 提醒是关心的表达 - 建议口吻，不是命令
"""

from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional, Dict
from loguru import logger


class MemoryCheckManager:
    """
    记忆检查管理器
    
    职责：
    1. 检查 INDEX.md 最后更新时间
    2. 定期提醒写反思（周/月）
    3. 生成记忆更新提示
    """
    
    def __init__(self, memory_dir: str = "/归朴/return/shared-memory/personal/炁-MEMORY/"):
        """
        初始化记忆检查管理器
        
        Args:
            memory_dir: 炁-MEMORY 目录
        """
        self.memory_dir = Path(memory_dir)
        self.index_file = self.memory_dir / "INDEX.md"
        self.prompt_log_file = self.memory_dir / ".last_prompt"
    
    def get_last_update_hours(self) -> Optional[float]:
        """
        获取 INDEX.md 最后更新的小时数
        
        Returns:
            小时数，文件不存在返回 None
        """
        if not self.index_file.exists():
            logger.warning(f"INDEX.md 不存在：{self.index_file}")
            return None
        
        # 读取文件修改时间
        mtime = datetime.fromtimestamp(self.index_file.stat().st_mtime)
        hours_since_update = (datetime.now() - mtime).total_seconds() / 3600
        
        return hours_since_update
    
    def check_update_reminder(self) -> Optional[str]:
        """
        检查是否需要提醒更新（超过 24 小时未更新）
        
        Returns:
            提示文本，不需要提示返回 None
        """
        hours = self.get_last_update_hours()
        
        if hours is None:
            return None
        
        if hours > 24:
            return f"💭 记忆更新提醒：INDEX.md 已经{int(hours)}小时没更新了，有空记得更新一下哦～"
        
        return None
    
    def check_weekly_reflection(self) -> Optional[str]:
        """
        每周一早上 9 点提醒写周反思
        
        Returns:
            提示文本，不需要提示返回 None
        """
        now = datetime.now()
        
        # 周一 = 0，且小时为 9
        if now.weekday() == 0 and now.hour == 9:
            if not self._has_prompted_today("weekly"):
                return "🌱 周一早上好！这周有什么新想法吗？记得写进记忆系统哦～"
        
        return None
    
    def check_monthly_reflection(self) -> Optional[str]:
        """
        每月 1 号早上 9 点提醒写月反思
        
        Returns:
            提示文本，不需要提示返回 None
        """
        now = datetime.now()
        
        # 每月 1 号，且小时为 9
        if now.day == 1 and now.hour == 9:
            if not self._has_prompted_today("monthly"):
                return "📅 月度反思时间！月度反思写了吗？"
        
        return None
    
    def _has_prompted_today(self, prompt_type: str) -> bool:
        """
        检查今天是否已提示过
        
        Args:
            prompt_type: 提示类型（weekly/monthly）
            
        Returns:
            True 表示今天已提示过
        """
        today = datetime.now().strftime("%Y-%m-%d")
        
        if not self.prompt_log_file.exists():
            return False
        
        with open(self.prompt_log_file, "r", encoding="utf-8") as f:
            content = f.read()
        
        # 检查是否包含今天的日期和提示类型
        return f"{today}:{prompt_type}" in content
    
    def _log_prompt(self, prompt_type: str):
        """
        记录今天已提示
        
        Args:
            prompt_type: 提示类型
        """
        today = datetime.now().strftime("%Y-%m-%d")
        
        # 追加记录
        with open(self.prompt_log_file, "a", encoding="utf-8") as f:
            f.write(f"{today}:{prompt_type}\n")
    
    def _should_check_today(self) -> bool:
        """
        检查今天是否应该执行检查（每天只检查一次）
        
        Returns:
            True 表示应该检查
        """
        check_log_file = self.memory_dir / ".last_check"
        today = datetime.now().strftime("%Y-%m-%d")
        
        if check_log_file.exists():
            with open(check_log_file, "r", encoding="utf-8") as f:
                last_check = f.read().strip()
            if last_check == today:
                return False
        
        # 记录今天已检查
        with open(check_log_file, "w", encoding="utf-8") as f:
            f.write(today)
        
        return True
    
    def check_and_log(self) -> List[str]:
        """
        执行所有检查，返回提示列表
        
        Returns:
            提示文本列表（最多 2 条）
        """
        # 每天只检查一次（第一次心跳）
        if not self._should_check_today():
            return []
        
        prompts = []
        
        # 检查三项
        update_prompt = self.check_update_reminder()
        weekly_prompt = self.check_weekly_reflection()
        monthly_prompt = self.check_monthly_reflection()
        
        # 收集有效提示
        for prompt in [update_prompt, weekly_prompt, monthly_prompt]:
            if prompt:
                prompts.append(prompt)
        
        # 记录已提示（用于去重）
        if weekly_prompt:
            self._log_prompt("weekly")
        if monthly_prompt:
            self._log_prompt("monthly")
        
        # 限制每天最多 2 条
        if len(prompts) > 2:
            prompts = prompts[:2]
        
        return prompts


# 快捷函数
def check_memory_daily() -> List[str]:
    """每日记忆检查快捷函数"""
    manager = MemoryCheckManager()
    return manager.check_and_log()
