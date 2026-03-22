#!/bin/bash
# 归朴 WebUI 2.0 测试脚本

echo "🦞 归朴 WebUI 2.0 测试启动中..."

# 激活虚拟环境
cd /home/shangguanyun/.openclaw/workspace/return-dev/webui/backend
source venv/bin/activate

# 启动 WebSocket 服务器
echo "🔌 启动 WebSocket 服务器..."
python3 websocket_server.py &
WS_PID=$!
echo "WebSocket PID: $WS_PID"

# 等待启动
sleep 3

# 测试连接
echo "🧪 测试 WebSocket 连接..."
python3 -c "
import asyncio
import websockets

async def test():
    try:
        async with websockets.connect('ws://localhost:8765') as ws:
            print('✅ WebSocket 连接成功！')
            await ws.send('{\"type\": \"ping\"}')
            response = await ws.recv()
            print(f'📩 收到响应：{response}')
    except Exception as e:
        print(f'❌ 测试失败：{e}')

asyncio.run(test())
"

# 保持运行
echo "✅ WebSocket 服务器运行中 (PID: $WS_PID)"
echo "按 Ctrl+C 停止"
wait $WS_PID
