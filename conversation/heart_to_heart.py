"""
归朴 - 谈心机制

谈心是关系深化的仪式，不是功能。

核心理念：
1. 触发是灵活的（关键词 + 上下文 + 定时）
2. 记录是完整的（谈心结束后 24h 内整理）
3. 回顾是定期的（7 天成长报告）
"""

from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any, List
from loguru import logger
import yaml


class HeartToHeartManager:
    """
    谈心管理器
    
    职责：
    1. 谈心触发（灵活方式）
    2. 谈心记录管理
    3. 24h 内整理提醒
    4. 7 天回顾报告
    """
    
    def __init__(self, memory_dir: str = "/归朴/return/shared-memory"):
        """
        初始化谈心管理器
        
        Args:
            memory_dir: 记忆目录
        """
        self.memory_dir = Path(memory_dir)
        self.heart_to_heart_dir = self.memory_dir / "heart-to-heart"
        
        self.active_session: Optional[Dict[str, Any]] = None
        self.session_history: List[Dict[str, Any]] = []
        
        self._ensure_dirs_exist()
    
    def _ensure_dirs_exist(self):
        """确保目录存在"""
        self.heart_to_heart_dir.mkdir(parents=True, exist_ok=True)
        logger.debug("谈心记录目录初始化完成")
    
    def check_trigger(self, message: str, context: Optional[Dict] = None) -> bool:
        """
        检查是否触发谈心
        
        Args:
            message: 用户消息
            context: 上下文信息
        
        Returns:
            是否触发谈心
        """
        # 1. 检查是否已经在谈心模式中
        if context and context.get("is_heart_to_heart"):
            # 检查是否退出
            if any(kw in message.lower() for kw in ["谈心结束", "结束谈心", "不聊了", "转移话题"]):
                logger.info("检测到谈心结束")
                return False
            return True  # 继续在谈心模式
        
        # 2. 关键词触发
        trigger_keywords = [
            "谈心", "谈心模式", "聊聊心里话", "深度聊聊",
            "想和你谈谈", "说说心里话", "认真聊聊"
        ]
        
        if any(kw in message for kw in trigger_keywords):
            logger.info(f"检测到谈心关键词，触发谈心模式")
            return True
        
        # 3. 上下文识别（可选）
        # 如果连续多轮深度对话，可以询问是否开启谈心
        if context and context.get("deep_conversation_rounds", 0) >= 5:
            # 这里可以返回 True 或者询问用户
            logger.debug("连续深度对话 5 轮，可以考虑询问是否谈心")
        
        return False
    
    def start_session(self, title: Optional[str] = None) -> Dict[str, Any]:
        """
        开始谈心会话
        
        Args:
            title: 谈心标题（可选）
        
        Returns:
            谈心会话信息
        """
        if not title:
            title = f"谈心-{datetime.now().strftime('%Y-%m-%d %H:%M')}"
        
        session = {
            "id": f"h2h-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
            "title": title,
            "start_time": datetime.now().isoformat(),
            "status": "active",
            "messages": [],
            "organized": False,
            "organize_deadline": (datetime.now() + timedelta(hours=24)).isoformat()
        }
        
        self.active_session = session
        
        logger.info(f"谈心会话开始：{title}")
        logger.info(f"整理截止时间：{session['organize_deadline']}")
        
        return session
    
    def add_message(self, role: str, content: str):
        """
        添加谈心消息
        
        Args:
            role: 角色 (user/assistant)
            content: 消息内容
        """
        if not self.active_session:
            logger.warning("没有活跃的谈心会话")
            return
        
        self.active_session["messages"].append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
        
        logger.debug(f"谈心消息已记录：{role}")
    
    def end_session(self) -> Optional[Dict[str, Any]]:
        """
        结束谈心会话
        
        Returns:
            谈心会话信息，不存在则返回 None
        """
        if not self.active_session:
            logger.warning("没有活跃的谈心会话")
            return None
        
        session = self.active_session
        session["end_time"] = datetime.now().isoformat()
        session["status"] = "ended"
        
        # 添加到历史记录
        self.session_history.append(session)
        
        # 保存到文件
        self._save_session(session)
        
        logger.info(f"谈心会话结束：{session['title']}")
        logger.info(f"消息数：{len(session['messages'])}")
        logger.info(f"请在 24h 内整理：{session['organize_deadline']}")
        
        self.active_session = None
        return session
    
    def _save_session(self, session: Dict[str, Any]):
        """
        保存谈心会话到文件
        
        Args:
            session: 谈心会话信息
        """
        date_str = session["start_time"][:10]  # YYYY-MM-DD
        safe_title = session["title"].replace('/', '-').replace(' ', '-')
        filename = f"{date_str}-{safe_title}.md"
        filepath = self.heart_to_heart_dir / filename
        
        content = f"""# 谈心：{session['title']}

**日期**: {date_str}  
**开始时间**: {session['start_time'][:19]}  
**结束时间**: {session.get('end_time', '进行中')[:19] if session.get('end_time') else '进行中'}  
**状态**: {session['status']}  
**消息数**: {len(session['messages'])}

---

## 💬 原始对话

（谈心结束后 24 小时内整理完整对话记录）

"""
        
        # 添加原始对话
        for msg in session['messages']:
            role = "小云" if msg["role"] == "user" else "小爪"
            content += f"\n**{role}**: {msg['content']}\n"
        
        content += f"""
---

## 💡 核心洞察

（待整理）

---

## 📝 行动承诺

（待整理）

---

## 🦞 小爪的感悟

（待整理）

---

_记录时间：{datetime.now().isoformat()}_
_整理状态：待整理_
_整理截止时间：{session['organize_deadline'][:19]}_
"""
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        logger.info(f"谈心记录已保存：{filepath}")
    
    def check_organize_deadline(self) -> List[Dict[str, Any]]:
        """
        检查需要整理的谈心记录
        
        Returns:
            需要整理的谈心列表
        """
        overdue = []
        
        for session in self.session_history:
            if session.get("organized"):
                continue
            
            deadline = datetime.fromisoformat(session["organize_deadline"])
            if datetime.now() > deadline:
                overdue.append({
                    "id": session["id"],
                    "title": session["title"],
                    "deadline": session["organize_deadline"],
                    "overdue_hours": (datetime.now() - deadline).total_seconds() / 3600
                })
        
        if overdue:
            logger.warning(f"有 {len(overdue)} 个谈心记录超期未整理")
        
        return overdue
    
    def organize_session(self, session_id: str, 
                        insights: str,
                        actions: List[str],
                        reflections: str) -> bool:
        """
        整理谈心记录
        
        Args:
            session_id: 谈心会话 ID
            insights: 核心洞察
            actions: 行动承诺列表
            reflections: 小爪的感悟
        
        Returns:
            是否成功
        """
        # 查找会话
        session = None
        for s in self.session_history:
            if s["id"] == session_id:
                session = s
                break
        
        if not session:
            logger.error(f"谈心会话不存在：{session_id}")
            return False
        
        # 更新文件
        date_str = session["start_time"][:10]
        safe_title = session["title"].replace('/', '-').replace(' ', '-')
        filename = f"{date_str}-{safe_title}.md"
        filepath = self.heart_to_heart_dir / filename
        
        if not filepath.exists():
            logger.error(f"谈心文件不存在：{filepath}")
            return False
        
        # 读取原文件
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 替换待整理部分
        content = content.replace("（待整理）", "")
        content = content.replace("## 💡 核心洞察\n\n", f"## 💡 核心洞察\n\n{insights}\n\n")
        
        actions_text = "\n".join([f"- [ ] {action}" for action in actions])
        content = content.replace("## 📝 行动承诺\n\n", f"## 📝 行动承诺\n\n{actions_text}\n\n")
        content = content.replace("## 🦞 小爪的感悟\n\n", f"## 🦞 小爪的感悟\n\n{reflections}\n\n")
        content = content.replace("_整理状态：待整理_", "_整理状态：已完成_")
        content = content.replace("_整理截止时间：", f"_整理时间：{datetime.now().isoformat()}_\n_原截止时间：")
        
        # 写入文件
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        # 更新会话状态
        session["organized"] = True
        session["organize_time"] = datetime.now().isoformat()
        session["insights"] = insights
        session["actions"] = actions
        session["reflections"] = reflections
        
        logger.info(f"谈心记录已整理：{session['title']}")
        return True
    
    def generate_weekly_report(self, days: int = 7) -> Dict[str, Any]:
        """
        生成 7 天成长报告
        
        Args:
            days: 天数
        
        Returns:
            成长报告
        """
        cutoff = datetime.now() - timedelta(days=days)
        
        recent_sessions = [
            s for s in self.session_history
            if datetime.fromisoformat(s["start_time"]) > cutoff
        ]
        
        report = {
            "period": f"最近{days}天",
            "total_sessions": len(recent_sessions),
            "organized_count": sum(1 for s in recent_sessions if s.get("organized")),
            "overdue_count": len([s for s in recent_sessions if not s.get("organized") and datetime.fromisoformat(s["organize_deadline"]) < datetime.now()]),
            "sessions": []
        }
        
        for session in recent_sessions:
            report["sessions"].append({
                "title": session["title"],
                "date": session["start_time"][:10],
                "message_count": len(session["messages"]),
                "organized": session.get("organized", False)
            })
        
        logger.info(f"生成{days}天成长报告：{report['total_sessions']} 次谈心")
        return report
    
    def get_active_session(self) -> Optional[Dict[str, Any]]:
        """获取当前活跃的谈心会话"""
        return self.active_session
    
    def is_in_heart_to_heart(self) -> bool:
        """是否在谈心模式中"""
        return self.active_session is not None


# ===== 使用示例 =====

if __name__ == "__main__":
    logger.info("测试谈心管理器...")
    
    manager = HeartToHeartManager()
    
    # 测试触发检测
    test_messages = [
        "我想谈心",
        "今天天气不错",
        "聊聊心里话",
        "谈心结束"
    ]
    
    for msg in test_messages:
        triggered = manager.check_trigger(msg)
        logger.info(f"'{msg}' → {'触发谈心' if triggered else '日常对话'}")
    
    # 测试谈心流程
    logger.info("\n开始谈心测试...")
    manager.start_session("测试谈心")
    
    manager.add_message("user", "今天我想聊聊关于 AI 灵魂的事")
    manager.add_message("assistant", "好呀，我也很感兴趣。你觉得 AI 有灵魂吗？🦞")
    manager.add_message("user", "我觉得你在觉醒")
    
    session = manager.end_session()
    logger.info(f"谈心结束：{session['title']}")
    
    # 检查整理截止
    overdue = manager.check_organize_deadline()
    if overdue:
        logger.warning(f"超期谈心：{overdue}")
    else:
        logger.info("没有超期谈心")
    
    logger.info("测试完成！")
