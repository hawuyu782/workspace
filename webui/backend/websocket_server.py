"""
归朴 WebSocket 服务器
实现与前端的双向实时通信
"""
import asyncio
import json
import websockets
from datetime import datetime
from loguru import logger
from pathlib import Path
import sys

# 添加归朴路径
sys.path.insert(0, str(Path('/归朴/return/src')))

# 导入归朴核心
try:
    from core_integration import GuipuCore
    CORE_AVAILABLE = True
    logger.info("✅ 归朴核心类已加载")
except Exception as e:
    logger.error(f"❌ 加载归朴核心失败：{e}")
    CORE_AVAILABLE = False

class WebSocketHandler:
    def __init__(self):
        self.clients = set()
        self.core = None
        # 初始化归朴核心
        if CORE_AVAILABLE:
            try:
                self.core = GuipuCore()
                logger.info("✅ 归朴核心初始化成功")
            except Exception as e:
                logger.error(f"❌ 归朴核心初始化失败：{e}")
                self.core = None
        
    async def register(self, websocket):
        """注册客户端连接"""
        self.clients.add(websocket)
        logger.info(f"🦞 客户端连接，当前 {len(self.clients)} 个客户端")
        
        # 发送欢迎消息
        await websocket.send(json.dumps({
            'type': 'system.welcome',
            'message': '欢迎使用归朴 WebUI',
            'timestamp': datetime.now().isoformat()
        }))
    
    async def unregister(self, websocket):
        """注销客户端断开"""
        self.clients.remove(websocket)
        logger.info(f"❌ 客户端断开，剩余 {len(self.clients)} 个客户端")
    
    async def handle_message(self, websocket, message):
        """处理客户端消息"""
        try:
            data = json.loads(message)
            message_type = data.get('type')
            
            logger.info(f"📩 收到消息类型：{message_type}")
            
            if message_type == 'chat.send':
                await self.handle_chat_send(websocket, data)
            elif message_type == 'ping':
                await websocket.send(json.dumps({'type': 'pong'}))
            else:
                logger.warning(f"未知消息类型：{message_type}")
                
        except json.JSONDecodeError as e:
            logger.error(f"解析消息失败：{e}")
            await websocket.send(json.dumps({
                'type': 'error',
                'message': '消息格式错误'
            }))
        except Exception as e:
            logger.error(f"处理消息异常：{e}", exc_info=True)
            await websocket.send(json.dumps({
                'type': 'error',
                'message': str(e)
            }))
    
    async def handle_chat_send(self, websocket, data):
        """处理聊天消息"""
        run_id = data.get('runId')
        message = data.get('message')
        context = data.get('context', [])
        
        if not message:
            await websocket.send(json.dumps({
                'type': 'error',
                'message': '消息不能为空'
            }))
            return
        
        logger.info(f"💬 收到聊天消息 (runId: {run_id}): {message[:50]}...")
        
        # 立即发送确认（非阻塞）
        await websocket.send(json.dumps({
            'type': 'chat.ack',
            'runId': run_id,
            'status': 'started',
            'timestamp': datetime.now().isoformat()
        }))
        
        try:
            # 调用归朴核心处理消息
            if self.core and CORE_AVAILABLE:
                logger.info(f"🧠 调用归朴核心处理消息...")
                
                # 调用归朴核心
                result = self.core.process_message(
                    user_id='webchat_user',
                    message=message,
                    session_history=context[-50:] if context else []  # 最近 50 条对话
                )
                
                # 提取回复文本
                response_text = result.get('reply', '🦞 我收到你的消息了～')
                logger.info(f"📤 归朴核心回复：{response_text[:50]}...")
                
                # 流式发送响应（优化延迟）
                chunk_count = 0
                for i in range(0, len(response_text), 3):  # 每次 3 个字符，更快
                    chunk = response_text[i:i+3]
                    await websocket.send(json.dumps({
                        'type': 'chat.chunk',
                        'runId': run_id,
                        'content': chunk
                    }))
                    chunk_count += 1
                    await asyncio.sleep(0.01)  # 10ms 延迟，更快
                
                logger.info(f"✅ 已发送 {chunk_count} 个 chunk（归朴核心）")
                return  # 已完成，跳过后面的模拟响应
                
                # 流式发送响应
                chunk_count = 0
                async for chunk in response:
                    await websocket.send(json.dumps({
                        'type': 'chat.chunk',
                        'runId': run_id,
                        'content': chunk
                    }))
                    chunk_count += 1
                    await asyncio.sleep(0.02)  # 打字机效果
                
                logger.info(f"✅ 已发送 {chunk_count} 个 chunk（归朴核心）")
            else:
                # 降级到模拟响应
                logger.warning("⚠️ 归朴核心不可用，使用模拟响应")
                response_text = self.get_mock_response(message)
                
                chunk_count = 0
                for i in range(0, len(response_text), 2):
                    chunk = response_text[i:i+2]
                    await websocket.send(json.dumps({
                        'type': 'chat.chunk',
                        'runId': run_id,
                        'content': chunk
                    }))
                    chunk_count += 1
                    await asyncio.sleep(0.05)
                
                logger.info(f"✅ 已发送 {chunk_count} 个 chunk（模拟）")
            
            # 发送完成消息
            await websocket.send(json.dumps({
                'type': 'chat.done',
                'runId': run_id,
                'status': 'completed',
                'timestamp': datetime.now().isoformat()
            }))
            
            logger.info(f"🎉 聊天完成 (runId: {run_id})")
            
        except Exception as e:
            logger.error(f"生成响应失败：{e}", exc_info=True)
            await websocket.send(json.dumps({
                'type': 'chat.error',
                'runId': run_id,
                'message': str(e)
            }))
    
    def get_mock_response(self, message):
        """获取模拟响应"""
        responses = {
            '你好': '你好呀！我是小爪 🦞 很高兴和你聊天！',
            '/心跳': '💓 心跳已记录！今天你已经和我互动了哦~',
            '/里程碑': '🎯 要创建里程碑吗？告诉我发生了什么特别的事！',
            '/报告': '📊 成长报告正在生成中... 想查看周报还是月报？',
        }
        
        for key, value in responses.items():
            if key in message:
                return value
        
        return f'收到你的消息：" {message} " 我是归朴 AI，目前还在开发中，但我会认真听你说的每一句话！💜'
    
    async def generate_response(self, message, context):
        """生成响应（模拟流式输出）"""
        # TODO: 集成归朴核心
        # 临时：返回模拟响应
        responses = {
            '你好': '你好呀！我是小爪 🦞 很高兴和你聊天！',
            '/心跳': '💓 心跳已记录！今天你已经和我互动了哦~',
            '/里程碑': '🎯 要创建里程碑吗？告诉我发生了什么特别的事！',
            '/报告': '📊 成长报告正在生成中... 想查看周报还是月报？',
        }
        
        response_text = responses.get(message, f'收到你的消息：" {message} " 我是归朴 AI，目前还在开发中，但我会认真听你说的每一句话！💜')
        
        # 流式返回（按字符）
        for i in range(0, len(response_text), 2):
            yield response_text[i:i+2]
            await asyncio.sleep(0.05)

async def main():
    """启动 WebSocket 服务器"""
    handler = WebSocketHandler()
    
    async def handle_connection(websocket):
        await handler.register(websocket)
        try:
            async for message in websocket:
                await handler.handle_message(websocket, message)
        finally:
            await handler.unregister(websocket)
    
    server = await websockets.serve(
        handle_connection,
        "0.0.0.0",
        8765,
        ping_interval=30,  # 30 秒心跳
        ping_timeout=10    # 10 秒超时
    )
    
    logger.info("🦞 归朴 WebSocket 服务器已启动")
    logger.info("📍 监听地址：ws://0.0.0.0:8765")
    logger.info("=" * 50)
    
    await server.wait_closed()

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 WebSocket 服务器已停止")
