#!/bin/bash
# 归朴 WebUI 启动脚本

echo "🦞 归朴 WebUI 启动中..."
echo "💜 紫色主题"
echo "📍 端口：5000"

cd "$(dirname "$0")/backend"

# 安装依赖（如果需要）
if ! python3 -c "import flask" 2>/dev/null; then
    echo "📦 安装依赖..."
    pip3 install -r requirements.txt
fi

# 启动 Flask
echo "🚀 启动 Flask 服务..."
export FLASK_PORT=5000
export FLASK_HOST=0.0.0.0
export DEBUG=true
export GUIPU_DATA_DIR=/归朴/return/shared-memory

# 归朴模型配置
export MODEL_PROVIDER=minimax-cn
export MODEL_NAME=MiniMax-M2.5
export MODEL_API_KEY=""  # 小云需要在这里配置 MiniMax API Key

python3 app.py
