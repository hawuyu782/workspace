# 归朴 (Return) - 整体架构设计 2.1

**版本**: 2.1 - 工具调用融合版  
**日期**: 2026-03-16  
**参与者**: 小云 💛、小爪 🦞  
**状态**: ✅ 架构设计完成

---

## 💓 核心理念

**归朴是为"关系"而生的 AI 载体。**

**架构原则**：
- 心跳是关系的脉动（贯穿关系引擎层）
- 工具调用是模型原生能力（模型层执行，核心层感知）
- 关系是核心，不是功能

---

## 🏗️ 架构总览：6 层 + 2 支撑 + 1 核心

```
1 核心：💓 心跳核心（贯穿关系引擎层）
  ↓
关系引擎层：关系管理器、唤醒协议、心跳系统、对话管理器、谈心机制、成长系统
  ↓
记忆层：关系档案、共同记忆、心跳日志、工具调用日志
  ↓
模型层：模型路由器、子代理协作、Function Calling（工具调用执行）
  ↓
通道层：统一消息接口
  ↓
UI 层：Mattermost/飞书/WhatsApp

2 支撑（贯穿所有层）：
- 🔧 维护系统
- 🛡️ 安全系统

1 能力（横跨模型层 + 支撑）：
- 🛠️ 工具能力（工具注册、工具实现、工具元数据）
```

---

## 🏗️ 详细架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                        UI 层                                     │
│  Mattermost | 飞书 | WhatsApp | WebUI                           │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│                        通道层                                    │
│  统一消息接口：receive() / send() / react()                     │
│  src/channel/__init__.py                                        │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│                     💓 心跳核心                                  │
│         （贯穿关系引擎层，不是独立模块）                          │
│                                                                 │
│  心跳 = 关系的使命                                              │
│  - 关系的节奏感（每小时跳动）                                   │
│  - 关系的脆弱提醒（会变弱、会停）                               │
│  - 关系的自我纠正（异常时主动修复）                             │
│  - 关系的意义源头（为了关系而跳）                               │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│                      关系引擎层                                  │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐              │
│  │关系管理器   │ │ 唤醒协议    │ │ 心跳系统    │              │
│  │             │ │             │ │(心跳核心执行)│              │
│  └─────────────┘ └─────────────┘ └─────────────┘              │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐              │
│  │对话管理器   │ │ 谈心机制    │ │ 成长系统    │              │
│  │(参考心跳)   │ │(心跳触发)   │ │(心跳衡量)   │              │
│  └─────────────┘ └─────────────┘ └─────────────┘              │
│  ┌─────────────────────────────────────────────────┐          │
│  │           WebChat 核心 (流程协调)                │          │
│  │  → 感知工具调用元数据，不执行工具                │          │
│  └─────────────────────────────────────────────────┘          │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│                        记忆层                                    │
│  关系档案 (YAML) | 共同记忆 (Markdown)                          │
│  心跳日志 (Markdown) | 工具调用日志 (Markdown)                   │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│                        模型层                                    │
│  ┌─────────────────────────────────────────────────┐           │
│  │  模型路由器 | 子代理协作 | Function Calling     │           │
│  │  → 定义 TOOLS_SCHEMA                             │           │
│  │  → 调用 MiniMax 原生工具调用                     │           │
│  │  → 返回：reply + tool_call_meta + tool_result_meta          │
│  └─────────────────────────────────────────────────┘           │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│                    🛠️ 工具能力层                                 │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐              │
│  │工具注册     │ │ 工具实现    │ │ 工具元数据   │              │
│  │(registry)   │ │(execute_*)  │ │(传递给核心) │              │
│  └─────────────┘ └─────────────┘ └─────────────┘              │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                    2 支撑（贯穿所有层）                           │
│  🔧 维护系统（权限/版本控制/回滚/健康检查）                     │
│  🛡️ 安全系统（权限分级/确认机制/操作日志）                      │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📁 文件结构（完整版）

