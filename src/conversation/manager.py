"""
归朴 - 对话管理器

对话是关系的载体。
对话管理器负责分类、处理、存档所有对话。

核心理念：
1. 对话分类是灵活的，支持热更新
2. 谈心触发是自然的，不死板
3. 对话上下文是连续的，不是孤立的
"""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any, Callable
from enum import Enum
import yaml
import re
from loguru import logger


class ConversationType(Enum):
    """对话类型枚举"""
    DAILY = "daily"  # 日常对话
    HEART_TO_HEART = "heart_to_heart"  # 谈心
    DECISION = "decision"  # 决策讨论
    TECHNICAL = "technical"  # 技术咨询
    CREATIVE = "creative"  # 创意讨论
    DESIGN = "design"  # 设计讨论
    CUSTOM = "custom"  # 自定义


@dataclass
class ConversationContext:
    """对话上下文"""
    conversation_id: str
    conversation_type: ConversationType
    start_time: datetime
    last_activity: datetime
    messages: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # 谈心模式特有
    is_heart_to_heart: bool = False
    heart_to_heart_title: Optional[str] = None
    
    # 决策讨论特有
    requires_confirm: bool = False
    confirmed: bool = False
    
    # 子代理协作
    subagent_spawned: Optional[str] = None  # 子代理标签


