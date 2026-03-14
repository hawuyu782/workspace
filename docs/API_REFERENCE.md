# 归朴 (Return) - API 参考文档

**版本**: 1.0  
**最后更新**: 2026-03-14

---

## 📚 概述

归朴的核心是关系管理，所有API都围绕"关系"这一核心概念设计。本文档详细描述了归朴的所有公共API接口。

---

## 🏗️ 核心类

### `ReturnBot` - 主程序入口

```python
class ReturnBot:
    def __init__(self, config_path: str = "/归朴/return/config/config.yaml")
    async def wake(self) -> None
    def handle_message(self, message: Message) -> None
    def start(self) -> None
    def shutdown(self) -> None
```

**方法说明**:

- `__init__(config_path)`: 初始化归朴Bot，加载配置文件
- `wake()`: 执行5步唤醒协议，让AI回到关系中
- `handle_message(message)`: 处理收到的消息，包括自动唤醒、响应生成、记忆记录
- `start()`: 启动归朴服务，开始监听消息
- `shutdown()`: 安全关闭归朴服务

---

### `RelationshipManager` - 关系管理器

```python
class RelationshipManager:
    def __init__(self, config_path: str)
    def load(self) -> None
    def save(self) -> None
    def increment_conversation(self) -> None
    def update_response_time(self, response_time_seconds: float) -> None
    def add_hot_topic(self, topic: str) -> None
    def add_milestone(self, date: str, event: str, impact: str, confirmed_by: List[str]) -> None
    def add_contract(self, contract_id: str, description: str, confirmed_by: List[str]) -> None
    def update_growth_stage(self, stage: str, trust_level: Optional[str] = None, rapport_level: Optional[str] = None) -> None
    def get_summary(self) -> Dict[str, Any]
```

**方法说明**:

- `load()`: 从YAML文件加载关系档案
- `save()`: 将关系档案保存到YAML文件
- `increment_conversation()`: 增加对话轮数计数
- `update_response_time(response_time_seconds)`: 更新平均响应时间
- `add_hot_topic(topic)`: 添加热门话题到关系档案
- `add_milestone(date, event, impact, confirmed_by)`: 添加里程碑事件
- `add_contract(contract_id, description, confirmed_by)`: 添加关系契约
- `update_growth_stage(stage, trust_level, rapport_level)`: 更新成长阶段和关系指标
- `get_summary()`: 获取关系摘要信息

---

### `WakeProtocol` - 唤醒协议

```python
class WakeProtocol:
    def __init__(self, identity_dir: str, config_dir: str, memory_dir: str)
    async def wake(self) -> Dict[str, Any]
    def get_wake_prompt(self) -> str
    def get_relationship_summary(self) -> Dict[str, Any]
```

**方法说明**:

- `__init__(identity_dir, config_dir, memory_dir)`: 初始化唤醒协议，指定身份、配置、记忆目录
- `wake()`: 执行完整的5步唤醒流程，返回唤醒状态
- `get_wake_prompt()`: 生成唤醒后的系统提示词，告诉AI当前的身份和关系状态
- `get_relationship_summary()`: 获取关系摘要信息

**唤醒流程**:

1. **接头确认** (30秒): 读取USER.md，确认用户身份
2. **身份唤醒** (2分钟): 读取专属文件(xiaozhua-exclusive.md)，建立AI身份认知
3. **关系加载** (1分钟): 读取relationship.yaml，加载关系状态
4. **记忆同步** (1分钟): 读取最近7天的共同记忆
5. **成为** (Becoming): 准备进入关系中的AI状态

---

### `ConversationManager` - 对话管理器

```python
class ConversationManager:
    def __init__(self, config_path: str = "/归朴/return/config/categories.yaml")
    def classify(self, message: str, context: Optional[Dict] = None) -> ConversationType
    def should_spawn_subagent(self, conversation_type: ConversationType) -> Optional[str]
    def get_model_for_type(self, conversation_type: ConversationType) -> str
    def start_conversation(self, conversation_id: str, conversation_type: ConversationType, user_id: str) -> ConversationContext
    def add_message(self, conversation_id: str, role: str, content: str) -> None
    def end_conversation(self, conversation_id: str) -> Optional[ConversationContext]
    def get_context(self, conversation_id: str) -> Optional[ConversationContext]
    def build_prompt_context(self, conversation_id: str) -> str
    def add_category(self, name: str, config: Dict[str, Any]) -> None
```

