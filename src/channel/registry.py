"""
归朴 - 通道注册表和插件加载器

支持通道的自动发现和注册，实现插件化架构。

使用方法：
```python
from channel.registry import ChannelRegistry, load_plugins

# 加载所有插件
load_plugins()

# 创建通道
channel = ChannelRegistry.create('mattermost', config)

# 列出所有可用通道
available = ChannelRegistry.list_channels()
```
"""

import importlib
import pkgutil
from pathlib import Path
from typing import Dict, Type, List, Optional, Any
from loguru import logger

from .base import BaseChannel


class ChannelRegistry:
    """
    通道注册表
    
    单例模式，管理所有已注册的通道类。
    """
    
    _instance: Optional['ChannelRegistry'] = None
    _channels: Dict[str, Type[BaseChannel]] = {}
    
    def __new__(cls) -> 'ChannelRegistry':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    @classmethod
    def register(cls, name: str, channel_class: Type[BaseChannel]) -> None:
        """
        注册通道类
        
        Args:
            name: 通道名称（如 'mattermost', 'feishu', 'webchat'）
            channel_class: 通道类（必须是 BaseChannel 的子类）
        """
        if not issubclass(channel_class, BaseChannel):
            raise TypeError(f"{channel_class} 必须继承 BaseChannel")
        
        cls._channels[name.lower()] = channel_class
        logger.info(f"通道已注册：{name} -> {channel_class.__name__}")
    
    @classmethod
    def create(cls, name: str, config: Dict[str, Any]) -> Optional[BaseChannel]:
        """
        创建通道实例
        
        Args:
            name: 通道名称
            config: 通道配置
        
        Returns:
            通道实例，如果通道未注册则返回 None
        """
        name = name.lower()
        if name not in cls._channels:
            logger.warning(f"通道未注册：{name}")
            logger.info(f"可用通道：{cls.list_channels()}")
            return None
        
        channel_class = cls._channels[name]
        try:
            channel = channel_class(config)
            logger.info(f"通道已创建：{name}")
            return channel
        except Exception as e:
            logger.error(f"创建通道失败：{name} - {e}")
            return None
    
    @classmethod
    def list_channels(cls) -> List[str]:
        """
        列出所有已注册的通道
        
        Returns:
            通道名称列表
        """
        return list(cls._channels.keys())
    
    @classmethod
    def is_available(cls, name: str) -> bool:
        """
        检查通道是否可用
        
        Args:
            name: 通道名称
        
        Returns:
            是否可用
        """
        return name.lower() in cls._channels
    
    @classmethod
    def clear(cls) -> None:
        """
        清空所有注册（用于测试）
        """
        cls._channels.clear()
        logger.info("通道注册表已清空")


def load_plugins(plugin_dir: Optional[Path] = None) -> int:
    """
    加载所有通道插件
    
    自动扫描 plugin_dir 目录下的所有 Python 文件，
    导入并注册其中的通道类。
    
    Args:
        plugin_dir: 插件目录，默认为 src/channel/
    
    Returns:
        加载的插件数量
    """
    if plugin_dir is None:
        plugin_dir = Path(__file__).parent
    
    loaded_count = 0
    
    # 扫描目录
    for module_info in pkgutil.iter_modules([str(plugin_dir)]):
        # 跳过基类和注册表
        if module_info.name in ['base', 'registry', '__init__']:
            continue
        
        # 导入模块
        try:
            module = importlib.import_module(f'.{module_info.name}', package='channel')
            
            # 查找通道类
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                
                # 检查是否是通道类
                if (isinstance(attr, type) and 
                    issubclass(attr, BaseChannel) and 
                    attr is not BaseChannel):
                    
                    # 自动注册（使用类名小写作为通道名）
                    channel_name = attr_name.replace('Channel', '').lower()
                    ChannelRegistry.register(channel_name, attr)
                    loaded_count += 1
                    logger.info(f"插件已加载：{module_info.name}.{attr_name}")
        
        except Exception as e:
            logger.error(f"加载插件失败：{module_info.name} - {e}")
    
    logger.info(f"共加载 {loaded_count} 个通道插件")
    return loaded_count


def load_channel_from_config(channel_name: str, config_file: Optional[Path] = None) -> Optional[BaseChannel]:
    """
    从配置文件加载通道
    
    Args:
        channel_name: 通道名称
        config_file: 配置文件路径，默认为 config/{channel_name}.yaml
    
    Returns:
        通道实例
    """
    import yaml
    
    if config_file is None:
        config_file = Path(__file__).parent.parent / 'config' / f'{channel_name}.yaml'
    
    if not config_file.exists():
        logger.error(f"配置文件不存在：{config_file}")
        return None
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        return ChannelRegistry.create(channel_name, config)
    
    except Exception as e:
        logger.error(f"加载通道配置失败：{channel_name} - {e}")
        return None
