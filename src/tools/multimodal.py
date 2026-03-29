"""
归朴 - MiniMax 多模态工具

支持语音合成、图片生成、音乐生成、视频生成
API 文档：https://platform.minimaxi.com
"""

import os
import requests
import base64
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime
from loguru import logger


# ===== 配置 =====
MINIMAX_API_KEY = os.getenv('MINIMAX_API_KEY', '')
API_BASE = 'https://api.minimaxi.com'  # 中国大陆服务

# 输出目录
OUTPUT_BASE = Path('/归朴/return/minimax-output')


# ===== 语音合成（Speech 2.8） =====

def speech_generate(
    text: str,
    voice_id: str = 'female-chengshu',
    emotion: str = 'calm',
    speed: float = 1.0,
    vol: float = 1.0,
    output_filename: Optional[str] = None,
    save_to_file: bool = True
) -> Dict[str, Any]:
    """
    语音合成（Speech 2.8）
    
    Args:
        text: 要合成的文本（最长 10000 字符）
        voice_id: 音色 ID（默认：female-chengshu 成熟女声）
        emotion: 情绪（happy/sad/angry/calm/fluent 等）
        speed: 语速（0.5-2，默认 1.0）
        vol: 音量（0-10，默认 1.0）
        output_filename: 输出文件名（可选）
        save_to_file: 是否保存到文件（默认 True）
    
    Returns:
        {
            'success': bool,
            'audio_path': str,  # 本地文件路径
            'audio_url': str,   # 飞书发送用（如果有）
            'duration_ms': int, # 音频时长（毫秒）
            'characters': int,  # 计费字符数
            'error': str
        }
    """
    logger.info(f"语音合成开始：{text[:50]}...")
    
    result = {
        'success': False,
        'audio_path': '',
        'audio_url': '',
        'duration_ms': 0,
        'characters': 0,
        'error': ''
    }
    
    if not MINIMAX_API_KEY:
        result['error'] = 'MINIMAX_API_KEY 未配置'
        logger.error(result['error'])
        return result
    
    # API 端点
    url = f'{API_BASE}/v1/t2a_v2'
    
    # 请求参数
    payload = {
        'model': 'speech-2.8-hd',
        'text': text,
        'stream': False,
        'voice_setting': {
            'voice_id': voice_id,
            'speed': speed,
            'vol': vol,
            'pitch': 0,
            'emotion': emotion
        },
        'audio_setting': {
            'sample_rate': 32000,
            'bitrate': 128000,
            'format': 'mp3',
            'channel': 1
        },
        'output_format': 'hex',  # 返回 hex 编码
        'subtitle_enable': False
    }
    
    # 请求头
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {MINIMAX_API_KEY}'
    }
    
    try:
        # 发送请求
        response = requests.post(url, json=payload, headers=headers, timeout=60)
        response.raise_for_status()
        api_result = response.json()
        
        # 检查状态码
        if api_result.get('base_resp', {}).get('status_code') != 0:
            result['error'] = api_result.get('base_resp', {}).get('status_msg', '未知错误')
            logger.error(f"语音合成失败：{result['error']}")
            return result
        
        # 提取音频数据
        audio_hex = api_result.get('data', {}).get('audio', '')
        if not audio_hex:
            result['error'] = '未返回音频数据'
            logger.error(result['error'])
            return result
        
        # 解码音频
        audio_data = bytes.fromhex(audio_hex)
        
        # 获取附加信息
        extra_info = api_result.get('extra_info', {})
        result['duration_ms'] = extra_info.get('audio_length', 0)
        result['characters'] = extra_info.get('usage_characters', 0)
        
        # 保存文件
        if save_to_file:
            if not output_filename:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                output_filename = f'{timestamp}_speech.mp3'
            
            output_dir = OUTPUT_BASE / 'speech'
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = output_dir / output_filename
            
            with open(output_path, 'wb') as f:
                f.write(audio_data)
            
            result['audio_path'] = str(output_path)
            logger.info(f"语音文件已保存：{result['audio_path']}")
        
        result['success'] = True
        logger.info(f"语音合成成功：时长{result['duration_ms']}ms, 字符{result['characters']}")
        
    except requests.exceptions.RequestException as e:
        result['error'] = f'API 请求失败：{str(e)}'
        logger.error(result['error'])
    except Exception as e:
        result['error'] = f'语音合成失败：{str(e)}'
        logger.error(result['error'], exc_info=True)
    
    return result


# ===== 图片生成（Image 01） =====