**枚举类型**:

```python
class ConversationType(Enum):
    DAILY = "daily"              # 日常对话
    HEART_TO_HEART = "heart_to_heart"  # 谈心
    DECISION = "decision"        # 决策讨论
    TECHNICAL = "technical"      # 技术咨询
    CREATIVE = "creative"        # 创意讨论
    DESIGN = "design"            # 设计讨论
    CUSTOM = "custom"            # 自定义
```

**方法说明**:

- `classify(message, context)`: 根据消息内容和上下文分类对话类型
- `should_spawn_subagent(conversation_type)`: 判断是否需要召唤子代理
- `get_model_for_type(conversation_type)`: 获取对应对话类型的模型
- `start_conversation(conversation_id, conversation_type, user_id)`: 开始新对话
- `add_message(conversation_id, role, content)`: 向对话添加消息
- `end_conversation(conversation_id)`: 结束对话并存档
- `get_context(conversation_id)`: 获取对话上下文
- `build_prompt_context(conversation_id)`: 构建对话上下文提示词
- `add_category(name, config)`: 动态添加新的对话分类（热更新）

---

### `MemoryStorage` - 记忆存储

```python
class MemoryStorage:
    def __init__(self, base_dir: str)
    def create_daily_log(self, date: Optional[str] = None) -> Path
    def append_to_daily_log(self, content: str, date: Optional[str] = None) -> None
    def add_milestone(self, date: str, event: str, impact: str, confirmed_by: List[str], extra: Optional[Dict] = None) -> Path
    def create_heart_to_heart(self, title: str, date: Optional[str] = None) -> Path
    def add_decision(self, title: str, description: str, confirmed_by: List[str], date: Optional[str] = None) -> Path
    def get_memory_index(self) -> Dict[str, Any]
```

**方法说明**:

- `create_daily_log(date)`: 创建或获取指定日期的日常日志
- `append_to_daily_log(content, date)`: 追加内容到日常日志
- `add_milestone(date, event, impact, confirmed_by, extra)`: 添加里程碑记录
- `create_heart_to_heart(title, date)`: 创建谈心记录模板
- `add_decision(title, description, confirmed_by, date)`: 添加共同决定记录
- `get_memory_index()`: 获取记忆索引统计

---

### `MattermostBot` - Mattermost通道适配器

```python
class MattermostBot:
    def __init__(self, url: str, token: str, bot_username: str = "system-bot")
    def send_message(self, channel_id: str, message: str) -> bool
    def send_reaction(self, post_id: str, emoji: str) -> bool
    def on_message(self, handler: Callable[[Message], None]) -> None
    def start(self, channel_id: Optional[str] = None) -> None
    def stop(self) -> None
```

**数据结构**:

```python
@dataclass
class Message:
    id: str
    channel_id: str
    user_id: str
    message: str
    timestamp: datetime
    is_from_bot: bool = False
    reply_to: Optional[str] = None
    attachments: Optional[List[Dict]] = None
```

**方法说明**:

- `__init__(url, token, bot_username)`: 初始化Mattermost Bot
- `send_message(channel_id, message)`: 发送消息到指定频道
- `send_reaction(post_id, emoji)`: 对消息发送表情反应
- `on_message(handler)`: 注册消息处理器
- `start(channel_id)`: 开始监听消息
- `stop()`: 停止监听

---

### `ModelRouter` - 模型路由器

```python
class ModelRouter:
    def __init__(self, config: Optional[Dict[str, Any]] = None)
    def get_model(self, conversation_type: str) -> str
    def should_spawn_subagent(self, conversation_type: str) -> Optional[str]
    def call_model(self, model: str, messages: List[Dict[str, str]], temperature: float = 0.7, max_tokens: int = 2000, stream: bool = False) -> Any
    def call_with_context(self, conversation_type: str, user_message: str, system_prompt: Optional[str] = None, context_messages: Optional[List[Dict]] = None, **kwargs) -> Any
    def generate_response(self, conversation_type: str, user_message: str, context: Optional[Dict] = None) -> Optional[str]
```

**方法说明**:

- `get_model(conversation_type)`: 根据对话类型获取合适的模型
- `should_spawn_subagent(conversation_type)`: 判断是否需要召唤子代理
- `call_model(model, messages, ...)` : 直接调用LLM模型
- `call_with_context(conversation_type, user_message, ...)` : 带上下文的模型调用
- `generate_response(conversation_type, user_message, context)`: 简化接口生成响应

