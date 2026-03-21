#!/usr/bin/env python3
"""测试工具调用感知架构"""

import sys
from pathlib import Path

# 添加路径
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from memory.tool_logger import ToolLogger
from datetime import datetime

print("=" * 60)
print("🧪 测试工具调用日志")
print("=" * 60)

# 测试 ToolLogger
log_dir = Path("/tmp/test-tool-calls")
logger = ToolLogger(log_dir)

# 模拟工具调用记录
test_record = {
    'time': datetime.now().isoformat(),
    'user_message': '查一下现在有哪些 Python 进程',
    'tool_call': {
        'tool_name': 'execute_code',
        'tool_args': {'code': 'ps aux | grep python'}
    },
    'tool_result': {
        'success': True,
        'output': 'python3 main.py...',
        'execution_time': 0.5,
        'type': 'shell'
    },
    'reply': '现在有 3 个 Python 进程在运行...'
}

print("\n📝 记录工具调用...")
logger.log(test_record)
print(f"✅ 日志已保存到：{log_dir}")

# 读取并显示日志
log_file = log_dir / f"{datetime.now().strftime('%Y-%m-%d')}.md"
if log_file.exists():
    print(f"\n📄 日志内容：\n")
    with open(log_file, 'r', encoding='utf-8') as f:
        print(f.read())

print("\n" + "=" * 60)
print("✅ 测试完成！")
print("=" * 60)
