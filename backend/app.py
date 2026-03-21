"""
归朴 WebUI - Flask 后端应用（P2 配置管理 + 频率限制）
"""
from flask import Flask, send_from_directory, jsonify, request
from flask_cors import CORS
import os
import logging
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).resolve().parent))  # /归朴/return/backend
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # /归朴/return

# P2 配置管理：导入配置模块
from src.config.loader import Config
from backend.middleware.rate_limiter import get_limiter_from_config, rate_limit_exceeded_handler

# 加载配置
config = Config()

# 配置日志
logging.basicConfig(
    level=getattr(logging, config.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(config.log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__, static_folder='../frontend', static_url_path='')
app.secret_key = 'guipu-webchat-secret-key-2026'  # WebChat 会话需要

# P2 安全修复：CORS 配置
if config.is_production:
    # 生产环境：严格限制允许的域名
    allowed_origins = config.get('security.allowed_origins', [])
    if not allowed_origins:
        logger.warning("⚠️ 生产环境未配置 allowed_origins，使用默认列表")
        allowed_origins = [
            "http://192.168.31.204:5000",
            "http://192.168.31.250:5000"
        ]
    
    logger.info(f"🔒 CORS 已启用 - 允许的域名：{allowed_origins}")
    CORS(
        app,
        resources={r"/api/*": {"origins": allowed_origins}},
        supports_credentials=True,
        allow_headers=["Content-Type", "Authorization"],
        methods=["GET", "POST", "OPTIONS"]
    )
else:
    # 开发环境：允许所有来源（方便调试）
    logger.info("⚠️ 开发模式：CORS 允许所有来源")
    CORS(app)

# P2 频率限制：创建限流器
limiter = get_limiter_from_config(config)
if limiter:
    limiter.init_app(app)
    app.register_error_handler(RateLimitExceeded, rate_limit_exceeded_handler)
    logger.info("✅ 频率限制已启用")

from api.dashboard import dashboard_bp
from api.chat import chat_bp
from api.growth import growth_bp
from api.chat_stream import chat_stream_bp

# 注册蓝图
app.register_blueprint(dashboard_bp)
app.register_blueprint(chat_bp)
app.register_blueprint(chat_stream_bp)
app.register_blueprint(growth_bp)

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
        "version": "0.2.0",  # P2 版本
        "environment": config.environment,
        "rate_limit": config.rate_limit_enabled
    })

@app.errorhandler(404)
def not_found(e):
    """404 处理 - 返回前端页面（支持 Vue Router 历史模式）"""
    return send_from_directory(app.static_folder, 'index.html')

if __name__ == '__main__':
    logger.info(f"🦞 归朴 WebUI 启动中...")
    logger.info(f"📍 监听地址：http://{config.server_host}:{config.server_port}")
    logger.info(f"🌍 环境：{config.environment}")
    logger.info(f"🔒 频率限制：{'✅ 开启' if config.rate_limit_enabled else '❌ 关闭'}")
    logger.info(f"📂 数据目录：{Path(__file__).parent.parent}")
    logger.info(f"{'='*50}")
    
    app.run(host='0.0.0.0', port=config.server_port, debug=config.is_development)