class ConversationManager:
    """
    对话管理器
    
    职责：
    1. 对话分类（支持热更新）
    2. 谈心触发（灵活方式）
    3. 对话上下文管理
    4. 对话历史存档
    """
    
    def __init__(self, config_path: str = "/归朴/return/config/categories.yaml"):
        """
        初始化对话管理器
        
        Args:
            config_path: 分类配置文件路径
        """
        self.config_path = Path(config_path)
        self.categories: Dict[str, Dict] = {}
        self.active_conversations: Dict[str, ConversationContext] = {}
        self.conversation_history: List[Dict[str, Any]] = []
        
        self._load_categories()
    
    def _load_categories(self):
        """加载分类配置"""
        if not self.config_path.exists():
            logger.warning(f"分类配置不存在：{self.config_path}，创建默认配置")
            self._create_default_categories()
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.categories = yaml.safe_load(f)
            logger.info(f"对话分类配置加载完成：{len(self.categories)} 个分类")
        except Exception as e:
            logger.error(f"加载分类配置失败：{e}")
            self._create_default_categories()
    
    def _create_default_categories(self):
        """创建默认分类配置"""
        default_categories = {
            "daily": {
                "name": "日常对话",
                "keywords": ["你好", "在吗", "今天", "早上好", "晚上好"],
                "model": "bailian/qwen3.5-plus",
                "record_full": False
            },
            "heart_to_heart": {
                "name": "谈心",
                "keywords": ["谈心", "聊聊心里话", "深度聊聊", "谈心模式"],
                "model": "bailian/qwen3.5-plus",
                "record_full": True,
                "require_confirm": False
            },
            "decision": {
                "name": "决策讨论",
                "keywords": ["决定", "确认", "同意", "选择"],
                "model": "bailian/qwen3.5-plus",
                "require_confirm": True
            },
            "technical": {
                "name": "技术咨询",
                "keywords": ["bug", "错误", "代码", "编程", "debug", "技术"],
                "model": "bailian/qwen3-coder-plus",
                "spawn_subagent": "程序员"
            },
            "creative": {
                "name": "创意讨论",
                "keywords": ["写作", "文章", "文案", "创作"],
                "model": "bailian/qwen3-max-2026-01-23",
                "spawn_subagent": "写作助手"
            },
            "design": {
                "name": "设计讨论",
                "keywords": ["设计", "UI", "UX", "界面", "配色"],
                "model": "bailian/kimi-k2.5",
                "spawn_subagent": "设计师"
            }
        }
        
        # 确保目录存在
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 写入默认配置
        with open(self.config_path, 'w', encoding='utf-8') as f:
            yaml.dump(default_categories, f, allow_unicode=True, default_flow_style=False)
        
        self.categories = default_categories
        logger.info("默认对话分类配置创建完成")
    
    def classify(self, message: str, context: Optional[Dict] = None) -> ConversationType:
        """
        分类对话
        
        Args:
            message: 用户消息
            context: 上下文信息（可选）
        
        Returns:
            对话类型
        """
        message_lower = message.lower()
        
        # 1. 检查是否在谈心模式中
        if context and context.get("is_heart_to_heart"):
            # 检查是否退出谈心
            if any(keyword in message_lower for keyword in ["谈心结束", "结束谈心", "不聊了"]):
                logger.info("检测到谈心结束关键词")
                return ConversationType.DAILY
            # 继续在谈心模式
            return ConversationType.HEART_TO_HEART
        
        # 2. 关键词匹配
        scores = {}
        for cat_name, cat_config in self.categories.items():
            keywords = cat_config.get("keywords", [])
            score = sum(1 for kw in keywords if kw.lower() in message_lower)
            if score > 0:
                scores[cat_name] = score
        
        if not scores:
            logger.debug("未匹配到分类，使用默认日常对话")
            return ConversationType.DAILY
        
        # 3. 选择得分最高的分类
        best_match = max(scores, key=scores.get)
        logger.debug(f"对话分类：{best_match} (score={scores[best_match]})")
        
        # 4. 映射到枚举
        type_mapping = {
            "daily": ConversationType.DAILY,
            "heart_to_heart": ConversationType.HEART_TO_HEART,
            "decision": ConversationType.DECISION,
            "technical": ConversationType.TECHNICAL,
            "creative": ConversationType.CREATIVE,
            "design": ConversationType.DESIGN
        }
        
        return type_mapping.get(best_match, ConversationType.DAILY)
    
    def should_spawn_subagent(self, conversation_type: ConversationType) -> Optional[str]:
        """
        判断是否需要召唤子代理
        
        Args:
            conversation_type: 对话类型
        
        Returns:
            子代理标签，不需要则返回 None
        """
        type_name = conversation_type.value
        
        if type_name not in self.categories:
            return None
        
        return self.categories[type_name].get("spawn_subagent")
    
    def get_model_for_type(self, conversation_type: ConversationType) -> str:
        """
        获取对话类型对应的模型
        
        Args:
            conversation_type: 对话类型
        
        Returns:
            模型名称
        """
        type_name = conversation_type.value
        
        if type_name not in self.categories:
            return "bailian/qwen3.5-plus"  # 默认模型
        
        return self.categories[type_name].get("model", "bailian/qwen3.5-plus")
    
    def start_conversation(self, conversation_id: str, 
                          conversation_type: ConversationType,
                          user_id: str) -> ConversationContext:
        """
        开始新对话
        
        Args:
            conversation_id: 对话 ID
            conversation_type: 对话类型
            user_id: 用户 ID
        
        Returns:
            对话上下文
        """
        context = ConversationContext(
            conversation_id=conversation_id,
            conversation_type=conversation_type,
            start_time=datetime.now(),
            last_activity=datetime.now(),
            metadata={"user_id": user_id}
        )
        
        # 如果是谈心模式，设置标记
        if conversation_type == ConversationType.HEART_TO_HEART:
            context.is_heart_to_heart = True
            context.heart_to_heart_title = f"谈心-{datetime.now().strftime('%Y-%m-%d')}"
            logger.info(f"谈心模式启动：{context.heart_to_heart_title}")
        
        # 如果需要确认，设置标记
        if conversation_type == ConversationType.DECISION:
            context.requires_confirm = True
            logger.info("决策讨论模式启动，需要确认")
        
        # 检查是否需要子代理
        subagent = self.should_spawn_subagent(conversation_type)
        if subagent:
            context.subagent_spawned = subagent
            logger.info(f"将召唤子代理：{subagent}")
        
        self.active_conversations[conversation_id] = context
        logger.info(f"对话开始：{conversation_id} ({conversation_type.value})")
        
        return context
    
    def add_message(self, conversation_id: str, role: str, content: str):
        """
        添加消息到对话
        
        Args:
            conversation_id: 对话 ID
            role: 角色 (user/assistant)
            content: 消息内容
        """
        if conversation_id not in self.active_conversations:
            logger.warning(f"对话不存在：{conversation_id}，创建新对话")
            # 自动创建日常对话
            self.start_conversation(conversation_id, ConversationType.DAILY, "unknown")
        
        context = self.active_conversations[conversation_id]
        context.messages.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
        context.last_activity = datetime.now()
        
        logger.debug(f"消息已添加：{conversation_id} ({role})")
    
    def end_conversation(self, conversation_id: str) -> Optional[ConversationContext]:
        """
        结束对话
        
        Args:
            conversation_id: 对话 ID
        
        Returns:
            对话上下文，不存在则返回 None
        """
        if conversation_id not in self.active_conversations:
            logger.warning(f"对话不存在：{conversation_id}")
            return None
        
        context = self.active_conversations.pop(conversation_id)
        
        # 存档到历史记录
        self.conversation_history.append({
            "conversation_id": context.conversation_id,
            "type": context.conversation_type.value,
            "start_time": context.start_time.isoformat(),
            "end_time": datetime.now().isoformat(),
            "message_count": len(context.messages),
            "is_heart_to_heart": context.is_heart_to_heart,
            "metadata": context.metadata
        })
        
        logger.info(f"对话结束：{conversation_id}，消息数：{len(context.messages)}")
        return context
    
    def get_context(self, conversation_id: str) -> Optional[ConversationContext]:
        """
        获取对话上下文
        
        Args:
            conversation_id: 对话 ID
        
        Returns:
            对话上下文，不存在则返回 None
        """
        return self.active_conversations.get(conversation_id)
    
    def get_recent_messages(self, conversation_id: str, limit: int = 10) -> List[Dict]:
        """
        获取最近 N 条消息
        
        Args:
            conversation_id: 对话 ID
            limit: 消息数量
        
        Returns:
            消息列表
        """
        context = self.get_context(conversation_id)
        if not context:
            return []
        
        return context.messages[-limit:]
    
    def build_prompt_context(self, conversation_id: str) -> str:
        """
        构建对话上下文提示词
        
        Args:
            conversation_id: 对话 ID
        
        Returns:
            提示词字符串
        """
        context = self.get_context(conversation_id)
        if not context:
            return ""
        
        prompt = f"# 对话上下文\n\n"
        prompt += f"**对话类型**: {context.conversation_type.value}\n"
        prompt += f"**开始时间**: {context.start_time.strftime('%Y-%m-%d %H:%M')}\n"
        
        if context.is_heart_to_heart:
            prompt += f"\n💛 **谈心模式**：{context.heart_to_heart_title}\n"
            prompt += "（这是深度对话，请真诚回应）\n\n"
        
        if context.requires_confirm and not context.confirmed:
            prompt += f"\n⚠️ **需要确认**：这是一个决策讨论，请在回复中确认\n\n"
        
        # 添加最近消息
        recent_messages = self.get_recent_messages(conversation_id, limit=5)
        if recent_messages:
            prompt += "## 最近对话\n\n"
            for msg in recent_messages:
                role = "小云" if msg["role"] == "user" else "小爪"
                prompt += f"**{role}**: {msg['content'][:100]}...\n"
        
        return prompt
    
    def add_category(self, name: str, config: Dict[str, Any]):
        """
        添加新分类（热更新）
        
        Args:
            name: 分类名称
            config: 分类配置
        """
        self.categories[name] = config
        
        # 保存到配置文件
        with open(self.config_path, 'w', encoding='utf-8') as f:
            yaml.dump(self.categories, f, allow_unicode=True, default_flow_style=False)
        
        logger.info(f"添加新分类：{name}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取对话统计
        
        Returns:
            统计数据
        """
        return {
            "active_conversations": len(self.active_conversations),
            "total_history": len(self.conversation_history),
            "categories_count": len(self.categories),
            "heart_to_heart_count": sum(
                1 for h in self.conversation_history if h.get("is_heart_to_heart")
            )
        }


# ===== 使用示例 =====

if __name__ == "__main__":
    logger.info("测试对话管理器...")
    
    manager = ConversationManager()
    
    # 测试分类
    test_messages = [
        "你好，在吗？",
        "我想谈心",
        "这个 bug 怎么修？",
        "帮我写篇文章"
    ]
    
    for msg in test_messages:
        conv_type = manager.classify(msg)
        model = manager.get_model_for_type(conv_type)
        subagent = manager.should_spawn_subagent(conv_type)
        
        logger.info(f"'{msg}' → {conv_type.value} → {model}" + 
                   (f" → 召唤{subagent}" if subagent else ""))
    
    # 测试对话流程
    conv_id = "test-conv-001"
    manager.start_conversation(conv_id, ConversationType.DAILY, "xiaoyun")
    manager.add_message(conv_id, "user", "你好，今天天气不错")
    manager.add_message(conv_id, "assistant", "是啊，适合出去走走")
    
    context = manager.get_context(conv_id)
    logger.info(f"对话上下文：{context.messages}")
    
    manager.end_conversation(conv_id)
    
    # 获取统计
    stats = manager.get_statistics()
    logger.info(f"对话统计：{stats}")
    
    logger.info("测试完成！")
