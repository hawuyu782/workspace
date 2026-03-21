#!/usr/bin/env python3
"""
修复 model_caller.py 语法错误

问题：第 441 行缩进错误导致语法错误
修复：修正流式处理代码的缩进
"""

FILE_PATH = '/归朴/return/src/model_caller.py'

with open(FILE_PATH, 'r', encoding='utf-8') as f:
    content = f.read()

# 修复缩进错误
old_code = '''            # ✅ 解析官方错误码（base_resp）
            # 注意：流式响应需要在最后一个块中检查
        
        # 流式处理
        full_content = ""
        tool_calls = []
        last_message = None
        chunk_count = 0
        reasoning_content = ""'''

new_code = '''            # ✅ 解析官方错误码（base_resp）
            # 注意：流式响应需要在最后一个块中检查
            
            # 流式处理
            full_content = ""
            tool_calls = []
            last_message = None
            chunk_count = 0
            reasoning_content = ""'''

if old_code in content:
    content = content.replace(old_code, new_code)
    print('✅ 缩进错误已修复')
else:
    print('⚠️ 未找到匹配代码')

# 写入文件
with open(FILE_PATH, 'w', encoding='utf-8') as f:
    f.write(content)

print('✅ 文件已保存')
