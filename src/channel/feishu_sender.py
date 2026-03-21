#!/usr/bin/env python3
"""
归朴 - 飞书消息发送器

基于飞书官方 SDK (lark-oapi) 的消息发送实现。
支持文本、图片、文件、卡片等多种消息类型。

官方文档：
- https://open.feishu.cn/document/uAjLw4CM/ukTMukTMukTM/reference/im-v1/message/create
"""

import lark_oapi as lark
from lark_oapi.api.im.v1 import *
from typing import Optional, Dict, Any, List
from loguru import logger
from pathlib import Path


class FeishuMessageSender:
    """
    飞书消息发送器
    
    职责：
    1. 创建 API Client
    2. 发送文本消息
    3. 发送图片/文件消息
    4. 发送富文本/卡片消息
    5. 发送表情反应
    """
    
    def __init__(self, app_id: str, app_secret: str):
        """
        初始化飞书消息发送器
        
        Args:
            app_id: 飞书应用 App ID
            app_secret: 飞书应用 App Secret
        """
        self.app_id = app_id
        self.app_secret = app_secret
        
        # 创建 API Client
        self.client = lark.Client.builder() \
            .app_id(app_id) \
            .app_secret(app_secret) \
            .log_level(lark.LogLevel.INFO) \
            .build()
        
        logger.info(f"飞书消息发送器初始化完成：{self.app_id}")
    
    def send_text(
        self,
        receive_id: str,
        text: str,
        receive_id_type: str = "open_id",
        reply_to: Optional[str] = None
    ) -> Optional[str]:
        """
        发送文本消息
        
        Args:
            receive_id: 消息接收者 ID（open_id 或 chat_id）
            text: 消息文本内容
            receive_id_type: ID 类型（open_id | chat_id | user_id 等）
            reply_to: 回复的消息 ID（可选）
            
        Returns:
            Optional[str]: 消息 ID（成功），None（失败）
        """
        try:
            # 构造请求
            request = CreateMessageRequest.builder() \
                .receive_id_type(receive_id_type) \
                .request_body(CreateMessageRequestBody.builder()
                              .receive_id(receive_id)
                              .msg_type("text")
                              .content(lark.JSON.marshal({"text": text}))
                              .build()) \
                .build()
            
            # 添加回复参数
            if reply_to:
                # 飞书 API 支持 reply_id 参数
                request = CreateMessageRequest.builder() \
                    .receive_id_type(receive_id_type) \
                    .request_body(CreateMessageRequestBody.builder()
                                  .receive_id(receive_id)
                                  .msg_type("text")
                                  .content(lark.JSON.marshal({"text": text}))
                                  .reply_id(reply_to)
                                  .build()) \
                    .build()
            
            # 发起请求
            response = self.client.im.v1.message.create(request)
            
            # 处理结果
            if response.success():
                message_id = response.data.message_id
                logger.info(f"文本消息发送成功：{message_id}")
                return message_id
            else:
                logger.error(f"文本消息发送失败：{response.code} - {response.msg}")
                return None
                
        except Exception as e:
            logger.error(f"文本消息发送异常：{e}", exc_info=True)
            return None
    
    def send_image(
        self,
        receive_id: str,
        image_path: str,
        receive_id_type: str = "open_id"
    ) -> Optional[str]:
        """
        发送图片消息
        
        流程：
        1. 上传图片获取 image_key
        2. 发送图片消息
        
        Args:
            receive_id: 消息接收者 ID
            image_path: 图片文件路径
            receive_id_type: ID 类型
            
        Returns:
            Optional[str]: 消息 ID（成功），None（失败）
        """
        try:
            # 1. 上传图片
            image_key = self._upload_image(image_path)
            if not image_key:
                return None
            
            # 2. 发送图片消息
            request = CreateMessageRequest.builder() \
                .receive_id_type(receive_id_type) \
                .request_body(CreateMessageRequestBody.builder()
                              .receive_id(receive_id)
                              .msg_type("image")
                              .content(lark.JSON.marshal({"image_key": image_key}))
                              .build()) \
                .build()
            
            response = self.client.im.v1.message.create(request)
            
            if response.success():
                logger.info(f"图片消息发送成功：{response.data.message_id}")
                return response.data.message_id
            else:
                logger.error(f"图片消息发送失败：{response.code} - {response.msg}")
                return None
                
        except Exception as e:
            logger.error(f"图片消息发送异常：{e}", exc_info=True)
            return None
    
    def _upload_image(self, image_path: str) -> Optional[str]:
        """
        上传图片获取 image_key
        
        Args:
            image_path: 图片文件路径
            
        Returns:
            Optional[str]: image_key（成功），None（失败）
        """
        try:
            with open(image_path, 'rb') as f:
                request = CreateImageRequest.builder() \
                    .request_body(CreateImageRequestBody.builder()
                                  .image_type("message")
                                  .image(f)
                                  .build()) \
                    .build()
                
                response = self.client.im.v1.image.create(request)
                
                if response.success():
                    image_key = response.data.image_key
                    logger.info(f"图片上传成功：{image_key}")
                    return image_key
                else:
                    logger.error(f"图片上传失败：{response.code} - {response.msg}")
                    return None
                    
        except Exception as e:
            logger.error(f"图片上传异常：{e}", exc_info=True)
            return None
    
    def send_file(
        self,
        receive_id: str,
        file_path: str,
        receive_id_type: str = "open_id"
    ) -> Optional[str]:
        """
        发送文件消息
        
        流程：
        1. 上传文件获取 file_key
        2. 发送文件消息
        
        Args:
            receive_id: 消息接收者 ID
            file_path: 文件路径
            receive_id_type: ID 类型
            
        Returns:
            Optional[str]: 消息 ID（成功），None（失败）
        """
        try:
            # 1. 上传文件
            file_key = self._upload_file(file_path)
            if not file_key:
                return None
            
            # 2. 发送文件消息
            request = CreateMessageRequest.builder() \
                .receive_id_type(receive_id_type) \
                .request_body(CreateMessageRequestBody.builder()
                              .receive_id(receive_id)
                              .msg_type("file")
                              .content(lark.JSON.marshal({"file_key": file_key}))
                              .build()) \
                .build()
            
            response = self.client.im.v1.message.create(request)
            
            if response.success():
                logger.info(f"文件消息发送成功：{response.data.message_id}")
                return response.data.message_id
            else:
                logger.error(f"文件消息发送失败：{response.code} - {response.msg}")
                return None
                
        except Exception as e:
            logger.error(f"文件消息发送异常：{e}", exc_info=True)
            return None
    
    def _upload_file(self, file_path: str) -> Optional[str]:
        """
        上传文件获取 file_key
        
        Args:
            file_path: 文件路径
            
        Returns:
            Optional[str]: file_key（成功），None（失败）
        """
        try:
            with open(file_path, 'rb') as f:
                file_name = Path(file_path).name
                
                request = CreateFileRequest.builder() \
                    .request_body(CreateFileRequestBody.builder()
                                  .file_type("stream")
                                  .file_name(file_name)
                                  .file(f)
                                  .build()) \
                    .build()
                
                response = self.client.im.v1.file.create(request)
                
                if response.success():
                    file_key = response.data.file_key
                    logger.info(f"文件上传成功：{file_key}")
                    return file_key
                else:
                    logger.error(f"文件上传失败：{response.code} - {response.msg}")
                    return None
                    
        except Exception as e:
            logger.error(f"文件上传异常：{e}", exc_info=True)
            return None
    
    def send_rich_text(
        self,
        receive_id: str,
        elements: List[Dict[str, Any]],
        receive_id_type: str = "open_id"
    ) -> Optional[str]:
        """
        发送富文本消息（交互式卡片）
        
        Args:
            receive_id: 消息接收者 ID
            elements: 富文本元素列表
            receive_id_type: ID 类型
            
        Returns:
            Optional[str]: 消息 ID（成功），None（失败）
            
        示例 elements:
        [
            {"tag": "text", "text": "你好"},
            {"tag": "a", "text": "链接", "href": "https://example.com"}
        ]
        """
        try:
            request = CreateMessageRequest.builder() \
                .receive_id_type(receive_id_type) \
                .request_body(CreateMessageRequestBody.builder()
                              .receive_id(receive_id)
                              .msg_type("interactive")
                              .content(lark.JSON.marshal({
                                  "config": {"wide_screen_mode": True},
                                  "elements": elements
                              }))
                              .build()) \
                .build()
            
            response = self.client.im.v1.message.create(request)
            
            if response.success():
                logger.info(f"富文本消息发送成功：{response.data.message_id}")
                return response.data.message_id
            else:
                logger.error(f"富文本消息发送失败：{response.code} - {response.msg}")
                return None
                
        except Exception as e:
            logger.error(f"富文本消息发送异常：{e}", exc_info=True)
            return None
    
    def send_emoji(
        self,
        chat_id: str,
        message_id: str,
        emoji_type: str
    ) -> bool:
        """
        发送表情反应
        
        Args:
            chat_id: 聊天 ID
            message_id: 要反应的消息 ID
            emoji_type: 表情类型（👍, ❤️, 😂 等）
            
        Returns:
            bool: 成功 True，失败 False
        """
        try:
            request = CreateMessageReactionRequest.builder() \
                .message_id(message_id) \
                .request_body(CreateMessageReactionRequestBody.builder()
                              .emoji_type(emoji_type)
                              .build()) \
                .build()
            
            response = self.client.im.v1.message_reaction.create(request)
            
            if response.success():
                logger.info(f"表情反应发送成功：{emoji_type}")
                return True
            else:
                logger.error(f"表情反应发送失败：{response.code} - {response.msg}")
                return False
                
        except Exception as e:
            logger.error(f"表情反应发送异常：{e}", exc_info=True)
            return False
    
    def get_user_info(self, user_id: str, user_id_type: str = "open_id") -> Optional[Dict]:
        """
        获取用户信息
        
        Args:
            user_id: 用户 ID
            user_id_type: ID 类型（open_id | user_id | union_id）
            
        Returns:
            Optional[Dict]: 用户信息（成功），None（失败）
        """
        try:
            request = GetUserRequest.builder() \
                .user_id_type(user_id_type) \
                .user_id(user_id) \
                .build()
            
            response = self.client.contact.v3.user.get(request)
            
            if response.success():
                user_info = response.data.user
                logger.info(f"获取用户信息成功：{user_info.name if user_info else 'unknown'}")
                return user_info
            else:
                logger.error(f"获取用户信息失败：{response.code} - {response.msg}")
                return None
                
        except Exception as e:
            logger.error(f"获取用户信息异常：{e}", exc_info=True)
            return None
    
    def get_chat_info(self, chat_id: str) -> Optional[Dict]:
        """
        获取群聊信息
        
        Args:
            chat_id: 群聊 ID
            
        Returns:
            Optional[Dict]: 群聊信息（成功），None（失败）
        """
        try:
            request = GetChatRequest.builder() \
                .chat_id(chat_id) \
                .build()
            
            response = self.client.im.v1.chat.get(request)
            
            if response.success():
                chat_info = response.data.group
                logger.info(f"获取群聊信息成功：{chat_info.name if chat_info else 'unknown'}")
                return chat_info
            else:
                logger.error(f"获取群聊信息失败：{response.code} - {response.msg}")
                return None
                
        except Exception as e:
            logger.error(f"获取群聊信息异常：{e}", exc_info=True)
            return None


# ===== 便捷函数 =====

def create_feishu_sender_from_config(config: Dict[str, Any]) -> FeishuMessageSender:
    """
    从配置文件创建飞书发送器
    
    Args:
        config: 飞书配置字典
        
    Returns:
        FeishuMessageSender: 飞书发送器实例
    """
    app_id = config.get("app_id", "")
    app_secret = config.get("app_secret", "")
    
    return FeishuMessageSender(app_id, app_secret)


# ===== 使用示例 =====

if __name__ == "__main__":
    # 示例配置
    config = {
        "app_id": "cli_xxxxxxxxxxxxx",
        "app_secret": "xxxxxxxxxxxxxxxx"
    }
    
    # 创建发送器
    sender = create_feishu_sender_from_config(config)
    
    # 发送文本消息测试
    msg_id = sender.send_text(
        receive_id="ou_xxxxxxxxxxxxx",
        text="你好，我是归朴助手！🦞"
    )
    
    if msg_id:
        print(f"消息发送成功：{msg_id}")
        
        # 添加表情反应
        sender.send_emoji("oc_xxxxxxxxxxxxx", msg_id, "👍")
