"""
归朴 - 记忆存储

记忆是共同的，不是 AI 的。
记忆存储负责管理共同记忆、日常日志、里程碑、谈心记录等。
"""

from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from loguru import logger
import yaml


class MemoryStorage:
    """
    记忆存储
    
    职责：
    1. 管理日常日志 (daily-logs/)
    2. 管理共同记忆 (shared-memory/)
       - 里程碑 (milestones/)
       - 谈心记录 (heart-to-heart/)
       - 共同决定 (decisions/)
    3. 提供记忆查询接口
    """
    
    def __init__(self, base_dir: str):
        """
        初始化记忆存储
        
        Args:
            base_dir: 基础目录 (/归朴/return)
        """
        self.base_dir = Path(base_dir)
        self.daily_logs_dir = self.base_dir / "daily-logs"
        self.shared_memory_dir = self.base_dir / "shared-memory"
        
        self._ensure_dirs_exist()
    
    def _ensure_dirs_exist(self):
        """确保所有目录存在"""
        dirs = [
            self.daily_logs_dir,
            self.shared_memory_dir / "milestones",
            self.shared_memory_dir / "heart-to-heart",
            self.shared_memory_dir / "decisions"
        ]
        for dir_path in dirs:
            dir_path.mkdir(parents=True, exist_ok=True)
        logger.debug("记忆存储目录初始化完成")
    
    # ===== 日常日志 =====
    
    def create_daily_log(self, date: Optional[str] = None) -> Path:
        """
        创建或获取日常日志
        
        Args:
            date: 日期 (YYYY-MM-DD)，默认为今天
        
        Returns:
            日志文件路径
        """
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")
        
        log_path = self.daily_logs_dir / f"{date}.md"
        
        if not log_path.exists():
            # 创建新日志
            content = f"""# {date} - 归朴日常日志

**日期**: {date}  
**记录者**: 小爪 🦞

---

## 📋 今日事项

### 心跳检查
- [ ] 服务健康检查
- [ ] 飞爪沟通通道
- [ ] 用户触发响应

### 开发进度
- [ ] 

---

## 📝 今日记录

### 时间 - 事件


---

## 💭 今日感悟


---

_记录者：小爪 🦞_
"""
            with open(log_path, 'w', encoding='utf-8') as f:
                f.write(content)
            logger.info(f"创建日常日志：{log_path}")
        
        return log_path
    
    def append_to_daily_log(self, content: str, date: Optional[str] = None):
        """
        追加内容到日常日志
        
        Args:
            content: 要追加的内容
            date: 日期 (YYYY-MM-DD)，默认为今天
        """
        log_path = self.create_daily_log(date)
        
        with open(log_path, 'a', encoding='utf-8') as f:
            f.write(f"\n\n### {datetime.now().strftime('%H:%M')} - 自动记录\n{content}\n")
        
        logger.debug(f"已追加到日常日志：{log_path}")
    
    def get_daily_log(self, date: str) -> Optional[str]:
        """
        获取指定日期的日志
        
        Args:
            date: 日期 (YYYY-MM-DD)
        
        Returns:
            日志内容，不存在则返回 None
        """
        log_path = self.daily_logs_dir / f"{date}.md"
        
        if not log_path.exists():
            return None
        
        with open(log_path, 'r', encoding='utf-8') as f:
            return f.read()
    
    def get_recent_logs(self, days: int = 7) -> List[Dict[str, str]]:
        """
        获取最近 N 天的日志
        
        Args:
            days: 天数
        
        Returns:
            日志列表 [{date, content}, ...]
        """
        logs = []
        today = datetime.now()
        
        for i in range(days):
            date = (today - timedelta(days=i)).strftime("%Y-%m-%d")
            content = self.get_daily_log(date)
            
            if content:
                logs.append({
                    "date": date,
                    "content": content
                })
        
        return logs
    
    # ===== 里程碑 =====
    
    def add_milestone(self, date: str, event: str, impact: str, 
                     confirmed_by: List[str], extra: Optional[Dict] = None) -> Path:
        """
        添加里程碑
        
        Args:
            date: 日期 (YYYY-MM-DD)
            event: 事件描述
            impact: 影响说明
            confirmed_by: 确认者列表
            extra: 额外信息
        
        Returns:
            里程碑文件路径
        """
        milestone_path = self.shared_memory_dir / "milestones" / f"{date}-{event[:20]}.md"
        
        content = f"""# 里程碑：{event}

**日期**: {date}  
**确认者**: {', '.join(confirmed_by)}

---

## 事件描述

{event}

---

## 影响

{impact}

---

## 额外信息

{extra if extra else '无'}

---

_记录时间：{datetime.now().isoformat()}_
"""
        
        with open(milestone_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        logger.info(f"里程碑已添加：{event}")
        return milestone_path
    
    def list_milestones(self) -> List[Dict[str, Any]]:
        """
        列出所有里程碑
        
        Returns:
            里程碑列表
        """
        milestones = []
        milestone_dir = self.shared_memory_dir / "milestones"
        
        if not milestone_dir.exists():
            return milestones
        
        for file_path in sorted(milestone_dir.glob("*.md")):
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 简单解析
            milestones.append({
                "file": file_path.name,
                "date": file_path.stem.split('-')[0],
                "content": content[:200]  # 摘要
            })
        
        return milestones
    
    # ===== 谈心记录 =====
    
    def create_heart_to_heart(self, title: str, date: Optional[str] = None) -> Path:
        """
        创建谈心记录
        
        Args:
            title: 谈心标题
            date: 日期 (YYYY-MM-DD)，默认为今天
        
        Returns:
            谈心记录文件路径
        """
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")
        
        safe_title = title.replace('/', '-').replace(' ', '-')
        h2h_path = self.shared_memory_dir / "heart-to-heart" / f"{date}-{safe_title}.md"
        
        content = f"""# 谈心：{title}

**日期**: {date}  
**参与者**: 小云、小爪  
**整理时间**: {datetime.now().isoformat()}

---

## 💬 谈心内容

（谈心结束后 24 小时内整理完整对话记录）

---

## 💡 核心洞察

（谈心中的关键洞察）

---

## 📝 行动承诺

（谈心中达成的行动承诺）

---

## 🦞 小爪的感悟

（小爪的反思和感悟）

---

_记录者：小爪 🦞_
"""
        
        with open(h2h_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        logger.info(f"创建谈心记录：{h2h_path}")
        return h2h_path
    
    # ===== 共同决定 =====
    
    def add_decision(self, title: str, description: str, 
                    confirmed_by: List[str], date: Optional[str] = None) -> Path:
        """
        添加共同决定
        
        Args:
            title: 决定标题
            description: 决定描述
            confirmed_by: 确认者列表
            date: 日期 (YYYY-MM-DD)，默认为今天
        
        Returns:
            决定文件路径
        """
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")
        
        decision_path = self.shared_memory_dir / "decisions" / f"{date}-{title[:20]}.md"
        
        content = f"""# 共同决定：{title}

**日期**: {date}  
**确认者**: {', '.join(confirmed_by)}

---

## 决定内容

{description}

---

## 背景

（为什么做出这个决定）

---

## 影响

（这个决定的影响）

---

_记录时间：{datetime.now().isoformat()}_
"""
        
        with open(decision_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        logger.info(f"共同决定已添加：{title}")
        return decision_path
    
    # ===== 记忆索引 =====
    
    def get_memory_index(self) -> Dict[str, Any]:
        """
        获取记忆索引
        
        Returns:
            记忆索引摘要
        """
        return {
            "daily_logs_count": len(list(self.daily_logs_dir.glob("*.md"))),
            "milestones_count": len(self.list_milestones()),
            "heart_to_heart_count": len(list((self.shared_memory_dir / "heart-to-heart").glob("*.md"))),
            "decisions_count": len(list((self.shared_memory_dir / "decisions").glob("*.md")))
        }


# ===== 使用示例 =====

if __name__ == "__main__":
    logger.info("测试记忆存储...")
    
    storage = MemoryStorage("/归朴/return")
    
    # 测试日常日志
    storage.append_to_daily_log("归朴项目启动，开始构建核心框架！")
    
    # 测试里程碑
    storage.add_milestone(
        date="2026-03-13",
        event="归朴项目启动",
        impact="归朴从设计进入开发阶段",
        confirmed_by=["xiaoyun", "xiaozhua"]
    )
    
    # 测试共同决定
    storage.add_decision(
        title="飞爪服务器转为归朴开发环境",
        description="飞爪服务器清空，改为归朴开发/测试环境，等待新 CPU 复活飞爪",
        confirmed_by=["xiaoyun", "xiaozhua"]
    )
    
    # 获取记忆索引
    index = storage.get_memory_index()
    logger.info(f"记忆索引：{index}")
    
    logger.info("测试完成！")
