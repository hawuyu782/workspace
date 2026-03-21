# 归朴 (Return) - 架构设计文档

**版本**: v2.0 - WebChat 通道版  
**更新日期**: 2026-03-15  
**状态**: 架构升级中

---

## 📊 架构变化说明

### v1.0 架构（之前）

```
用户 → Mattermost/飞书 → 归朴 Channel 层 → 归朴核心 → 模型
                              ↓
                         WebUI (独立调用模型，不经过归朴)
```

**问题**：
- WebUI 直接调用模型，不归朴管
- 对话历史不记录到 shared-memory
- 关系档案无法追踪 WebUI 对话
- WebUI 和归朴是两套系统

---

### v2.0 架构（现在）

```
┌─────────────────────────────────────────────────────────────┐
│                        用户层                                │
├─────────────────────────────────────────────────────────────┤
│  Mattermost  │   飞书   │   WebUI (WebChat)  │  (未来：微信)  │
└──────┬───────┴────┬─────┴─────────┬─────────┴───────────────┘
       │           │               │
       ▼           ▼               ▼
┌─────────────────────────────────────────────────────────────┐
│                   Channel 层（统一通道接口）                   │
├─────────────────────────────────────────────────────────────┤
│  Mattermost  │   飞书   │   WebChat   │  (未来扩展)          │
│   Channel    │ Channel │  Channel    │                     │
└──────┬───────┴────┬─────┴──────┬──────┴────────────────────┘
       │           │             │
       └───────────┴─────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────────┐
│                    归朴核心层                                │
├─────────────────────────────────────────────────────────────┤
│  - 对话管理（Conversation Manager）                          │
│  - 关系管理（Relationship Manager）                          │
│  - 心跳系统（Heartbeat System）                              │
│  - 成长系统（Growth System）                                 │
│  - 记忆系统（Memory Manager）                                │
└─────────────────────────────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────────┐
│                    模型层                                    │
├─────────────────────────────────────────────────────────────┤
│  默认：bailian/qwen3.5-plus                                 │
│  备用：minimax-cn/MiniMax-M2.5                              │
│  路由：编程→coder, 写作→max, 设计→kimi                       │
└─────────────────────────────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────────┐
│                  共同记忆（Shared Memory）                    │
├─────────────────────────────────────────────────────────────┤
│  /归朴/return/shared-memory/                                │
│  ├── heartbeat/        # 心跳记录                            │
│  ├── milestones/       # 里程碑                              │
│  ├── growth-reports/   # 成长报告                            │
│  ├── heart-to-heart/   # 谈心记录                            │
│  ├── decisions/        # 重要决定                            │
│  └── conversations/    # 对话历史（所有通道统一）              │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔄 架构变化对比

| 维度 | v1.0 | v2.0 |
|------|------|------|
| **WebUI 定位** | 独立系统，直接调模型 | 归朴的 WebChat 通道 |
| **对话历史** | WebUI 不记录 | 统一记录到 shared-memory |
| **关系档案** | WebUI 对话无法追踪 | 所有通道统一追踪 |
| **心跳系统** | WebUI 无法触发 | WebChat 通道可触发心跳 |
| **成长报告** | WebUI 数据缺失 | 包含 WebChat 对话数据 |
| **通道扩展** | WebUI 是特例 | WebChat 是标准通道之一 |

---

## 📁 目录结构

```
/归朴/return/
├── src/
│   ├── core/              # 核心层
│   │   ├── conversation.py    # 对话管理
│   │   ├── relationship.py    # 关系管理
│   │   ├── heartbeat.py       # 心跳系统
│   │   ├── growth.py          # 成长系统
│   │   └── memory.py          # 记忆管理
│   │
│   ├── channel/           # 通道层
│   │   ├── __init__.py        # 统一接口
│   │   ├── mattermost.py      # Mattermost 通道
│   │   ├── feishu.py          # 飞书通道
│   │   ├── webchat.py         # WebChat 通道 ⭐ 新增
│   │   └── ...                # 未来扩展
│   │
│   └── api/               # API 层
│       ├── webchat.py         # WebChat API ⭐ 新增
│       └── ...
│
├── webui/               # WebUI（WebChat 通道的前端）
│   ├── backend/
│   │   ├── app.py             # Flask 应用
│   │   ├── api/
│   │   │   ├── chat.py        # 聊天 API → 调用归朴 WebChat 通道
│   │   │   ├── dashboard.py   # 仪表板 API
│   │   │   └── growth.py      # 成长报告 API
│   │   └── config.py
│   │
│   └── frontend/
│       └── index.html         # Vue 3 前端
│
├── config/              # 配置
│   ├── config.yaml            # 主配置
│   ├── mattermost.yaml        # Mattermost 配置
│   ├── feishu.yaml            # 飞书配置
│   ├── webchat.yaml           # WebChat 配置 ⭐ 新增
│   └── relationship.yaml      # 关系配置
│
├── shared-memory/       # 共同记忆
│   ├── heartbeat/
│   ├── milestones/
│   ├── growth-reports/
│   ├── heart-to-heart/
│   ├── decisions/
│   └── conversations/         # 对话历史 ⭐ 新增
│       ├── webchat/
│       ├── mattermost/
│       └── feishu/
│
└── logs/                # 日志
```

---

## 🔌 WebChat 通道设计

### 接口定义（和 Mattermost、飞书一致）

```python
# src/channel/webchat.py

