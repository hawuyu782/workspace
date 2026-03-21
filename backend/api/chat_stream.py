"""
归朴 - 流式聊天 API（EventSource 支持）

新增端点：/api/chat/stream
功能：支持 SSE 流式输出，前端实时显示打字效果
"""
from flask import Blueprint, Response, jsonify, request, session, stream_with_context
from loguru import logger
import sys
import json
from datetime import datetime
from pathlib import Path
import time

chat_stream_bp = Blueprint('chat_stream', __name__)

# 添加归朴路径
GUIPU_BASE = Path('/归朴/return')
sys.path.insert(0, str(GUIPU_BASE / 'src'))

# 导入归朴 WebChat 核心
try:
    import webchat_core
    WebChatCore = webchat_core.WebChatCore
    CORE_AVAILABLE = True
    logger.info("✅ 归朴 WebChat 核心已加载（流式 API）")
except Exception as e:
    logger.error(f"❌ 加载归朴 WebChat 核心失败：{e}")
    CORE_AVAILABLE = False

# WebChat 核心实例（按用户存储）
webchat_cores = {}

def get_core(user_id: str):
    if user_id not in webchat_cores:
        webchat_cores[user_id] = WebChatCore(user_id)
    return webchat_cores[user_id]


@chat_stream_bp.route('/api/chat/stream', methods=['POST'])
def chat_stream():
    """
    流式聊天接口（SSE）
    
    返回格式：
    event: content
    data: {"text": "你", "timestamp": "..."}
    
    event: done
    data: {"reply": "完整回复", "duration": 1.23}
    """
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
        
        if not CORE_AVAILABLE:
            return jsonify({"success": False, "error": "归朴核心未加载"}), 500
        
        def generate():
            """SSE 流式生成器"""
            start_time = datetime.now()
            logger.info(f"🦞 流式对话开始 - 用户={user_id}, 消息='{message[:50]}...'")
            
            try:
                core = get_core(user_id)
                
                # 发送"正在思考..."状态
                yield f"data: {json.dumps({'type': 'status', 'text': '正在思考...', 'timestamp': datetime.now().isoformat()})}\n\n"
                time.sleep(0.1)  # 让前端有机会显示状态
                
                # 调用模型（流式版）
                full_reply = ""
                tool_calls = []
                
                # 归朴核心调用（会调用流式 model_caller）
                result = core.process_message(message, context=context)
                full_reply = result.get('reply', '')
                tool_calls = result.get('tool_calls', [])
                
                # 如果有工具调用，发送状态
                if tool_calls:
                    yield f"data: {json.dumps({'type': 'status', 'text': '正在执行工具...', 'timestamp': datetime.now().isoformat()})}\n\n"
                    time.sleep(0.1)
                
                # 逐字发送回复（模拟打字效果）
                # 注意：实际流式在 model_caller 里，这里只是逐字推送给前端
                for char in full_reply:
                    yield f"data: {json.dumps({'type': 'content', 'text': char, 'timestamp': datetime.now().isoformat()})}\n\n"
                    time.sleep(0.02)  # 50 TPS 左右的打字速度
                
                # 完成
                duration = (datetime.now() - start_time).total_seconds()
                yield f"data: {json.dumps({'type': 'done', 'reply': full_reply, 'duration': duration, 'tool_calls': len(tool_calls)})}\n\n"
                
                logger.info(f"✅ 流式对话完成 - 耗时{duration:.2f}秒，回复{len(full_reply)}字符")
                
            except Exception as e:
                logger.error(f"❌ 流式对话异常：{e}", exc_info=True)
                yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"
        
        return Response(
            stream_with_context(generate()),
            mimetype='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'X-Accel-Buffering': 'no'  # Nginx 不缓冲
            }
        )
        
    except Exception as e:
        logger.error(f"流式 API 错误：{e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)}), 500


@chat_stream_bp.route('/api/chat/stream/test', methods=['GET'])
def test_stream():
    """测试流式接口"""
    def generate():
        for i in range(10):
            yield f"data: {{\"type\": \"content\", \"text\": \"第{i}块\\n\"}}\n\n"
            time.sleep(0.5)
        yield "data: {\"type\": \"done\"}\n\n"
    
    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream'
    )
