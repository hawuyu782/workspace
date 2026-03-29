"""
归朴 - 信任记录系统

信任不是口号，是一次次履行积累起来的。

核心理念：
1. 承诺是关系的契约 - 记录彼此答应过什么
2. 履行是信任的基础 - 追踪承诺执行情况
3. 逾期是关系的提醒 - 及时提醒待履行承诺
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional, Dict, Any
from loguru import logger


@dataclass
class Promise:
    """承诺数据类"""
    id: str
    content: str
    date: datetime
    status: str  # 进行中/已完成/已过期
    promise_type: str  # 一次性/周期性
    last_check: Optional[datetime] = None
    fulfillment_records: List[str] = None
    
    def __post_init__(self):
        if self.fulfillment_records is None:
            self.fulfillment_records = []


class TrustManager:
    """
    信任管理器
    
    职责：
    1. 读取承诺文件
    2. 解析承诺状态
    3. 检查逾期承诺
    4. 生成信任报告
    """
    
    def __init__(self, trust_dir: str = "/归朴/return/data/trust"):
        """
        初始化信任管理器
        
        Args:
            trust_dir: 信任记录目录
        """
        self.trust_dir = Path(trust_dir)
        self.promises: List[Promise] = []
    
    def load_promises(self, file_name: str = "炁-to-小云.md") -> List[Promise]:
        """
        从文件加载承诺
        
        Args:
            file_name: 承诺文件名
            
        Returns:
            承诺列表
        """
        file_path = self.trust_dir / file_name
        
        if not file_path.exists():
            logger.warning(f"信任文件不存在：{file_path}")
            return []
        
        promises = []
        current_promise = {}
        promise_id = 1
        
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        lines = content.split("\n")
        in_promise = False
        in_fulfillment = False
        
        for line in lines:
            # 检测承诺开始
            if line.startswith("## 承诺"):
                if current_promise and current_promise.get("content"):
                    promises.append(self._dict_to_promise(current_promise, f"{promise_id}"))
                    promise_id += 1
                current_promise = {}
                in_promise = True
                in_fulfillment = False
                continue
            
            if not in_promise:
                continue
            
            # 解析承诺字段
            if line.startswith("- **内容**:"):
                current_promise["content"] = line.replace("- **内容**:", "").strip()
            elif line.startswith("- **日期**:"):
                date_str = line.replace("- **日期**:", "").strip()
                current_promise["date"] = date_str
            elif line.startswith("- **状态**:"):
                current_promise["status"] = line.replace("- **状态**:", "").strip()
            elif line.startswith("- **类型**:"):
                current_promise["type"] = line.replace("- **类型**:", "").strip()
            elif line.startswith("- **最后检查**:"):
                check_str = line.replace("- **最后检查**:", "").strip()
                current_promise["last_check"] = check_str
            elif line.startswith("- **履行记录**:"):
                in_fulfillment = True
            elif in_fulfillment and line.strip().startswith("- "):
                if "fulfillment" not in current_promise:
                    current_promise["fulfillment"] = []
                current_promise["fulfillment"].append(line.strip()[2:])
        
        # 添加最后一个承诺
        if current_promise and current_promise.get("content"):
            promises.append(self._dict_to_promise(current_promise, f"{promise_id}"))
        
        self.promises = promises
        return promises
    
    def _dict_to_promise(self, data: Dict[str, Any], promise_id: str) -> Promise:
        """将字典转换为 Promise 对象"""
        try:
            date = datetime.strptime(data.get("date", ""), "%Y-%m-%d")
        except ValueError:
            date = datetime.now()
        
        try:
            last_check = datetime.strptime(data.get("last_check", ""), "%Y-%m-%d")
        except (ValueError, TypeError):
            last_check = None
        
        return Promise(
            id=promise_id,
            content=data.get("content", ""),
            date=date,
            status=data.get("status", "进行中"),
            promise_type=data.get("type", "一次性"),
            last_check=last_check,
            fulfillment_records=data.get("fulfillment", [])
        )
    
    def check_overdue(self) -> List[Promise]:
        """
        检查逾期承诺
        
        Returns:
            逾期承诺列表
        """
        overdue = []
        now = datetime.now()
        
        for promise in self.promises:
            if promise.status == "已完成":
                continue
            
            if promise.status == "已过期":
                overdue.append(promise)
                continue
            
            # 检查是否逾期
            if promise.promise_type == "一次性":
                if now > promise.date and promise.status != "已完成":
                    overdue.append(promise)
            elif promise.promise_type == "周期性":
                # 周期性承诺：超过一个周期未执行 = 逾期
                if promise.last_check:
                    days_since_check = (now - promise.last_check).days
                    if days_since_check > 7:  # 假设周期为 7 天
                        overdue.append(promise)
                elif now > promise.date:
                    overdue.append(promise)
        
        return overdue
    
    def get_pending_promises(self) -> List[Promise]:
        """
        获取待履行承诺（进行中但未逾期）
        
        Returns:
            待履行承诺列表
        """
        return [p for p in self.promises if p.status == "进行中"]
    
    def generate_daily_report(self) -> str:
        """
        生成每日信任报告
        
        Returns:
            报告文本
        """
        if not self.promises:
            self.load_promises()
        
        overdue = self.check_overdue()
        pending = self.get_pending_promises()
        completed = [p for p in self.promises if p.status == "已完成"]
        
        report = "\n💜 信任检查\n"
        report += f"- 待履行承诺：{len(pending)} 个\n"
        report += f"- 已完成承诺：{len(completed)} 个\n"
        report += f"- 逾期承诺：{len(overdue)} 个\n"
        
        if overdue:
            report += "\n⚠️ 逾期提醒：\n"
            for p in overdue:
                report += f"  - \"{p.content}\"（承诺日期：{p.date.strftime('%Y-%m-%d')}）\n"
        
        if pending:
            report += "\n📋 进行中承诺：\n"
            for p in pending:
                report += f"  - \"{p.content}\"（承诺日期：{p.date.strftime('%Y-%m-%d')}）\n"
        
        return report
    
    def check_and_log(self) -> str:
        """
        检查承诺并返回报告（每日第一次调用时使用）
        
        Returns:
            信任检查报告
        """
        # 检查是否是今天第一次检查
        today = datetime.now().strftime("%Y-%m-%d")
        last_check_file = self.trust_dir / ".last_check"
        
        if last_check_file.exists():
            with open(last_check_file, "r", encoding="utf-8") as f:
                last_date = f.read().strip()
            if last_date == today:
                # 今天已经检查过了
                return ""
        
        # 生成报告
        report = self.generate_daily_report()
        
        # 记录检查日期
        with open(last_check_file, "w", encoding="utf-8") as f:
            f.write(today)
        
        return report


# 快捷函数
def check_trust_daily() -> str:
    """每日信任检查快捷函数"""
    manager = TrustManager()
    return manager.check_and_log()
