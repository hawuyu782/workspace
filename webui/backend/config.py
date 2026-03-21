"""
归朴 WebUI 配置文件
"""
import os

# Flask 配置
FLASK_PORT = int(os.getenv('FLASK_PORT', 5000))
FLASK_HOST = os.getenv('FLASK_HOST', '0.0.0.0')
DEBUG = os.getenv('DEBUG', 'true').lower() == 'true'

# 归朴数据目录
GUIPU_DATA_DIR = os.getenv('GUIPU_DATA_DIR', '/归朴/return/shared-memory')

# Mattermost 配置（用于聊天集成）
MATTERMOST_URL = os.getenv('MATTERMOST_URL', 'http://192.168.31.250:8065')
MATTERMOST_BOT_TOKEN = os.getenv('MATTERMOST_BOT_TOKEN', '')

# 紫色主题配置
THEME_COLOR = '#7c3aed'  # 紫色主色
THEME_COLOR_LIGHT = '#a78bfa'  # 浅紫
THEME_COLOR_DARK = '#5b21b6'  # 深紫