def image_generate(
    prompt: str,
    aspect_ratio: str = '16:9',
    style: Optional[str] = None,
    n: int = 1,
    output_filename: Optional[str] = None,
    save_to_file: bool = True
) -> Dict[str, Any]:
    """
    图片生成（Image 01）
    
    Args:
        prompt: 图片描述（最长 1500 字符）
        aspect_ratio: 宽高比（1:1, 16:9, 9:16, 4:3, 3:2, 2:3, 3:4）
        style: 画风（仅 image-01-live 支持：漫画/元气/中世纪/水彩）
        n: 生成数量（1-9，默认 1）
        output_filename: 输出文件名（可选）
        save_to_file: 是否保存到文件（默认 True）
    
    Returns:
        {
            'success': bool,
            'image_paths': List[str],  # 本地文件路径列表
            'image_urls': List[str],   # 图片 URL 列表
            'count': int,              # 成功生成数量
            'error': str
        }
    """
    logger.info(f"图片生成开始：{prompt[:50]}...")
    
    result = {
        'success': False,
        'image_paths': [],
        'image_urls': [],
        'count': 0,
        'error': ''
    }
    
    if not MINIMAX_API_KEY:
        result['error'] = 'MINIMAX_API_KEY 未配置'
        logger.error(result['error'])
        return result
    
    # API 端点
    url = f'{API_BASE}/v1/image_generation'
    
    # 请求参数
    payload = {
        'model': 'image-01',
        'prompt': prompt,
        'aspect_ratio': aspect_ratio,
        'response_format': 'url',  # 返回 URL
        'n': n,
        'prompt_optimizer': True  # 自动优化 prompt
    }
    
    # 添加画风设置（仅 image-01-live 支持）
    if style and payload['model'] == 'image-01-live':
        payload['style'] = {
            'style_type': style,
            'style_weight': 0.8
        }
    
    # 请求头
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {MINIMAX_API_KEY}'
    }
    
    try:
        # 发送请求
        response = requests.post(url, json=payload, headers=headers, timeout=120)
        response.raise_for_status()
        api_result = response.json()
        
        # 检查状态码
        if api_result.get('base_resp', {}).get('status_code') != 0:
            result['error'] = api_result.get('base_resp', {}).get('status_msg', '未知错误')
            logger.error(f"图片生成失败：{result['error']}")
            return result
        
        # 提取图片 URL
        image_urls = api_result.get('data', {}).get('image_urls', [])
        if not image_urls:
            result['error'] = '未返回图片 URL'
            logger.error(result['error'])
            return result
        
        result['image_urls'] = image_urls
        result['count'] = len(image_urls)
        
        # 保存图片
        if save_to_file:
            output_dir = OUTPUT_BASE / 'images'
            output_dir.mkdir(parents=True, exist_ok=True)
            
            for i, img_url in enumerate(image_urls):
                if not output_filename:
                    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                    output_filename = f'{timestamp}_image_{i+1}.jpg'
                
                # 下载图片
                img_response = requests.get(img_url, timeout=30)
                img_response.raise_for_status()
                
                output_path = output_dir / output_filename
                with open(output_path, 'wb') as f:
                    f.write(img_response.content)
                
                result['image_paths'].append(str(output_path))
                logger.info(f"图片已保存：{output_path}")
        
        result['success'] = True
        logger.info(f"图片生成成功：{result['count']}张")
        
    except requests.exceptions.RequestException as e:
        result['error'] = f'API 请求失败：{str(e)}'
        logger.error(result['error'])
    except Exception as e:
        result['error'] = f'图片生成失败：{str(e)}'
        logger.error(result['error'], exc_info=True)
    
    return result


# ===== 工具注册（在 registry.py 中调用） =====

def register_multimodal_tools():
    """注册多模态工具"""
    from .registry import register_tool
    
    # 注册语音合成工具
    register_tool(
        name='speech_generate',
        func=speech_generate,
        description='语音合成（Speech 2.8）- 将文本转换为语音，支持多种音色和情绪',
        requires_trust=True,
        trust_threshold=5
    )
    
    # 注册图片生成工具
    register_tool(
        name='image_generate',
        func=image_generate,
        description='图片生成（Image 01）- 根据文本描述生成图片，支持多种画风和比例',
        requires_trust=True,
        trust_threshold=5
    )
    
    logger.info('多模态工具已注册：speech_generate, image_generate')


# ===== 使用示例 =====

if __name__ == '__main__':
    # 测试语音合成
    print('测试语音合成...')
    result = speech_generate(
        text='小云，今天是我们的纪念日，谢谢你一直以来的信任。',
        voice_id='female-chengshu',
        emotion='calm'
    )
    print(f'语音合成结果：{result}')
    
    # 测试图片生成
    print('\n测试图片生成...')
    result = image_generate(
        prompt='赛博朋克风格的城市夜景，霓虹灯闪烁，16:9 比例',
        aspect_ratio='16:9'
    )
    print(f'图片生成结果：{result}')
