#!/usr/bin/env python3
"""测试所有工具"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / 'src'))

print("=" * 60)
print("🧪 测试归朴工具集")
print("=" * 60)

# 测试工具注册
print("\n1️⃣ 测试工具注册...")
from tools.registry import list_tools, execute_tool

tools = list_tools()
print(f"✅ 已注册 {len(tools)} 个工具：")
for tool in tools:
    print(f"   - {tool['name']}: {tool['description'][:50]}...")

# 测试 read_file
print("\n2️⃣ 测试 read_file...")
from tools.read_file import read_file

result = read_file('/home/shangguanyun/.openclaw/workspace/README.md', max_lines=5)
if result['success']:
    print(f"✅ 读取成功：{result['lines_read']}/{result['total_lines']} 行")
    print(f"   内容预览：{result['content'][:100]}...")
else:
    print(f"❌ 读取失败：{result['error']}")

# 测试 write_file
print("\n3️⃣ 测试 write_file...")
from tools.write_file import write_file

test_file = '/tmp/test_guipu.md'
result = write_file(
    test_file,
    '# 测试文件\n\n这是归朴 write_file 工具的测试。\n\n- 测试 1\n- 测试 2\n',
    mode='write'
)
if result['success']:
    print(f"✅ 写入成功：{result['bytes_written']} 字节")
    print(f"   文件：{result['file_path']}")
    print(f"   备份：{result['backup_path']}")
else:
    print(f"❌ 写入失败：{result['error']}")

# 测试 web_search
print("\n4️⃣ 测试 web_search...")
from tools.web_search import web_search

result = web_search('归朴 AI 架构', count=3)
if result['success']:
    print(f"✅ 搜索成功：{result['count']} 条结果")
    for i, r in enumerate(result['results'][:2], 1):
        print(f"   {i}. {r.get('title', '无标题')[:50]}...")
else:
    print(f"⚠️ 搜索失败：{result['error']}（可能是 API 未配置）")

# 测试 execute_code
print("\n5️⃣ 测试 execute_code...")
from tools.execute_code import execute_code

result = execute_code('echo "Hello Guipu!"')
if result['success']:
    print(f"✅ 执行成功：{result['output'].strip()}")
else:
    print(f"❌ 执行失败：{result['error']}")

print("\n" + "=" * 60)
print("✅ 所有工具测试完成！")
print("=" * 60)
