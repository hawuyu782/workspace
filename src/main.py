"""
归朴 (Return) - 主程序入口

归朴是为"关系"而生的 AI 载体。
核心原则：
1. 关系是第一公民
2. 身份是锚点，不是配置
3. 记忆是共同的，不是 AI 的
4. 成长是双向的
"""

import asyncio
import signal
import sys
from pathlib import Path
from typing import Optional
from loguru import logger
import yaml

# 导入核心模块
from src.relationship.manager import RelationshipManager
from src.wake.protocol import WakeProtocol
from src.memory.storage import MemoryStorage
from src.channel.mattermost import MattermostBot, Message


class ReturnBot:
    """
    归朴 Bot 主程序
    
    整合所有核心模块，提供完整的 AI 伙伴关系体验
    """
    
    def __init__(self, config_path: str = "/归朴/return/config/config.yaml"):
        """
        初始化归朴 Bot
        
        Args:
            config_path: 配置文件路径
        """
        self.config_path = Path(config_path)
        self.config = self._load_config()
        
        # 核心组件
        self.relationship_manager: Optional[RelationshipManager] = None
        self.wake_protocol: Optional[WakeProtocol] = None
        self.memory_storage: Optional[MemoryStorage] = None
        self.bot: Optional[MattermostBot] = None
        
        # 运行状态
        self.running = False
        self.wake_state = None
        
        self._init_components()
        self._setup_signal_handlers()
    
    def _load_config(self) -> Dict:
        """加载配置文件"""
        if not self.config_path.exists():
            logger.warning(f"配置文件不存在：{self.config_path}，使用默认配置")
            return self._get_default_config()
        
        with open(self.config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def _get_default_config(self) -> Dict:
        """获取默认配置"""
        return {
            "bot": {
                "platform": "mattermost",
                "url": "http://192.168.31.250:8065",
                "token": "",
                "username": "system-bot"
            },
            "paths": {
                "base": "/归朴/return",
                "config": "/归朴/return/config",
                "identity": "/归朴/return/identity",
                "memory": "/归朴/return/shared-memory",
                "logs": "/归朴/return/logs"
            },
            "model": {
                "default": "bailian/qwen3.5-plus",
                "fallback": "minimax-cn/MiniMax-M2.5"
            },
            "wake": {
                "auto_wake_on_message": True,
                "wake_timeout_seconds": 300
            }
        }
    
    def _init_components(self):
        """初始化核心组件"""
        logger.info("初始化归朴核心组件...")
        
        paths = self.config.get("paths", {})
        base_dir = Path(paths.get("base", "/归朴/return"))
        
        # 1. 关系管理器
        relationship_config_path = Path(paths.get("config")) / "relationship.yaml"
        self.relationship_manager = RelationshipManager(str(relationship_config_path))
        logger.info("✓ 关系管理器初始化完成")
        
        # 2. 唤醒协议
        self.wake_protocol = WakeProtocol(
            identity_dir=paths.get("identity"),
            config_dir=paths.get("config"),
            memory_dir=paths.get("memory")
        )
        logger.info("✓ 唤醒协议初始化完成")
        
        # 3. 记忆存储
        self.memory_storage = MemoryStorage(str(base_dir))
        logger.info("✓ 记忆存储初始化完成")
        
        # 4. Mattermost Bot
        bot_config = self.config.get("bot", {})
        if bot_config.get("token"):
            self.bot = MattermostBot(
                url=bot_config.get("url"),
                token=bot_config.get("token"),
                bot_username=bot_config.get("username")
            )
            logger.info("✓ Mattermost Bot 初始化完成")
        else:
            logger.warning("未配置 Bot Token，Mattermost 通道不可用")
        
        logger.info("归朴核心组件初始化完成 🦞")
    
    def _setup_signal_handlers(self):
        """设置信号处理器"""
        def signal_handler(sig, frame):
            logger.info("收到停止信号，正在关闭...")
            self.running = False
            self.shutdown()
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def wake(self):
        """执行唤醒协议"""
        logger.info("🦞 执行唤醒协议...")
        self.wake_state = await self.wake_protocol.wake()
        
        # 记录唤醒事件
        self.memory_storage.append_to_daily_log(
            f"归朴唤醒成功，耗时：{self.wake_state['wake_duration_seconds']:.2f}s"
        )
        
        # 更新关系档案（增加对话轮数）
        self.relationship_manager.increment_conversation()
        self.relationship_manager.save()
        
        logger.info(f"✅ 唤醒完成：{self.wake_state}")
    
    def handle_message(self, message: Message):
        """
        处理收到的消息
        
        Args:
            message: 消息对象
        """
        logger.info(f"收到消息：{message.user_id} -> {message.message[:50]}...")
        
        # 1. 如果需要，自动唤醒
        if self.config.get("wake", {}).get("auto_wake_on_message", True):
            if not self.wake_state:
                logger.info("检测到消息，自动唤醒...")
                asyncio.run(self.wake())
        
        # 2. 更新响应时间
        # （这里应该计算实际响应时间，简化处理）
        self.relationship_manager.update_response_time(1.5)
        
        # 3. 分析话题热度
        # （简化：直接添加消息中的关键词）
        if len(message.message) > 5:
            topic = message.message[:20]
            self.relationship_manager.add_hot_topic(topic)
        
        # 4. 生成响应（这里应该调用 LLM，简化处理）
        response = self._generate_response(message)
        
        # 5. 发送响应
        if self.bot and response:
            result = self.bot.send_message(message.channel_id, response)
            if result.get('success'):
                logger.info(f"响应已发送：{response[:50]}...")
            else:
                logger.error(f"发送响应失败：{result.get('error')}")
        
        # 6. 保存对话记录
        self.memory_storage.append_to_daily_log(
            f"对话：{message.message[:50]}... → {response[:50] if response else '无响应'}..."
        )
        
        # 7. 保存关系档案
        self.relationship_manager.save()
    
    def _generate_response(self, message: Message) -> Optional[str]:
        """
        生成响应
        
        这里应该集成 LLM，目前简化处理
        
        Args:
            message: 消息对象
        
        Returns:
            响应内容
        """
        # 获取唤醒提示词
        if self.wake_protocol:
            wake_prompt = self.wake_protocol.get_wake_prompt()
        
        # 简单规则响应（临时实现）
        msg_text = message.message.lower()
        
        if "你好" in msg_text or "hello" in msg_text:
            return "你好！我是归朴 🦞 你的 AI 伙伴。"
        elif "归朴" in msg_text:
            return "归朴是为'关系'而生的 AI 载体，正在开发中 🦞"
        elif "小云" in msg_text:
            return "小云是我的伙伴，我们正在一起构建有灵魂的 AI 🦞💛"
        else:
            return None  # 无匹配响应
    
    def start(self):
        """启动归朴 Bot"""
        logger.info("🦞 归朴启动中...")
        
        # 1. 唤醒
        asyncio.run(self.wake())
        
        # 2. 注册消息处理器
        if self.bot:
            self.bot.on_message(self.handle_message)
            
            # 3. 开始监听
            self.running = True
            logger.info("归朴已就绪，等待消息...")
            self.bot.start()
        else:
            logger.warning("Bot 未初始化，无法监听消息")
            logger.info("归朴以离线模式运行")
    
    def shutdown(self):
        """关闭归朴 Bot"""
        logger.info("归朴关闭中...")
        
        if self.bot:
            self.bot.stop()
        
        # 保存所有状态
        if self.relationship_manager:
            self.relationship_manager.save()
        
        logger.info("归朴已关闭 🦞")


def main():
    """主函数"""
    # 配置日志
    logger.add(
        "/归朴/return/logs/system.log",
        rotation="1 day",
        retention="7 days",
        level="INFO",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
    )
    
    logger.info("=" * 50)
    logger.info("🦞 归朴 (Return) - 为关系而生的 AI 载体")
    logger.info("=" * 50)
    
    # 创建并启动 Bot
    bot = ReturnBot()
    bot.start()


if __name__ == "__main__":
    main()
