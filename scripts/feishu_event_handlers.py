
# ===== 飞书事件处理器 =====

def handle_chat_entered_event(data):
    """
    处理用户进入聊天事件
    事件类型: im.chat.access_event.bot_p2p_chat_entered_v1
    """
    try:
        event_data = getattr(data, 'event', None)
        if event_data:
            user_id = getattr(event_data, 'user_id', '')
            chat_id = getattr(event_data, 'chat_id', '')
            enter_time = getattr(event_data, 'enter_time', '')
            
            logger.info(f"👤 用户进入聊天 - 用户ID: {user_id}, 聊天ID: {chat_id}, 时间: {enter_time}")
            
            # 可以在这里添加自定义逻辑，比如：
            # 1. 记录用户活跃时间
            # 2. 发送欢迎消息
            # 3. 更新用户状态
            
            return {"status": "success", "message": "聊天进入事件已处理"}
    except Exception as e:
        logger.error(f"处理聊天进入事件失败: {e}")
    
    return {"status": "error", "message": "处理失败"}

def handle_message_read_event(data):
    """
    处理消息已读事件
    事件类型: im.message.message_read_v1
    """
    try:
        event_data = getattr(data, 'event', None)
        if event_data:
            reader_id = getattr(event_data, 'reader_id', '')
            message_id = getattr(event_data, 'message_id', '')
            read_time = getattr(event_data, 'read_time', '')
            
            logger.info(f"📖 消息已读 - 读者ID: {reader_id}, 消息ID: {message_id}, 时间: {read_time}")
            
            # 可以在这里添加自定义逻辑，比如：
            # 1. 更新消息状态为已读
            # 2. 记录阅读时间
            # 3. 触发后续操作
            
            return {"status": "success", "message": "消息已读事件已处理"}
    except Exception as e:
        logger.error(f"处理消息已读事件失败: {e}")
    
    return {"status": "error", "message": "处理失败"}

def register_missing_handlers():
    """注册缺失的事件处理器"""
    try:
        # 这里需要根据实际的飞书SDK来注册处理器
        # 示例代码，需要根据实际情况调整
        
        logger.info("注册缺失的事件处理器...")
        
        # 伪代码：实际注册需要飞书SDK的支持
        # from lark_oapi import EventDispatcher
        # dispatcher = EventDispatcher()
        # dispatcher.register("im.chat.access_event.bot_p2p_chat_entered_v1", handle_chat_entered_event)
        # dispatcher.register("im.message.message_read_v1", handle_message_read_event)
        
        logger.info("事件处理器注册完成（需要根据实际SDK调整）")
        return True
        
    except Exception as e:
        logger.error(f"注册事件处理器失败: {e}")
        return False
