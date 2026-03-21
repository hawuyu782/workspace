"""
归朴 - 配置加载器

支持：
1. YAML 配置文件
2. 环境变量覆盖
3. 配置验证
4. 热重载
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional, List
from loguru import logger
from datetime import datetime


class ConfigLoader:
    """
    配置加载器
    
    单例模式，管理所有配置。
    """
    
    _instance: Optional['ConfigLoader'] = None
    _config: Dict[str, Any] = {}
    _last_loaded: Optional[datetime] = None
    
    def __new__(cls) -> 'ConfigLoader':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def load(self, config_file: Path) -> Dict[str, Any]:
        """
        加载配置文件
        
        Args:
            config_file: 配置文件路径
        
        Returns:
            配置字典
        """
        if not config_file.exists():
            logger.error(f"配置文件不存在：{config_file}")
            return {}
        
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                self._config = yaml.safe_load(f)
            
            # 应用环境变量覆盖
            self._apply_env_overrides()
            
            # 验证配置
            self._validate()
            
            self._last_loaded = datetime.now()
            logger.info(f"配置已加载：{config_file}")
            logger.debug(f"可用通道：{self.get_enabled_channels()}")
            
            return self._config
        
        except Exception as e:
            logger.error(f"加载配置失败：{e}")
            return {}
    
    def _apply_env_overrides(self) -> None:
        """
        应用环境变量覆盖
        
        根据 env_mapping 将环境变量应用到配置中
        """
        env_mapping = self._config.get('env_mapping', {})
        
        for env_var, config_path in env_mapping.items():
            env_value = os.getenv(env_var)
            if env_value:
                # 解析路径（如 "channels.mattermost.auth.password"）
                keys = config_path.split('.')
                
                # 导航到目标位置
                current = self._config
                for key in keys[:-1]:
                    if key not in current:
                        current[key] = {}
                    current = current[key]
                
                # 设置值
                current[keys[-1]] = env_value
                logger.debug(f"配置已覆盖：{config_path} = {env_var}")
    
    def _validate(self) -> None:
        """
        验证配置
        
        检查必需的配置项是否存在
        """
        # 检查 channels 部分
        if 'channels' not in self._config:
            logger.warning("配置中缺少 'channels' 部分")
            return
        
        # 验证每个启用的通道
        enabled = self.get_enabled_channels()
        for channel_name in enabled:
            if channel_name not in self._config['channels']:
                logger.error(f"通道已启用但配置缺失：{channel_name}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值
        
        Args:
            key: 配置键（支持点号分隔，如 "channels.mattermost.enabled"）
            default: 默认值
        
        Returns:
            配置值
        """
        keys = key.split('.')
        current = self._config
        
        for k in keys:
            if isinstance(current, dict) and k in current:
                current = current[k]
            else:
                return default
        
        return current
    
    def get_channel_config(self, channel_name: str) -> Optional[Dict[str, Any]]:
        """
        获取通道配置
        
        Args:
            channel_name: 通道名称
        
        Returns:
            通道配置字典
        """
        channels = self._config.get('channels', {})
        return channels.get(channel_name.lower())
    
    def get_enabled_channels(self) -> List[str]:
        """
        获取所有启用的通道
        
        Returns:
            通道名称列表
        """
        global_config = self._config.get('global', {})
        enabled = global_config.get('enabled_channels', [])
        
        # 过滤实际启用的通道
        result = []
        for name in enabled:
            channel_config = self.get_channel_config(name)
            if channel_config and channel_config.get('enabled', True):
                result.append(name)
        
        return result
    
    def get_default_channel(self) -> str:
        """
        获取默认通道
        
        Returns:
            默认通道名称
        """
        global_config = self._config.get('global', {})
        return global_config.get('default_channel', 'mattermost')
    
    def reload(self) -> bool:
        """
        重新加载配置
        
        Returns:
            是否成功
        """
        # 这里可以添加文件监控和自动重载
        logger.info("配置重载功能待实现")
        return False
    
    def get_last_loaded(self) -> Optional[datetime]:
        """
        获取最后加载时间
        
        Returns:
            加载时间
        """
        return self._last_loaded


# 全局配置加载器实例
config_loader = ConfigLoader()


def load_config(config_file: Optional[Path] = None) -> Dict[str, Any]:
    """
    加载配置的便捷函数
    
    Args:
        config_file: 配置文件路径，默认为 config/channels.yaml
    
    Returns:
        配置字典
    """
    if config_file is None:
        config_file = Path(__file__).parent.parent / 'config' / 'channels.yaml'
    
    return config_loader.load(config_file)


def get_config(key: str, default: Any = None) -> Any:
    """
    获取配置的便捷函数
    
    Args:
        key: 配置键
        default: 默认值
    
    Returns:
        配置值
    """
    return config_loader.get(key, default)


def get_channel_config(channel_name: str) -> Optional[Dict[str, Any]]:
    """
    获取通道配置的便捷函数
    
    Args:
        channel_name: 通道名称
    
    Returns:
        通道配置字典
    """
    return config_loader.get_channel_config(channel_name)
