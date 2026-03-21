"""
归朴 - 配置加载模块（支持多环境）

从环境变量加载敏感配置，避免硬编码
"""
import os
import re
from pathlib import Path
from typing import Optional, Dict, Any
from dotenv import load_dotenv
import yaml

# 加载 .env 文件
env_path = Path(__file__).parent.parent / '.env'
if env_path.exists():
    load_dotenv(env_path)


def interpolate_env_vars(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    递归替换配置中的环境变量
    
    支持格式：${ENV_VAR} 或 ${ENV_VAR:-default}
    """
    def replace_value(value):
        if isinstance(value, str):
            # 匹配 ${VAR} 或 ${VAR:-default}
            pattern = r'\$\{([^}:]+)(?::-([^}]*))?\}'
            match = re.match(pattern, value)
            if match and match.group(0) == value:
                env_var = match.group(1)
                default = match.group(2) or ''
                return os.getenv(env_var, default)
            return value
        elif isinstance(value, dict):
            return {k: replace_value(v) for k, v in value.items()}
        elif isinstance(value, list):
            return [replace_value(item) for item in value]
        return value
    
    return replace_value(config)


class Config:
    """配置管理类（支持多环境）"""
    
    _instance = None
    _config = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._config is None:
            self._config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        # 从环境变量获取环境名称
        env = os.getenv('GUIPU_ENV', 'development')
        
        # 确定配置文件路径
        # 配置目录在 /归朴/return/config/
        config_dir = Path(__file__).parent.parent.parent / 'config'
        config_file = config_dir / f'{env}.yaml'
        
        if not config_file.exists():
            # 如果环境配置文件不存在，使用默认配置
            config_file = config_dir / 'default.yaml'
            if not config_file.exists():
                raise FileNotFoundError(f"配置文件不存在：{config_file}")
        
        # 加载 YAML 配置
        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        # 替换环境变量
        config = interpolate_env_vars(config)
        
        return config
    
    def get(self, key: str, default=None) -> Any:
        """获取配置项（支持点号分隔）"""
        keys = key.split('.')
        value = self._config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value
    
    def get_all(self) -> Dict[str, Any]:
        """获取所有配置"""
        return self._config.copy()
    
    @property
    def environment(self) -> str:
        """获取当前环境"""
        return os.getenv('GUIPU_ENV', 'development')
    
    @property
    def is_production(self) -> bool:
        """判断是否为生产环境"""
        return self.environment == 'production'
    
    @property
    def is_development(self) -> bool:
        """判断是否为开发环境"""
        return self.environment == 'development'
    
    # MiniMax API 配置
    @property
    def minimax_api_key(self) -> Optional[str]:
        return self.get('minimax.api_key')
    
    @property
    def minimax_group_id(self) -> Optional[str]:
        return self.get('minimax.group_id')
    
    @property
    def minimax_endpoint(self) -> str:
        return self.get('minimax.endpoint', 'https://api.minimaxi.com/v1/text/chatcompletion_v2')
    
    @property
    def minimax_model(self) -> str:
        return self.get('minimax.model', 'MiniMax-M2.7')
    
    # 频率限制配置
    @property
    def rate_limit_enabled(self) -> bool:
        return self.get('rate_limit.enabled', False)
    
    @property
    def rate_limit_per_minute(self) -> int:
        return self.get('rate_limit.requests_per_minute', 100)
    
    @property
    def rate_limit_per_hour(self) -> int:
        return self.get('rate_limit.requests_per_hour', 1000)
    
    # 日志配置
    @property
    def log_level(self) -> str:
        return self.get('logging.level', 'INFO')
    
    @property
    def log_file(self) -> str:
        return self.get('logging.file', 'logs/app.log')
    
    # 服务器配置
    @property
    def server_host(self) -> str:
        return self.get('server.host', 'localhost')
    
    @property
    def server_port(self) -> int:
        return self.get('server.port', 5000)
    
    def validate_api_keys(self) -> bool:
        """验证必要的 API 密钥是否已配置"""
        missing = []
        
        if not self.minimax_api_key:
            missing.append('MINIMAX_API_KEY')
        if not self.minimax_group_id:
            missing.append('MINIMAX_GROUP_ID')
        
        if missing:
            raise ValueError(f"缺少必要的 API 密钥：{', '.join(missing)}")
        
        return True
    
    def get_api_headers(self) -> dict:
        """获取 API 请求头"""
        self.validate_api_keys()
        
        return {
            'Authorization': f'Bearer {self.minimax_api_key}',
            'Content-Type': 'application/json'
        }


# 导出配置实例
config = Config()