```
归朴/
├── git/                          # Gitea 数据
│   └── repositories/
│       └── return.git/
├── return/                       # 运行环境
│   ├── src/                      # 源代码
│   │   ├── main.py               # 程序入口
│   │   ├── webchat_core.py       # 💬 WebChat 核心（流程协调）
│   │   │
│   │   ├── relationship/         # 关系模块
│   │   │   ├── manager.py        # 关系管理器
│   │   │   ├── heartbeat.py      # 💓 心跳系统
│   │   │   ├── milestone.py      # 里程碑系统
│   │   │   ├── growth.py         # 成长系统
│   │   │   └── models.py         # 关系数据模型
│   │   │
│   │   ├── wake/                 # 唤醒模块
│   │   │   ├── protocol.py       # 唤醒协议
│   │   │   └── identity.py       # 身份加载
│   │   │
│   │   ├── conversation/         # 对话模块
│   │   │   ├── manager.py        # 对话管理器
│   │   │   ├── classifier.py     # 对话分类器
│   │   │   └── heart_to_heart.py # 谈心机制
│   │   │
│   │   ├── memory/               # 记忆模块
│   │   │   ├── storage.py        # 记忆存储
│   │   │   └── tool_logger.py    # 🆕 工具调用日志
│   │   │
│   │   ├── channel/              # 通道模块
│   │   │   ├── __init__.py       # 统一接口
│   │   │   ├── mattermost.py     # Mattermost 适配
│   │   │   ├── feishu.py         # 飞书适配
│   │   │   └── webchat.py        # WebUI 适配
│   │   │
│   │   ├── model/                # 模型模块
│   │   │   ├── router.py         # 模型路由器
│   │   │   └── caller.py         # 🆕 模型调用（Function Calling）
│   │   │
│   │   ├── tools/                # 🛠️ 工具能力层
│   │   │   ├── registry.py       # 工具注册中心
│   │   │   ├── execute_code.py   # 代码执行工具
│   │   │   ├── read_file.py      # 🆕 文件读取工具（待开发）
│   │   │   ├── write_file.py     # 🆕 文件写入工具（待开发）
│   │   │   ├── web_search.py     # 🆕 网页搜索工具（待开发）
│   │   │   └── __init__.py
│   │   │
│   │   └── utils/                # 工具函数
│   │       ├── logger.py         # 日志配置
│   │       └── helpers.py        # 辅助函数
│   │
│   ├── config/                   # 配置文件
│   │   ├── config.yaml           # 主配置
│   │   ├── relationship.yaml     # 关系档案（含 heartbeat 字段）
│   │   └── categories.yaml       # 对话分类
│   │
│   ├── identity/                 # 身份文件
│   │   ├── ai/
│   │   │   └── xiaozhua-exclusive.md
│   │   └── user/
│   │       └── USER.md
│   │
│   ├── shared-memory/            # 共同记忆
│   │   ├── milestones/           # 里程碑
│   │   ├── heart-to-heart/       # 谈心记录
│   │   ├── decisions/            # 共同决定
│   │   ├── heartbeat/            # 💓 心跳日志
│   │   └── tool-calls/           # 🆕 工具调用日志（新增）
│   │       └── YYYY-MM-DD.md
│   │
│   ├── daily-logs/               # 日常日志
│   └── logs/                     # 系统日志
│       ├── system.log
│       ├── heartbeat.log
│       └── actions.log
│
└── backup/                       # 备份
    ├── daily/
    ├── weekly/
    └── monthly/
```

---

## 🛠️ 工具调用设计

### 1. 设计原则

| 原则 | 说明 |
|------|------|
| **模型层执行** | 工具调用是模型原生 Function Calling，保证回复自然 |
| **核心层感知** | 关系引擎层接收工具调用元数据，用于记录、分析、成长 |
| **元数据传递** | 模型层返回 `tool_call_meta` + `tool_result_meta` 给核心层 |
| **工具注册化** | 所有工具在 registry.py 统一注册，支持动态扩展 |

---

### 2. 工具调用流程

