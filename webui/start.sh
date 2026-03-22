#!/bin/bash
# 归朴 WebUI 2.0 启动脚本

echo "🦞 归朴 WebUI 2.0 启动中..."

# 检查 Python 依赖
echo "📦 检查 Python 依赖..."
pip3 install -r backend/requirements.txt -q

# 启动 WebSocket 服务器（后台）
echo "🔌 启动 WebSocket 服务器..."
cd backend
python3 websocket_server.py &
WS_PID=$!
cd ..

# 等待 WebSocket 服务器启动
sleep 2

# 启动 Flask 服务器
echo "🌐 启动 Flask 服务器..."
python3 backend/app.py

# 清理
kill $WS_PID 2>/dev/null
