"""
归朴 - 配置加载模块

从环境变量加载敏感配置，避免硬编码
"""
import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# 加载 .env 文件
env_path = Path(__file__).parent.parent.parent / '.env'
if env_path.exists():
    load_dotenv(env_path)


class Config:
    """配置管理类"""
    
    # MiniMax API 配置
    MINIMAX_API_KEY: Optional[str] = os.getenv('MINIMAX_API_KEY')
    MINIMAX_GROUP_ID: Optional[str] = os.getenv('MINIMAX_GROUP_ID')
    
    # Mattermost 配置
    MATTERMOST_URL: str = os.getenv('MATTERMOST_URL', 'http://192.168.31.250:8065')
    MATTERMOST_TOKEN: str = os.getenv('MATTERMOST_TOKEN', '')
    MATTERMOST_BOT_USERNAME: str = os.getenv('MATTERMOST_BOT_USERNAME', 'system-bot')
    
    # 飞书配置
    FEISHU_APP_ID: str = os.getenv('FEISHU_APP_ID', '')
    FEISHU_APP_SECRET: str = os.getenv('FEISHU_APP_SECRET', '')
    FEISHU_VERIFICATION_TOKEN: str = os.getenv('FEISHU_VERIFICATION_TOKEN', '')
    
    # 服务器配置
    GUIPU_ENV: str = os.getenv('GUIPU_ENV', 'development')
    GUIPU_WORKSPACE: str = os.getenv('GUIPU_WORKSPACE', '/home/shangguanyun/workspace/return-dev')
    
    # 调试模式
    DEBUG: bool = os.getenv('DEBUG', 'true').lower() == 'true'
    
    @classmethod
    def validate_api_keys(cls) -> bool:
        """验证必要的 API 密钥是否已配置"""
        missing = []
        
        if not cls.MINIMAX_API_KEY:
            missing.append('MINIMAX_API_KEY')
        if not cls.MINIMAX_GROUP_ID:
            missing.append('MINIMAX_GROUP_ID')
        
        if missing:
            raise ValueError(f"缺少必要的 API 密钥：{', '.join(missing)}")
        
        return True
    
    @classmethod
    def get_api_headers(cls) -> dict:
        """获取 API 请求头"""
        cls.validate_api_keys()
        
        return {
            'Authorization': f'Bearer {cls.MINIMAX_API_KEY}',
            'Content-Type': 'application/json'
        }
    
    @classmethod
    def is_production(cls) -> bool:
        """判断是否为生产环境"""
        return cls.GUIPU_ENV == 'production'
    
    @classmethod
    def is_development(cls) -> bool:
        """判断是否为开发环境"""
        return cls.GUIPU_ENV == 'development'


# 导出配置实例
config = Config()
