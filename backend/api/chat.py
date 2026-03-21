"""
聊天 API - 完全集成归朴核心
"""
from flask import Blueprint, jsonify, request, session
from loguru import logger
import sys
import json
from datetime import datetime
from pathlib import Path

chat_bp = Blueprint('chat', __name__)

# 添加归朴路径
GUIPU_BASE = Path('/归朴/return')
sys.path.insert(0, str(GUIPU_BASE / 'src'))

# 导入归朴 WebChat 核心
try:
    import webchat_core
    WebChatCore = webchat_core.WebChatCore
    CORE_AVAILABLE = True
    logger.info("✅ 归朴 WebChat 核心已加载")
except Exception as e:
    logger.error(f"❌ 加载归朴 WebChat 核心失败：{e}")
    CORE_AVAILABLE = False

# WebChat 核心实例（按用户存储）
webchat_cores = {}

def get_core(user_id: str):
    if user_id not in webchat_cores:
        webchat_cores[user_id] = WebChatCore(user_id)
    return webchat_cores[user_id]

@chat_bp.route('/api/chat', methods=['POST'])
def chat():
    try:
        user_id = session.get('user_id', 'default_user')
        
        if request.is_json:
            data = request.json
            message = data.get('message', '')
            context = data.get('context', None)
        else:
            message = request.form.get('message', '')
            context = None
        
        if not message:
            return jsonify({"success": False, "error": "消息不能为空"}), 400
        
        if CORE_AVAILABLE:
            core = get_core(user_id)
            result = core.process_message(message, context=context)
            return jsonify({"success": True, "data": result})
        else:
            return jsonify({"success": False, "error": "归朴核心未加载"}), 500
            
    except Exception as e:
        logger.error(f"聊天 API 错误：{e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)}), 500
