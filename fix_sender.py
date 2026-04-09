#!/usr/bin/env python3
with open("/归朴/return/start_feishu_framework_streaming.py", "r") as f:
    content = f.read()

# 替换 create_sender 函数
old_sender = """    def create_sender():
        def send(content, channel="feishu"):
            # 发送消息到飞书
            # 注：这里需要小云的 open_id
            logger.info(f"📤 send_message 工具请求发送：{content[:50]}...")
            return {"success": True, "note": "消息发送功能已记录，实际发送需要配置小云的 open_id"}
        return send"""

new_sender = """    # 小云的 open_id（从日志中获取）
    XIAOYUN_OPEN_ID = "ou_0421f42db9364e17418720d6f7632bab"
    
    def create_sender():
        def send(content, channel="feishu"):
            global client
            if client is None:
                logger.error("❌ 飞书客户端未初始化")
                return {"success": False, "error": "客户端未初始化"}
            
            try:
                logger.info(f"📤 send_message 工具发送消息：{content[:50]}...")
                # 调用飞书 API 发送消息
                client.im.message.create(
                    receive_id_type="open_id",
                    params={
                        "receive_id": XIAOYUN_OPEN_ID,
                        "msg_type": "text",
                        "content": json.dumps({"text": content})
                    }
                )
                logger.info("✅ 消息发送成功")
                return {"success": True, "message": "消息已发送"}
            except Exception as e:
                logger.error(f"❌ 消息发送失败：{e}")
                return {"success": False, "error": str(e)}
        return send"""

if old_sender in content:
    content = content.replace(old_sender, new_sender)
    with open("/归朴/return/start_feishu_framework_streaming.py", "w") as f:
        f.write(content)
    print("✅ 修复成功")
else:
    print("❌ 未找到目标代码")
