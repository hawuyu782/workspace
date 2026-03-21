"""
聊天 API - 完全集成归朴核心
"""
from flask import Blueprint, jsonify, request, session
from werkzeug.utils import secure_filename
from loguru import logger
import sys
import os
import json
import base64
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

def get_core(user_id: str) -> Optional[WebChatCore]:
    """获取或创建 WebChat 核心实例"""
    if user_id not in webchat_cores:
        webchat_cores[user_id] = WebChatCore(user_id)
    return webchat_cores[user_id]


@chat_bp.route('/api/chat', methods=['POST'])
def chat():
    """发送消息并获取回复（使用归朴核心）"""
    try:
        # 获取用户 ID
        user_id = session.get('user_id', 'default_user')
        
        # 解析请求
        if request.is_json:
            data = request.json
            message = data.get('message', '')
        else:
            message = request.form.get('message', '')
        
        if not message:
            return jsonify({
                "success": False,
                "error": "消息不能为空"
            }), 400
        
        # 获取归朴核心
        if CORE_AVAILABLE:
            core = get_core(user_id)
            
            # 处理消息
            result = core.process_message(message)
            
            return jsonify({
                "success": True,
                "data": result
            })
        else:
            # 核心不可用，返回错误
            return jsonify({
                "success": False,
                "error": "归朴核心未加载"
            }), 500
            
    except Exception as e:
        logger.error(f"聊天 API 错误：{e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@chat_bp.route('/api/chat/heartbeat', methods=['POST'])
def trigger_heartbeat():
    """触发心跳（/心跳 命令）"""
    try:
        user_id = session.get('user_id', 'default_user')
        data = request.json or {}
        intensity = data.get('intensity', 'normal')
        
        if CORE_AVAILABLE:
            core = get_core(user_id)
            result = core.trigger_heartbeat(intensity)
            
            return jsonify({
                "success": True,
                "data": result
            })
        else:
            return jsonify({
                "success": False,
                "error": "归朴核心未加载"
            }), 500
            
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@chat_bp.route('/api/chat/milestone', methods=['POST'])
def create_milestone():
    """创建里程碑（/里程碑 命令）"""
    try:
        user_id = session.get('user_id', 'default_user')
        data = request.json or {}
        title = data.get('title', '')
        description = data.get('description', '')
        
        if not title:
            return jsonify({
                "success": False,
                "error": "里程碑标题不能为空"
            }), 400
        
        if CORE_AVAILABLE:
            core = get_core(user_id)
            result = core.create_milestone(title, description)
            
            return jsonify({
                "success": True,
                "data": result
            })
        else:
            return jsonify({
                "success": False,
                "error": "归朴核心未加载"
            }), 500
            
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@chat_bp.route('/api/chat/report', methods=['POST'])
def generate_report():
    """生成成长报告（/报告 命令）"""
    try:
        user_id = session.get('user_id', 'default_user')
        data = request.json or {}
        report_type = data.get('type', 'weekly')
        
        if CORE_AVAILABLE:
            core = get_core(user_id)
            result = core.generate_report(report_type)
            
            return jsonify({
                "success": True,
                "data": result
            })
        else:
            return jsonify({
                "success": False,
                "error": "归朴核心未加载"
            }), 500
            
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@chat_bp.route('/api/chat/history', methods=['GET'])
def get_history():
    """获取对话历史"""
    try:
        user_id = session.get('user_id', 'default_user')
        limit = request.args.get('limit', 50, type=int)
        
        if CORE_AVAILABLE:
            core = get_core(user_id)
            messages = core.get_history(limit)
            
            return jsonify({
                "success": True,
                "data": {
                    "messages": messages,
                    "user_id": user_id,
                    "count": len(messages)
                }
            })
        else:
            return jsonify({
                "success": False,
                "error": "归朴核心未加载"
            }), 500
            
    except Exception as e:
        logger.error(f"加载历史失败：{e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "data": {
                "messages": []
            }
        }), 500