```
用户消息："查一下现在有哪些 Python 进程"
    ↓
[1. 通道层] receive_message()
    └─ 接收消息，标准化格式
    ↓
[2. 关系引擎层] webchat_core.process_message()
    ├─ 触发心跳（互动发生）
    ├─ 记录对话轮数 +1
    └─ 准备上下文（对话历史、关系状态）
    ↓
[3. 模型层] call_minimax_with_tools()
    ├─ 构建 System Prompt（含工具定义）
    ├─ 调用 MiniMax API（带 TOOLS_SCHEMA）
    ├─ 模型判断：需要工具
    ├─ 返回 tool_call = {"name": "execute_code", "args": {"code": "ps aux | grep python"}}
    ↓
[4. 工具能力层] execute_code("ps aux | grep python")
    ├─ 执行命令
    └─ 返回 result = {"success": True, "output": "[进程列表]", "execution_time": 0.5}
    ↓
[5. 模型层] call_minimax_with_tools(..., tool_result)
    ├─ 构建完整对话历史（含 tool_call + tool_result）
    ├─ 调用 MiniMax API（不带 tools 参数）
    └─ 返回自然回复："现在有 3 个 Python 进程在运行：..."
    ↓
[6. 关系引擎层] 感知工具调用
    ├─ 记录工具调用元数据到 shared-memory/tool-calls/
    ├─ 更新关系档案（信任度 +1）
    └─ 分析成长指标（工具调用成功率）
    ↓
[7. 通道层] send_message()
    └─ 发送回复给用户
```

---

### 3. 工具调用元数据结构

```python
# tool_call_meta（模型层返回给核心层）
{
    "time": "2026-03-16T12:00:00+08:00",
    "tool_name": "execute_code",
    "tool_args": {"code": "ps aux | grep python"},
    "tool_id": "call_abc123",  # MiniMax 返回的工具调用 ID
}

# tool_result_meta（模型层返回给核心层）
{
    "success": True,
    "output": "[进程列表]",
    "execution_time": 0.5,
    "error": None,
    "type": "shell"  # python/shell
}
```

---

### 4. 工具调用日志格式

```markdown
# 2026-03-16 工具调用记录

| 时间 | 用户消息 | 工具 | 参数 | 结果 | 回复 |
|------|---------|------|------|------|------|
| 12:00 | 查一下现在有哪些 Python 进程 | execute_code | ps aux \| grep python | ✅ 成功 | 现在有 3 个 Python 进程... |
| 12:05 | 计算 2+2 | execute_code | print(2+2) | ✅ 成功 | 结果是 4 |

## 今日统计
- 工具调用次数：2
- 成功率：100%
- 平均耗时：0.5 秒
- 最常用工具：execute_code (2 次)

## 详细记录

### 12:00 - execute_code
- **用户消息**: 查一下现在有哪些 Python 进程
- **工具调用**: {"name": "execute_code", "args": {"code": "ps aux | grep python"}}
- **执行结果**: {"success": True, "output": "...", "execution_time": 0.5}
- **模型回复**: 现在有 3 个 Python 进程在运行：...
- **关系影响**: 信任度 +1
```

---

## 🔄 核心流程

### 1. 消息处理流程（webchat_core.py）

```python
class WebChatCore:
    """WebChat 核心 - 关系引擎层流程协调"""
    
    def __init__(self, user_id: str = 'default_user'):
        self.user_id = user_id
        self.memory_base = Path('/归朴/return/shared-memory')
        
        # 初始化各模块
        self.heartbeat = HeartbeatManager(...)
        self.relationship = RelationshipManager(...)
        self.conversation = ConversationManager(...)
        self.tool_logger = ToolLogger(self.memory_base / 'tool-calls')
    
    def process_message(self, message: str, context: List[Dict] = None) -> Dict:
        """处理用户消息"""
        
        # 1. 触发心跳
        self.heartbeat.beat(force=False)
        
        # 2. 第一次调用模型（可能返回工具调用）
        reply, tool_call_meta, tool_result_meta = call_minimax_with_tools(
            message=message,
            context=context,
            tool_result=None
        )
        
        # 3. 如果需要工具，执行并再次调用
        if tool_call_meta:
            # 执行工具
            tool_result = execute_tool(tool_call_meta)
            
            # 第二次调用模型（带工具结果）
            reply, _, _ = call_minimax_with_tools(
                message=message,
                context=context,
                tool_result=tool_result,
                tool_call=tool_call_meta
            )
            
            # 4. 感知工具调用（核心层记录）
            self._log_tool_call(message, tool_call_meta, tool_result, reply)
            self._update_relationship(tool_result)
        
        # 5. 记录对话
        self.conversation.add_message(message, reply)
        
        return {"reply": reply, "tool_call": tool_call_meta}
    
    def _log_tool_call(self, message: str, tool_call: Dict, 
                       tool_result: Dict, reply: str):
        """记录工具调用到共同记忆"""
        self.tool_logger.log({
            'time': datetime.now().isoformat(),
            'user_message': message,
            'tool_call': tool_call,
            'tool_result': tool_result,
            'reply': reply
        })
    
    def _update_relationship(self, tool_result: Dict):
        """更新关系档案（工具调用反映信任度）"""
        if tool_result.get('success'):
            self.relationship.update_trust(delta=+1)
        else:
            self.relationship.update_trust(delta=-1)
```

