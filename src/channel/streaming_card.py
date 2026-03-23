#!/usr/bin/env python3
"""
归朴 - 飞书流式卡片管理器

参考 OpenClaw 的 streaming-card.ts 实现
支持实时流式输出，提升用户体验

官方文档：
- https://open.feishu.cn/document/ukTMukTMukTM/uYjNwUjLxYDM14SM2ATN
"""

import asyncio
import time
import json
import aiohttp
from typing import Optional, Callable, Any
from loguru import logger

# 导入飞书 SDK
import lark_oapi as lark
from lark_oapi.api.im.v1 import CreateMessageRequest, CreateMessageRequestBody


class FeishuStreamingSession:
    """
    飞书流式卡片会话
    
    使用飞书卡片套件（Card Kit）的流式模式
    实现类似打字机的实时输出效果
    """
    
    def __init__(
        self, 
        client: Any,  # lark.Client
        app_id: str, 
        app_secret: str,
        domain: str = "feishu"
    ):
        """
        初始化流式会话
        
        Args:
            client: Lark API Client
            app_id: 飞书应用 App ID
            app_secret: 飞书应用 App Secret
            domain: API 域名（feishu 或 lark）
        """
        self.client = client
        self.app_id = app_id
        self.app_secret = app_secret
        self.domain = domain
        
        # 会话状态
        self.card_id: Optional[str] = None
        self.message_id: Optional[str] = None
        self.sequence = 0
        self.current_text = ""
        self.closed = False
        
        # 队列和节流
        self.queue = asyncio.Queue()
        self.last_update_time = 0
        self.update_throttle_ms = 100  # 100ms 节流（10 次/秒）
        self.pending_text: Optional[str] = None
        
        # 日志回调
        self.log_callback: Optional[Callable[[str], None]] = None
        
        logger.info(f"飞书流式会话初始化完成：{self.app_id}")
    
    def _log(self, message: str):
        """日志输出"""
        logger.info(message)
        if self.log_callback:
            self.log_callback(message)
    
    def _log_error(self, message: str):
        """错误日志"""
        logger.error(message)
        if self.log_callback:
            self.log_callback(f"ERROR: {message}")
    
    async def start(
        self,
        receive_id: str,
        receive_id_type: str = "open_id",
        reply_to_message_id: Optional[str] = None,
        header_title: Optional[str] = None,
        header_template: str = "blue"
    ):
        """
        开始流式会话
        
        Args:
            receive_id: 接收者 ID（open_id 或 chat_id）
            receive_id_type: ID 类型
            reply_to_message_id: 回复的消息 ID（可选）
            header_title: 卡片标题（可选）
            header_template: 卡片颜色模板（blue/green/red/orange 等）
        """
        if self.card_id:
            self._log("流式会话已启动，跳过")
            return
        
        self._log("开始创建流式卡片...")
        
        # 1. 创建卡片实体
        card_json = {
            "schema": "2.0",
            "config": {
                "streaming_mode": True,
                "summary": {"content": "⏳ 正在思考..."},
                "streaming_config": {
                    "print_frequency_ms": {"default": 50},
                    "print_step": {"default": 2}
                }
            },
            "body": {
                "elements": [{
                    "tag": "markdown",
                    "content": "⏳ 正在思考...",
                    "element_id": "content"
                }]
            }
        }
        
        # 添加标题（可选）
        if header_title:
            card_json["header"] = {
                "title": {"tag": "plain_text", "content": header_title},
                "template": header_template
            }
        
        # 2. 创建卡片
        api_base = self._get_api_base()
        token = await self._get_token()
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{api_base}/cardkit/v1/cards",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json"
                },
                json={
                    "type": "card_json",
                    "data": json.dumps(card_json)
                },
                timeout=aiohttp.ClientTimeout(total=10)
            ) as resp:
                result = await resp.json()
                if result.get("code") != 0:
                    raise Exception(f"创建卡片失败：{result.get('msg')}")
                self.card_id = result["data"]["card_id"]
        
        self._log(f"创建流式卡片成功：{self.card_id}")
        
        # 3. 发送卡片消息
        card_content = json.dumps({
            "type": "card",
            "data": {"card_id": self.card_id}
        })
        
        if reply_to_message_id:
            # 回复模式
            request = CreateMessageRequest.builder() \
                .receive_id_type(receive_id_type) \
                .request_body(CreateMessageRequestBody.builder()
                    .receive_id(receive_id)
                    .msg_type("interactive")
                    .content(card_content)
                    .reply_id(reply_to_message_id)
                    .build()) \
                .build()
        else:
            # 普通模式
            request = CreateMessageRequest.builder() \
                .receive_id_type(receive_id_type) \
                .request_body(CreateMessageRequestBody.builder()
                    .receive_id(receive_id)
                    .msg_type("interactive")
                    .content(card_content)
                    .build()) \
                .build()
        
        response = self.client.im.v1.message.create(request)
        if not response.success():
            raise Exception(f"发送卡片失败：{response.code} - {response.msg}")
        
        self.message_id = response.data.message_id
        self.sequence = 1
        
        self._log(f"发送流式卡片成功：{self.message_id}")
    
    async def update(self, text: str):
        """
        更新卡片内容（流式）
        
        Args:
            text: 新的文本内容
        """
        if not self.card_id or self.closed:
            return
        
        # 合并文本
        merged_text = self._merge_text(self.current_text, text)
        if not merged_text or merged_text == self.current_text:
            return
        
        # 节流检查
        now = time.time() * 1000
        if now - self.last_update_time < self.update_throttle_ms:
            self.pending_text = merged_text
            return
        
        self.pending_text = None
        self.last_update_time = now
        
        # 队列更新
        await self.queue.put(merged_text)
        
        # 处理队列
        await self._process_queue()
    
    async def _process_queue(self):
        """处理更新队列"""
        while not self.queue.empty():
            text_to_send = await self.queue.get()
            await self._update_card_content(text_to_send)
    
    async def _update_card_content(self, text: str):
        """实际更新卡片内容"""
        if not self.card_id:
            return
        
        self.sequence += 1
        
        api_base = self._get_api_base()
        token = await self._get_token()
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.put(
                    f"{api_base}/cardkit/v1/cards/{self.card_id}/elements/content/content",
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "content": text,
                        "sequence": self.sequence,
                        "uuid": f"s_{self.card_id}_{self.sequence}"
                    },
                    timeout=aiohttp.ClientTimeout(total=5)
                ) as resp:
                    result = await resp.json()
                    if result.get("code") != 0:
                        self._log_error(f"更新卡片失败：{result.get('msg')}")
                    else:
                        self.current_text = text
                        self._log(f"更新卡片内容：{text[:30]}...")
        except Exception as e:
            self._log_error(f"更新卡片异常：{e}")
    
    async def close(self, final_text: Optional[str] = None):
        """
        关闭流式模式
        
        Args:
            final_text: 最终文本（可选）
        """
        if not self.card_id or self.closed:
            return
        
        self._log("关闭流式卡片...")
        self.closed = True
        
        # 处理队列
        await self._process_queue()
        
        # 最终更新
        if final_text and final_text != self.current_text:
            await self._update_card_content(final_text)
        
        # 关闭流式模式
        self.sequence += 1
        
        api_base = self._get_api_base()
        token = await self._get_token()
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.patch(
                    f"{api_base}/cardkit/v1/cards/{self.card_id}/settings",
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "settings": json.dumps({
                            "config": {
                                "streaming_mode": False,
                                "summary": {"content": self._truncate_summary(self.current_text)}
                            }
                        }),
                        "sequence": self.sequence,
                        "uuid": f"c_{self.card_id}_{self.sequence}"
                    },
                    timeout=aiohttp.ClientTimeout(total=5)
                ) as resp:
                    result = await resp.json()
                    if result.get("code") != 0:
                        self._log_error(f"关闭卡片失败：{result.get('msg')}")
                    else:
                        self._log(f"关闭流式卡片成功：{self.card_id}")
        except Exception as e:
            self._log_error(f"关闭卡片异常：{e}")
    
    def _merge_text(self, previous: str, next: str) -> str:
        """
        合并文本（智能处理碎片）
        
        避免重复和碎片化
        """
        if not next:
            return previous
        if not previous or next == previous or next in previous:
            return next
        if previous in next:
            return next
        # 碎片合并
        return previous + next
    
    def _truncate_summary(self, text: str, max_len: int = 50) -> str:
        """截断摘要（用于卡片关闭时的 summary）"""
        if not text:
            return ""
        clean = text.replace("\n", " ").strip()
        if len(clean) <= max_len:
            return clean
        return clean[:max_len-3] + "..."
    
    async def _get_token(self) -> str:
        """获取访问令牌"""
        api_base = self._get_api_base()
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{api_base}/auth/v3/tenant_access_token/internal",
                json={
                    "app_id": self.app_id,
                    "app_secret": self.app_secret
                },
                timeout=aiohttp.ClientTimeout(total=10)
            ) as resp:
                result = await resp.json()
                if result.get("code") != 0:
                    raise Exception(f"获取令牌失败：{result.get('msg')}")
                return result["tenant_access_token"]
    
    def _get_api_base(self) -> str:
        """获取 API 基础 URL"""
        if self.domain == "lark":
            return "https://open.larksuite.com/open-apis"
        elif self.domain.startswith("http"):
            return f"{self.domain.rstrip('/')}/open-apis"
        else:
            return "https://open.feishu.cn/open-apis"
    
    def is_active(self) -> bool:
        """检查会话是否活跃"""
        return self.card_id is not None and not self.closed


