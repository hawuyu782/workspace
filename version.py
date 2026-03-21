#!/usr/bin/env python3
"""归朴系统版本查看工具"""

import sys
from pathlib import Path

VERSION_FILE = Path(__file__).parent / 'VERSION.md'

if not VERSION_FILE.exists():
    print("❌ 版本文件不存在")
    sys.exit(1)

content = VERSION_FILE.read_text(encoding='utf-8')

# 提取版本信息
for line in content.split('\n'):
    if line.startswith('**版本**'):
        print(line)
    elif line.startswith('**发布日期**'):
        print(line)
    elif line.startswith('**状态**'):
        print(line)
        break

print(f"\n📄 完整版本信息：{VERSION_FILE}")