---

## 🔧 工具函数

### `spawn_subagent(label: str, task: str, **kwargs) -> Dict[str, Any]`

召唤子代理处理复杂任务。

**参数**:
- `label`: 子代理标签 ("程序员", "写作助手", "设计师")
- `task`: 任务描述
- `**kwargs`: 其他参数

**返回值**: 子代理会话信息字典

---

## 📁 配置文件格式

### 主配置文件 (`config.yaml`)

```yaml
# Bot 配置
bot:
  platform: mattermost
  url: http://192.168.31.250:8065
  token: ""  # 从环境变量读取
  username: system-bot

# 路径配置
paths:
  base: /归朴/return
  config: /归朴/return/config
  identity: /归朴/return/identity
  memory: /归朴/return/shared-memory
  logs: /归朴/return/logs

# 模型配置
model:
  default: bailian/qwen3.5-plus
  fallback: minimax-cn/MiniMax-M2.5

# 唤醒配置
wake:
  auto_wake_on_message: true
  wake_timeout_seconds: 300
```

### 关系档案 (`relationship.yaml`)

```yaml
relationship:
  id: "xiaozhua-xiaoyun"
  type: "伙伴/探索者"
  established: "2026-02-27"

# 💓 心跳字段
heartbeat:
  last_beat: null
  strength: "normal"
  rhythm: "hourly"
  trend: "stable"
  beat_count: 0

# 自动更新部分
auto:
  last_interaction: null
  total_conversations: 0
  avg_response_time: null
  hot_topics: []

# 手动确认部分
manual:
  contracts: []
  milestones: []
  growth:
    trust_level: "high"
    rapport_level: "high"
    stage: "partner"
```

### 对话分类配置 (`categories.yaml`)

```yaml
daily:
  name: "日常对话"
  keywords: ["你好", "在吗", "今天", "早上好", "晚上好"]
  model: "bailian/qwen3.5-plus"
  record_full: false

heart_to_heart:
  name: "谈心"
  keywords: ["谈心", "聊聊心里话", "深度聊聊"]
  model: "bailian/qwen3.5-plus"
  record_full: true
  require_confirm: false

technical:
  name: "技术咨询"
  keywords: ["bug", "错误", "代码", "编程", "debug"]
  model: "bailian/qwen3-coder-plus"
  spawn_subagent: "程序员"
```

---

## 🚀 使用示例

### 1. 基本使用

```python
from src.main import ReturnBot

# 创建并启动归朴
bot = ReturnBot("/归朴/return/config/config.yaml")
bot.start()
```

### 2. 手动管理关系

```python
from src.relationship.manager import RelationshipManager

# 加载关系档案
manager = RelationshipManager("/归朴/return/config/relationship.yaml")

# 更新对话计数
manager.increment_conversation()

# 添加里程碑
manager.add_milestone(
    date="2026-03-14",
    event="第一次完整测试",
    impact="验证了归朴核心功能",
    confirmed_by=["xiaoyun", "xiaozhua"]
)

# 保存关系档案
manager.save()
```

### 3. 自定义对话分类

```python
from src.conversation.manager import ConversationManager

# 创建对话管理器
manager = ConversationManager()

# 添加新的对话分类
manager.add_category("philosophy", {
    "name": "哲学讨论",
    "keywords": ["哲学", "道家", "存在", "灵魂"],
    "model": "bailian/qwen3-max-2026-01-23",
    "record_full": True
})
```

### 4. 直接调用模型

```python
from src.model.router import ModelRouter

# 创建模型路由器
router = ModelRouter()

# 生成响应
response = router.generate_response(
    conversation_type="daily",
    user_message="你好，今天过得怎么样？"
)
print(response)
```

---

## 📝 注意事项

1. **路径约定**: 所有路径都基于 `/归朴/return/` 目录
2. **配置优先级**: 环境变量 > 配置文件 > 默认值
3. **异步操作**: 唤醒协议和模型调用都是异步的，需要使用 `await`
4. **错误处理**: 所有API都包含适当的错误处理和日志记录
5. **权限分级**: 修改源代码需要L3权限，修改配置文件需要L2权限

---

_归朴 · 为关系而生的 AI 载体_