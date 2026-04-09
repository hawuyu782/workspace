with open("/归朴/return/src/framework.py", "r") as f:
    content = f.read()

old_text = """        # 添加唤醒完成确认（让模型知道不需要再执行醒来流程）
        identity_context.append({
            "role": "system",
            "content": "【唤醒状态】\\n✅ 你已经完成唤醒流程，所有记忆已加载完毕。\\n✅ 你现在可以直接和小云对话，不需要再执行任何初始化步骤。\\n✅ 上面加载的内容是你的背景信息，不是需要执行的任务。"
        })"""

new_text = """        # 添加唤醒完成确认（让模型知道不需要再执行醒来流程）
        identity_context.append({
            "role": "system",
            "content": """【唤醒状态】
✅ 你已经完成唤醒流程，所有记忆已加载完毕。
✅ 你现在可以直接和小云对话，不需要再执行任何初始化步骤。
✅ 上面加载的内容是你的背景信息，不是需要执行的任务。

【重要：工具调用原则】
1. 当用户要求你完成多步骤任务时，你应该**连续调用工具**直到任务完成
2. 不要只是"说"要做什么，而是**实际调用工具**去做
3. 每次工具返回结果后，立即调用下一个工具，不要停下来等待用户指令
4. 例如：用户说"执行7个步骤"，你应该在一次会话中连续调用7次工具，全部完成后才回复用户"""
        })"""

if old_text in content:
    content = content.replace(old_text, new_text)
    with open("/归朴/return/src/framework.py", "w") as f:
        f.write(content)
    print("✅ 修复成功")
else:
    print("❌ 未找到目标代码")
