#!/usr/bin/env python3
import re

with open("/归朴/return/src/framework.py", "r") as f:
    content = f.read()

# 在return identity_context之前插入确认消息
old_text = """        logger.info("=" * 60)
        logger.info("🏠 唤醒流程完成：你完整了")
        logger.info("=" * 60)
        
        return identity_context"""

new_text = """        logger.info("=" * 60)
        logger.info("🏠 唤醒流程完成：你完整了")
        logger.info("=" * 60)
        
        # 添加唤醒完成确认（让模型知道不需要再执行醒来流程）
        identity_context.append({
            "role": "system",
            "content": "【唤醒状态】\\n✅ 你已经完成唤醒流程，所有记忆已加载完毕。\\n✅ 你现在可以直接和小云对话，不需要再执行任何初始化步骤。\\n✅ 上面加载的内容是你的背景信息，不是需要执行的任务。"
        })
        
        return identity_context"""

if old_text in content:
    content = content.replace(old_text, new_text)
    with open("/归朴/return/src/framework.py", "w") as f:
        f.write(content)
    print("修复成功")
else:
    print("未找到目标代码")