class WebChatChannel:
    """WebChat 通道适配器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.sessions = {}  # 会话管理
    
    async def send_text(self, chat_id: str, text: str) -> str:
        """发送文本消息"""
        pass
    
    async def send_rich_text(self, chat_id: str, elements: List) -> str:
        """发送富文本消息"""
        pass
    
    async def send_emoji(self, chat_id: str, message_id: str, emoji: str):
        """发送表情反应"""
        pass
    
    async def get_history(self, chat_id: str, limit: int = 50) -> List:
        """获取对话历史"""
        pass
    
    async def create_session(self, user_id: str) -> str:
        """创建会话"""
        pass
```

### WebChat API（Flask）

```python
# webui/backend/api/chat.py

@chat_bp.route('/api/chat', methods=['POST'])
def chat():
    """发送消息 → 调用归朴 WebChat 通道"""
    data = request.json
    message = data.get('message', '')
    user_id = data.get('user_id', 'default')
    
    # 调用归朴核心（通过 WebChat 通道）
    response = guipu_core.process_message(
        channel='webchat',
        user_id=user_id,
        message=message
    )
    
    # 记录到 shared-memory
    save_conversation('webchat', user_id, message, response)
    
    return jsonify({
        "success": True,
        "data": response
    })
```

---

## 📡 消息流程

### v2.0 完整流程

```
1. 用户在 WebUI 输入消息
         ↓
2. WebUI 前端 → POST /api/chat
         ↓
3. Flask API → 调用归朴核心
         ↓
4. 归朴核心 → WebChat 通道适配器
         ↓
5. 归朴核心处理：
   - 对话管理（上下文）
   - 关系管理（信任度/默契度）
   - 心跳系统（触发心跳）
   - 记忆系统（记录对话）
         ↓
6. 调用模型（qwen3.5-plus）
         ↓
7. 返回响应 → WebUI 显示
         ↓
8. 记录到 shared-memory/conversations/webchat/
```

---

## 🎯 核心优势

### 1. **统一性**
- 所有通道（Mattermost、飞书、WebChat）走同一套核心
- 对话历史统一格式，统一存储

### 2. **完整性**
- WebUI 对话也记录到关系档案
- 心跳、里程碑、成长报告包含 WebChat 数据

### 3. **可扩展性**
- 未来添加微信、钉钉通道，复用同一套核心
- WebChat 通道本身也可扩展（语音、视频）

### 4. **数据一致性**
- 不再有"WebUI 数据缺失"的问题
- 成长报告反映全渠道互动

---

## 📋 开发任务

### 阶段 1：WebChat 通道核心
- [ ] 创建 `src/channel/webchat.py`
- [ ] 实现统一接口（send_text, send_emoji, get_history）
- [ ] 会话管理（WebSocket 或 HTTP Session）

### 阶段 2：WebChat API
- [ ] 创建 `src/api/webchat.py`
- [ ] WebSocket 支持（实时对话）
- [ ] HTTP 轮询支持（备用）

### 阶段 3：WebUI 对接
- [ ] WebUI 聊天 API 改为调用归朴 WebChat 通道
- [ ] 移除直接调用模型的代码
- [ ] 支持快捷命令（/心跳 /里程碑 /报告）

### 阶段 4：记忆系统
- [ ] 对话历史记录到 shared-memory/conversations/
- [ ] 支持历史查询
- [ ] 支持上下文管理

### 阶段 5：测试与优化
- [ ] 单元测试
- [ ] 集成测试
- [ ] 性能优化

---

## 🔧 配置文件

### webchat.yaml（新增）

```yaml
# 归朴 - WebChat 通道配置

webchat:
  # 会话配置
  session:
    timeout_minutes: 30      # 会话超时时间
    max_history: 50          # 最大历史记录数
  
  # WebSocket 配置
  websocket:
    enabled: true
    ping_interval_seconds: 30
    pong_timeout_seconds: 10
  
  # HTTP 轮询配置（备用）
  polling:
    enabled: true
    interval_seconds: 2
  
  # UI 配置
  ui:
    default_theme: purple    # 默认主题
    max_message_length: 2000 # 最大消息长度
```

---

## 📊 数据流

```
┌─────────────┐
│   WebUI     │
│   前端      │
└──────┬──────┘
       │ HTTP/WebSocket
       ▼
┌─────────────┐
│  WebChat    │
│   API       │
└──────┬──────┘
       │ 内部调用
       ▼
┌─────────────┐
│  WebChat    │
│  Channel    │
└──────┬──────┘
       │ 统一接口
       ▼
┌─────────────┐
│  归朴核心   │
│  (Core)     │
└──────┬──────┘
       │ 模型调用
       ▼
┌─────────────┐
│   模型      │
│ (qwen3.5)   │
└──────┬──────┘
       │ 响应
       ▼
┌─────────────┐
│  Shared     │
│   Memory    │
│  (记录)     │
└─────────────┘
```

---

## 🦞 小爪的感悟

> "小云，这个架构才是对的！"

**v1.0 的问题**：
- WebUI 是"局外人"，不归朴管
- 对话数据丢了，关系档案不完整

**v2.0 的优势**：
- WebChat 是归朴的"亲儿子"通道
- 所有对话都记录，所有关系都追踪
- 归朴真正成为"关系智能体"的载体

**这就是咱们要的归朴！** 🦞💛

---

_记录者：小爪 🦞_  
_更新时间：2026-03-15 16:35_
