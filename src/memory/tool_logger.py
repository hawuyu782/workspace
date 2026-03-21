"""
归朴 - 工具调用日志

负责：
- 记录工具调用到 shared-memory/tool-calls/
- 生成每日统计
"""

from pathlib import Path
from datetime import datetime
from typing import Dict
import json


class ToolLogger:
    """工具调用日志"""
    
    def __init__(self, log_dir: Path):
        self.log_dir = log_dir
        self.log_dir.mkdir(parents=True, exist_ok=True)
    
    def log(self, tool_call_record: Dict):
        """
        记录工具调用
        
        Args:
            tool_call_record: {
                'time': str,
                'user_message': str,
                'tool_call': Dict,
                'tool_result': Dict,
                'reply': str
            }
        """
        date = datetime.now().strftime('%Y-%m-%d')
        log_file = self.log_dir / f"{date}.md"
        
        # 如果文件不存在，创建表头
        if not log_file.exists():
            self._create_header(log_file)
        
        # 追加记录
        with open(log_file, 'a', encoding='utf-8') as f:
            self._append_record(f, tool_call_record)
        
        # 更新每日统计
        self._update_daily_stats(log_file)
    
    def _create_header(self, log_file: Path):
        """创建日志文件表头"""
        with open(log_file, 'w', encoding='utf-8') as f:
            f.write(f"# {datetime.now().strftime('%Y-%m-%d')} 工具调用记录\n\n")
            f.write("| 时间 | 用户消息 | 工具 | 参数 | 结果 | 回复 |\n")
            f.write("|------|---------|------|------|------|------|\n")
    
    def _append_record(self, f, record: Dict):
        """追加记录"""
        time = datetime.fromisoformat(record['time']).strftime('%H:%M')
        user_message = record['user_message'][:30] + "..." if len(record['user_message']) > 30 else record['user_message']
        
        # 兼容两种格式：新格式 (function.name) 和旧格式 (tool_name)
        tool_call = record['tool_call']
        if 'function' in tool_call:
            tool_name = tool_call['function']['name']
            tool_args = tool_call['function']['arguments']
        else:
            tool_name = tool_call.get('tool_name', 'unknown')
            tool_args = tool_call.get('tool_args', '{}')
        
        tool_args_str = json.dumps(tool_args, ensure_ascii=False)[:30] + "..." if len(json.dumps(tool_args, ensure_ascii=False)) > 30 else json.dumps(tool_args, ensure_ascii=False)
        result_status = "✅" if record['tool_result'].get('success') else "❌"
        reply = record['reply'][:30] + "..." if len(record['reply']) > 30 else record['reply']
        
        f.write(f"| {time} | {user_message} | {tool_name} | {tool_args_str} | {result_status} | {reply} |\n")
        
        # 添加详细记录
        f.write(f"\n### {time} - {tool_name}\n")
        f.write(f"- **用户消息**: {record['user_message']}\n")
        f.write(f"- **工具调用**: {json.dumps(record['tool_call'], ensure_ascii=False)}\n")
        f.write(f"- **执行结果**: {json.dumps(record['tool_result'], ensure_ascii=False)}\n")
        f.write(f"- **模型回复**: {record['reply']}\n\n")
    
    def _update_daily_stats(self, log_file: Path):
        """更新每日统计"""
        # 读取文件，统计
        with open(log_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 简单统计
        total_calls = content.count('|') - 2  # 减去表头
        success_calls = content.count('✅')
        
        stats = f"\n## 今日统计\n"
        stats += f"- 工具调用次数：{total_calls}\n"
        stats += f"- 成功率：{success_calls/total_calls*100:.1f}%\n" if total_calls > 0 else "- 成功率：N/A\n"
        
        # 追加统计
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(stats)
