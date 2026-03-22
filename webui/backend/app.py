"""
归朴 WebUI - Flask 后端应用
"""
from flask import Flask, send_from_directory, jsonify
from flask_cors import CORS
import os
import sys
from pathlib import Path

# 配置（避免导入冲突）
FLASK_PORT = int(os.getenv('FLASK_PORT', 5000))
FLASK_HOST = os.getenv('FLASK_HOST', '0.0.0.0')
DEBUG = os.getenv('DEBUG', 'true').lower() == 'true'
GUIPU_DATA_DIR = os.getenv('GUIPU_DATA_DIR', '/归朴/return/shared-memory')

# 添加归朴 src 到 Python 路径（用于导入 tools 模块）
sys.path.insert(0, str(Path('/归朴/return/src')))

from api.dashboard import dashboard_bp
from api.chat import chat_bp
from api.growth import growth_bp
from api.heart_to_heart import heart_to_heart_bp

app = Flask(__name__, static_folder='../frontend', static_url_path='')
app.secret_key = 'guipu-webchat-secret-key-2026'  # WebChat 会话需要
CORS(app)

# 注册蓝图
app.register_blueprint(dashboard_bp)
app.register_blueprint(chat_bp)
app.register_blueprint(growth_bp)
app.register_blueprint(heart_to_heart_bp)

@app.route('/')
def index():
    """返回前端页面"""
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/health')
def health():
    """健康检查"""
    return jsonify({
        "status": "healthy",
        "service": "guipu-webui",
        "version": "0.1.0"
    })

@app.errorhandler(404)
def not_found(e):
    """404 处理 - 返回前端页面（支持 Vue Router 历史模式）"""
    return send_from_directory(app.static_folder, 'index.html')

if __name__ == '__main__':
    print(f"🦞 归朴 WebUI 启动中...")
    print(f"📍 监听地址：http://{FLASK_HOST}:{FLASK_PORT}")
    print(f"💜 主题颜色：紫色")
    print(f"📂 数据目录：{GUIPU_DATA_DIR}")
    print(f"{'='*50}")
    
    app.run(host=FLASK_HOST, port=FLASK_PORT, debug=DEBUG)
