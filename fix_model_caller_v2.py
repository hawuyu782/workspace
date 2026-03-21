#!/usr/bin/env python3
"""
重写 model_caller.py 的 _call_api_stream 函数

修复 try-except 块结构错误
"""

NEW_FUNCTION = '''
def _call_api_stream(
    messages: List[Dict],
    tools: Optional[List] = None
) -> Tuple[str, List[Dict], Dict]:
    """
    流式调用 MiniMax API（核心改造）
    
    改造点：
    1. stream=True（流式传输）
    2. temperature=1.0（官方推荐）
    3. 完整保存模型返回元数据
    4. 详细日志记录
    
    Returns:
        (回复文本，工具调用列表，调用元数据)
    """
    # ✅ 重试机制
    max_retries = 3
    retry_delay = 1.0
    last_error = None
    
    for attempt in range(max_retries):
        try:
            call_start = datetime.now()
            logger.info(f"📡 开始流式调用 MiniMax API (尝试 {attempt+1}/{max_retries}) - messages={len(messages)}条")
            
            # P1 错误处理：添加请求 ID 便于追踪
            request_id = f"req_{datetime.now().strftime('%Y%m%d%H%M%S')}_{id(messages)}"
            logger.debug(f"📝 请求 ID: {request_id}")
            
            response = requests.post(
                'https://api.minimaxi.com/v1/text/chatcompletion_v2',
                headers=headers,
                json=payload,
                stream=True,
                timeout=120
            )
            
            logger.info(f"📥 API 响应状态：{response.status_code}")
            
            # P1 错误处理：检查 HTTP 状态码
            if response.status_code == 401:
                logger.error(f"❌ API 认证失败 (401) - 请求 ID: {request_id}")
                return "❌ API 密钥无效，请检查配置", [], {}
            elif response.status_code == 429:
                logger.warning(f"⚠️ 触发限流 (429) - 请求 ID: {request_id}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay * (2 ** attempt))
                    continue
                return "⚠️ 触发限流，请稍后重试", [], {}
            elif response.status_code == 500:
                logger.error(f"❌ 服务器内部错误 (500) - 请求 ID: {request_id}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay * (2 ** attempt))
                    continue
                return "❌ 服务器错误，请稍后重试", [], {}
            elif response.status_code != 200:
                logger.error(f"❌ MiniMax API 错误：{response.status_code} - 请求 ID: {request_id}")
                return f"⚠️ API 调用失败：{response.status_code}", [], {}
            
            # 流式处理
            full_content = ""
            tool_calls = []
            last_message = None
            chunk_count = 0
            reasoning_content = ""
            
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    
                    if line_str.startswith('data: '):
                        data_str = line_str[6:]
                        if data_str.strip() == '[DONE]':
                            break
                        
                        try:
                            data = json.loads(data_str)
                            choice = data.get('choices', [{}])[0]
                            
                            if 'delta' in choice:
                                delta = choice['delta']
                                chunk_count += 1
                                
                                if 'content' in delta and delta['content']:
                                    full_content += delta['content']
                                
                                if 'reasoning_content' in delta and delta['reasoning_content']:
                                    reasoning_content += delta['reasoning_content']
                            
                            if 'message' in choice:
                                last_message = choice['message']
                                if 'tool_calls' in last_message and last_message['tool_calls']:
                                    for tc in last_message['tool_calls']:
                                        tool_calls.append({
                                            'id': tc['id'],
                                            'type': 'function',
                                            'function': {
                                                'name': tc['function']['name'],
                                                'arguments': tc['function']['arguments']
                                            }
                                        })
                                    logger.info(f"🔧 模型返回工具调用：{len(tool_calls)} 个")
                                
                                if 'usage' in data:
                                    usage = data['usage']
                                    call_metadata['total_tokens'] = usage.get('total_tokens', 0)
                                    call_metadata['reasoning_tokens'] = usage.get(
                                        'completion_tokens_details', {}
                                    ).get('reasoning_tokens', 0)
                            
                            if 'base_resp' in data:
                                base_resp = data['base_resp']
                                status_code = base_resp.get('status_code', 0)
                                if status_code != 0:
                                    status_msg = base_resp.get('status_msg', '未知错误')
                                    logger.error(f"❌ MiniMax 错误码 {status_code}: {status_msg}")
                                    
                                    if status_code == 1008:
                                        return "❌ 余额不足，请充值", [], {}
                                    elif status_code == 1002:
                                        return "⚠️ 触发限流，请稍后重试", [], {}
                                    elif status_code == 1004:
                                        return "❌ API Key 无效", [], {}
                                    elif status_code == 1039:
                                        return "❌ Token 超出限制", [], {}
                        
                        except json.JSONDecodeError as e:
                            logger.warning(f"⚠️ JSON 解析失败：{e}")
                            continue
            
            call_duration = (datetime.now() - call_start).total_seconds()
            
            logger.info(f"✅ 流式调用完成 - 耗时{call_duration:.2f}秒")
            
            call_metadata = {
                'duration_seconds': call_duration,
                'chunk_count': chunk_count,
                'reasoning_length': len(reasoning_content),
                'content_length': len(full_content),
                'tool_calls_count': len(tool_calls),
                'full_message': last_message,
                'total_tokens': 0,
                'reasoning_tokens': 0,
                'request_id': request_id
            }
            
            if not full_content or len(full_content.strip()) < 5:
                logger.warning(f"⚠️ 模型返回空内容或太短！")
                full_content = "🦞 我收到你的消息了，但思考过程出了点问题～让我再试试！"
            
            full_content = filter_model_output(full_content)
            
            return full_content, tool_calls, call_metadata
            
        except requests.Timeout:
            last_error = "请求超时"
            logger.warning(f"⚠️ 请求超时 (尝试 {attempt+1}/{max_retries})")
            if attempt < max_retries - 1:
                time.sleep(retry_delay * (2 ** attempt))
                continue
            logger.error("⏱️ 模型调用超时（120 秒），重试耗尽")
            return "⏱️ 请求超时，请稍后再试", [], {}
        except requests.ConnectionError:
            last_error = "网络连接失败"
            logger.warning(f"🔌 网络连接失败 (尝试 {attempt+1}/{max_retries})")
            if attempt < max_retries - 1:
                time.sleep(retry_delay * (2 ** attempt))
                continue
            logger.error("❌ 网络连接失败，重试耗尽")
            return "🔌 网络连接失败，请检查网络", [], {}
        except Exception as e:
            last_error = str(e)
            logger.error(f"❌ 模型调用异常：{str(e)}", exc_info=True)
            return f"⚠️ 模型调用异常：{str(e)}", [], {}
    
    logger.error(f"❌ 所有重试都失败：{last_error}")
    return f"⚠️ 服务暂时不可用：{last_error}", [], {}
'''

print('✅ 新函数已生成')