# ===== 便捷函数 =====

async def stream_feishu_message(
    client: Any,
    app_id: str,
    app_secret: str,
    receive_id: str,
    message_generator: Any,
    receive_id_type: str = "open_id",
    reply_to_message_id: Optional[str] = None,
    header_title: Optional[str] = "归朴助手"
):
    """
    便捷函数：流式发送飞书消息
    
    Args:
        client: Lark API Client
        app_id: 飞书应用 App ID
        app_secret: 飞书应用 App Secret
        receive_id: 接收者 ID
        message_generator: 消息生成器（异步生成器，yield 文本块）
        receive_id_type: ID 类型
        reply_to_message_id: 回复的消息 ID
        header_title: 卡片标题
    
    使用示例:
        async def generate_reply():
            yield "⏳ 正在思考..."
            await asyncio.sleep(0.5)
            yield "你好！"
            await asyncio.sleep(0.3)
            yield "我是归朴助手～"
        
        await stream_feishu_message(
            client=client,
            app_id="cli_xxx",
            app_secret="xxx",
            receive_id="ou_xxx",
            message_generator=generate_reply()
        )
    """
    session = FeishuStreamingSession(client, app_id, app_secret)
    
    try:
        # 开始流式
        await session.start(
            receive_id=receive_id,
            receive_id_type=receive_id_type,
            reply_to_message_id=reply_to_message_id,
            header_title=header_title
        )
        
        # 流式生成
        full_text = ""
        async for chunk in message_generator:
            await session.update(chunk)
            full_text += chunk
        
        # 关闭流式
        await session.close(full_text)
        
        return full_text
        
    except Exception as e:
        logger.error(f"流式消息发送失败：{e}", exc_info=True)
        await session.close("❌ 出错了，请稍后再试～")
        raise