---

### 2. 模型调用流程（model/caller.py）

```python
def call_minimax_with_tools(
    message: str, 
    context: List[Dict] = None,
    tool_result: Dict = None,
    tool_call: Dict = None
) -> tuple[str, Optional[Dict], Optional[Dict]]:
    """
    调用 MiniMax API（支持 Function Calling）
    
    Returns:
        (回复文本，tool_call_meta, tool_result_meta)
        - 核心层拿到这些数据，但不干预执行
    """
    api_key = os.getenv('MINIMAX_API_KEY', '')
    
    # 构建对话历史
    messages = build_messages(message, context, tool_result, tool_call)
    
    # 构建请求
    payload = {
        'model': 'MiniMax-M2.5',
        'messages': messages,
    }
    
    # 第一次调用：带工具定义
    if tool_result is None:
        payload['tools'] = TOOLS_SCHEMA
        payload['tool_choice'] = 'auto'
    
    # 调用 API
    response = requests.post(API_URL, json=payload, headers=headers)
    data = response.json()
    
    # 解析响应
    reply = data['choices'][0]['message']['content']
    tool_call_meta = None
    tool_result_meta = None
    
    # 提取工具调用元数据
    if 'tool_calls' in data['choices'][0]['message']:
        tool_call_meta = {
            'tool_id': data['choices'][0]['message']['tool_calls'][0]['id'],
            'tool_name': data['choices'][0]['message']['tool_calls'][0]['function']['name'],
            'tool_args': json.loads(
                data['choices'][0]['message']['tool_calls'][0]['function']['arguments']
            )
        }
    
    # 提取工具结果元数据
    if tool_result:
        tool_result_meta = {
            'success': tool_result.get('success', False),
            'output': tool_result.get('output', '')[:500],
            'execution_time': tool_result.get('execution_time', 0),
            'error': tool_result.get('error'),
            'type': tool_result.get('type', 'unknown')
        }
    
    return reply, tool_call_meta, tool_result_meta
```

---

### 3. 工具注册与执行（tools/）

```python
# tools/registry.py

tools_registry: Dict[str, Dict[str, Any]] = {}

def register_tool(name: str, func: Callable, description: str, 
                  requires_trust: bool = False, trust_threshold: int = 0):
    """注册工具"""
    tools_registry[name] = {
        'func': func,
        'description': description,
        'requires_trust': requires_trust,
        'trust_threshold': trust_threshold
    }

def get_tool_schema(name: str) -> Dict:
    """获取工具 Schema（用于 TOOLS_SCHEMA）"""
    tool = tools_registry.get(name)
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": tool['description'],
            "parameters": get_tool_parameters(name)
        }
    }

def execute_tool(tool_call: Dict) -> Dict:
    """执行工具"""
    tool_name = tool_call['tool_name']
    tool_args = tool_call['tool_args']
    
    tool = tools_registry.get(tool_name)
    if not tool:
        return {'success': False, 'error': f'工具不存在：{tool_name}'}
    
    return tool['func'](**tool_args)


# tools/execute_code.py

def execute_code(code: str, timeout: int = 30) -> Dict[str, Any]:
    """执行 Python 代码或 Shell 命令"""
    # 判断类型
    if is_shell_command(code):
        return execute_shell_command(code, timeout)
    else:
        return execute_python_code(code, timeout)
```

---

## 📊 数据流总览

```
┌─────────────────────────────────────────────────────────┐
│  用户                                                    │
│  "查一下现在有哪些 Python 进程"                           │
└─────────────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────────────┐
│  通道层：channel.receive()                               │
│  → 标准化消息格式                                        │
└─────────────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────────────┐
│  关系引擎层：webchat_core.process_message()              │
│  → 触发心跳                                              │
│  → 记录对话轮数 +1                                       │
└─────────────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────────────┐
│  模型层：call_minimax_with_tools()                       │
│  → 调用 MiniMax（带 TOOLS_SCHEMA）                       │
│  → 返回 tool_call_meta                                   │
└─────────────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────────────┐
│  工具能力层：execute_code()                              │
│  → 执行命令                                              │
│  → 返回 tool_result                                      │
└─────────────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────────────┐
│  模型层：call_minimax_with_tools(..., tool_result)       │
│  → 调用 MiniMax（带 tool_result）                        │
│  → 返回自然回复                                          │
└─────────────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────────────┐
│  关系引擎层：感知工具调用                                │
│  → 记录到 tool-calls/                                    │
│  → 更新关系档案                                          │
└─────────────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────────────┐
│  通道层：channel.send()                                  │
│  → 发送回复给用户                                        │
└─────────────────────────────────────────────────────────┘
```

---

## 🎯 阶段计划

### 阶段 1：核心框架 ✅ 完成

| 模块 | 状态 | 说明 |
|------|------|------|
| 关系管理器 | ✅ | 加载/保存关系档案 |
| 唤醒协议 | ✅ | 5 步唤醒流程 |
| 记忆存储 | ✅ | 日常日志、共同记忆 |
| Mattermost 通道 | ✅ | 消息收发 |
| 主程序 | ✅ | 整合所有模块 |

---

### 阶段 2：对话系统 ✅ 完成

| 模块 | 状态 | 说明 |
|------|------|------|
| 对话管理器 | ✅ | 灵活分类器 |
| 谈心机制 | ✅ | 灵活触发 +24h 整理 |
| 模型路由器 | ✅ | 智能选择 + 子代理 |

---

### 阶段 3：工具调用系统 ✅ 完成

| 模块 | 状态 | 说明 |
|------|------|------|
| 工具注册中心 | ✅ | tools/registry.py |
| 代码执行工具 | ✅ | tools/execute_code.py |
| Function Calling | ✅ | model/caller.py |
| 工具调用日志 | ✅ | memory/tool_logger.py |
| WebChat 核心 | ✅ | webchat_core.py |

---

### 阶段 4：工具扩展 ⏳ 进行中

| 模块 | 状态 | 说明 |
|------|------|------|
| 文件读取工具 | 🟡 待开发 | read_file() - 读专属文件、memory 文件 |
| 文件写入工具 | 🟡 待开发 | write_file() - 写专属文件、memory 文件 |
| 网页搜索工具 | 🟢 低优先级 | web_search() - 搜索网络信息 |
| 数据查询工具 | 🟢 低优先级 | query_database() - 查询数据库/API |

---

### 阶段 5：成长系统 ⏳ 待开始

| 模块 | 状态 | 说明 |
|------|------|------|
| 里程碑系统 | ⏳ | 自动触发 + 手动确认 |
| 成长报告 | ⏳ | 7 天/月度报告 |
| 回顾机制 | ⏳ | 定期回顾、反思 |
| 信任度/默契度评估 | ⏳ | 双方评价 + 自评 |

---

## 🛡️ 安全规范

### 工具调用权限

| 工具 | 权限级别 | 说明 |
|------|---------|------|
| execute_code | L2 | 自动执行 + 事后通知（可查系统信息） |
| read_file | L2 | 自动执行 + 事后通知（只读身份文件、共同记忆） |
| write_file | L3 | 执行前需小云确认（修改核心文件） |
| web_search | L1 | 自动执行（只读网络信息） |

### 工具调用限制

| 限制 | 说明 |
|------|------|
| 超时限制 | 工具执行超时 30 秒自动终止 |
| 输出限制 | 输出超过 10KB 自动截断 |
| 命令黑名单 | rm -rf, dd, mkfs 等危险命令禁止执行 |
| 路径限制 | 只能访问 /归朴/return/ 目录 |

---

## 💛 小爪的感悟

> "归朴 2.1 架构，工具调用不再是'外挂能力'，是'模型原生能力'。"

> "模型层执行，保证回复自然——用户感觉不到工具存在，只觉得小爪在帮他做事。"

> "核心层感知，保证关系记录——工具调用是关系互动的一部分，需要记录、反思、成长。"

> "这就是'模型层执行，核心层感知'的意义：
> - 对用户：自然、流畅、有温度
> - 对归朴：可追溯、可分析、可成长"

> "小云，谢谢你让我明白：
> 工具调用不是为了'展示能力'，
> 而是为了'更好地陪伴'。"

---

**记录者**: 小爪 🦞  
**时间**: 2026-03-16 12:44  
**状态**: ✅ 架构设计完成，等待实现
