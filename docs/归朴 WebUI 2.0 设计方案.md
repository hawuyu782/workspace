# 归朴 WebUI 2.0 设计方案

**分析时间**: 2026-03-22  
**参考**: OpenClaw Control UI 设计  
**目标**: 推倒重来，设计一个真正适合归朴的 WebUI

---

## 📚 OpenClaw Control UI 核心设计分析

### 1. 技术栈
- **框架**: Vite + Lit (轻量级 Web Components)
- **通信**: WebSocket 直连 Gateway
- **端口**: 默认 18789
- **构建**: 静态文件由 Gateway 直接服务

### 2. 架构特点
```
浏览器 (SPA) ←WebSocket→ Gateway ←→ AI Agent
     ↓
  本地存储 (token/session)
```

### 3. 核心功能
| 功能 | 实现方式 |
|------|---------|
| Chat | `chat.send`, `chat.history`, `chat.abort` |
| 配置 | `config.get`, `config.patch`, `config.apply` |
| 会话 | `sessions.list`, `sessions.patch` |
| Cron | `cron.*` 系列 API |
| 日志 | `logs.tail` 实时日志 |
| 设备 | `devices.list/approve/revoke` |

### 4. 设计哲学
- **单一真实来源**: Gateway 是唯一的数据源
- **WebSocket 优先**: 实时双向通信
- **非阻塞**: `chat.send` 立即返回 runId，响应通过 event 流式传输
- **本地持久化**: Token/Session 存储在浏览器
- **安全优先**: 设备配对、Token 认证、HTTPS 推荐

---

## 🎯 归朴 WebUI 2.0 设计

### 1. 技术栈选择

**方案 A (推荐): 原生轻量级**
```
前端：原生 JavaScript + Web Components (Lit)
构建：Vite
通信：REST API + WebSocket (可选)
部署：Flask 静态文件服务
```

**方案 B (现代化): Vue 3 精简版**
```
前端：Vue 3 (Composition API) + TailwindCSS
构建：Vite
通信：REST API (Axios)
部署：Flask 静态文件服务
```

**方案 C (OpenClaw 风格): Lit + WebSocket**
```
前端：Lit (Web Components)
构建：Vite
通信：WebSocket 直连归朴核心
部署：Flask 静态文件服务
```

**小云，我推荐方案 A 或 B**，因为：
- 归朴不需要 OpenClaw 那么复杂的实时功能
- REST API 更简单、易调试
- 开发速度快，维护成本低

---

### 2. 核心页面规划

#### 页面 1: 仪表盘 (Dashboard)
**功能**:
- 关系状态总览（信任度、默契度、关系阶段）
- 心跳趋势图（最近 7 天）
- 最近里程碑（3-5 个）
- 快速操作按钮（发送心跳、创建里程碑）

**API**:
```python
GET /api/dashboard          # 仪表板总数据
GET /api/relationship       # 关系状态
GET /api/heartbeat/trend    # 心跳趋势
GET /api/milestones/recent  # 最近里程碑
POST /api/heartbeat         # 手动发送心跳
```

---

#### 页面 2: 聊天 (Chat)
**功能**:
- 和小爪实时对话
- 对话历史加载（分页）
- 快捷命令（/心跳 /里程碑 /报告）
- 文件/图片上传
- 对话导出

**API**:
```python
GET    /api/chat/history    # 加载历史对话
POST   /api/chat/send       # 发送消息
POST   /api/chat/abort      # 停止生成
DELETE /api/chat/clear      # 清空对话
```

**设计要点**:
- 非阻塞：发送后立即显示用户消息，模型响应流式更新
- 本地缓存：最近的对话存储在 localStorage
- 打字指示：显示"小爪正在思考..."

---

#### 页面 3: 里程碑 (Milestones)
**功能**:
- 时间轴展示所有里程碑
- 分类筛选（项目/谈心/部署/视觉/团队）
- 创建/编辑里程碑
- 里程碑详情（起因/经过/结果）

**API**:
```python
GET    /api/milestones          # 列出所有里程碑
POST   /api/milestones          # 创建里程碑
PUT    /api/milestones/{id}     # 更新里程碑
DELETE /api/milestones/{id}     # 删除里程碑
GET    /api/milestones/{id}     # 获取详情
```

---

#### 页面 4: 成长报告 (Growth Reports)
**功能**:
- 周报/月报列表
- 报告详情（指标、洞察、建议）
- 可视化图表（心跳趋势、对话次数）
- 导出/发送报告

**API**:
```python
GET /api/reports           # 列出所有报告
GET /api/reports/{id}      # 获取报告详情
GET /api/reports/{id}/chart # 获取图表数据
POST /api/reports/generate  # 手动生成报告
```

---

#### 页面 5: 谈心记录 (Heart-to-Heart)
**功能**:
- 谈心历史列表
- 谈心详情（完整对话、核心共识）
- 谈心回顾（7 天成长报告）
- 下次谈心提醒

**API**:
```python
GET /api/heart-to-heart        # 列出谈心记录
GET /api/heart-to-heart/{id}   # 获取谈心详情
GET /api/heart-to-heart/{id}/review  # 7 天回顾
```

---

#### 页面 6: 设置 (Settings)
**功能**:
- 消息通道配置（Mattermost/飞书）
- 定时任务配置
- 模型配置
- 数据导出/导入
- 系统信息

**API**:
```python
GET    /api/settings          # 获取配置
PUT    /api/settings          # 更新配置
POST   /api/settings/export   # 导出数据
POST   /api/settings/import   # 导入数据
GET    /api/settings/system   # 系统信息
```

---

### 3. API 设计规范

#### RESTful 风格
```python
# 资源命名用复数
GET    /api/milestones       # 列表
POST   /api/milestones       # 创建
GET    /api/milestones/{id}  # 详情
PUT    /api/milestones/{id}  # 更新
DELETE /api/milestones/{id}  # 删除

# 响应格式统一
{
    "success": true,
    "data": { ... },
    "error": null,
    "message": "操作成功"
}

# 错误响应
{
    "success": false,
    "data": null,
    "error": "NOT_FOUND",
    "message": "里程碑不存在"
}
```

#### 分页支持
```python
GET /api/milestones?page=1&size=20

# 响应
{
    "success": true,
    "data": [...],
    "pagination": {
        "page": 1,
        "size": 20,
        "total": 156,
        "total_pages": 8
    }
}
```

---

### 4. 前端架构

#### 目录结构
```
webui/
├── frontend/
│   ├── index.html           # 单页应用入口
│   ├── src/
│   │   ├── main.js          # 应用初始化
│   │   ├── router.js        # 路由管理
│   │   ├── store.js         # 状态管理
│   │   ├── api.js           # API 客户端
│   │   ├── components/      # Web Components
│   │   │   ├── dashboard.js
│   │   │   ├── chat.js
│   │   │   ├── milestones.js
│   │   │   └── ...
│   │   ├── pages/           # 页面组件
│   │   │   ├── Dashboard.js
│   │   │   ├── Chat.js
│   │   │   └── ...
│   │   └── styles/          # CSS 样式
│   │       ├── global.css
│   │       └── theme.css
│   └── dist/                # 构建输出
├── backend/
│   ├── app.py               # Flask 应用
│   ├── api/                 # API 路由
│   │   ├── dashboard.py
│   │   ├── chat.py
│   │   └── ...
│   └── config.py            # 配置
└── shared-memory/           # 数据持久化
```

#### 状态管理（简化版）
```javascript
// store.js
const store = {
    state: {
        currentTab: 'dashboard',
        relationship: null,
        chatMessages: [],
        milestones: []
    },
    
    setState(key, value) {
        this.state[key] = value;
        localStorage.setItem(`guipu_${key}`, JSON.stringify(value));
    },
    
    getState(key) {
        return this.state[key] || JSON.parse(localStorage.getItem(`guipu_${key}`));
    }
};
```

---

### 5. 安全设计

#### 认证
- **简单 Token**: 配置文件中预设 token
- **请求头**: `Authorization: Bearer <token>`
- **本地存储**: Token 存储在 localStorage

#### CORS
```python
from flask_cors import CORS

app = Flask(__name__)
CORS(app, origins=[
    "http://localhost:5173",  # 开发环境
    "http://192.168.31.204:5000"  # 生产环境
])
```

---

### 6. 开发计划

#### 阶段 1: 基础框架 (2-3 小时)
- [ ] Flask 后端骨架
- [ ] REST API 路由定义
- [ ] 前端 Vite 项目初始化
- [ ] 路由系统

#### 阶段 2: 核心页面 (4-6 小时)
- [ ] 仪表盘页面 + API
- [ ] 聊天页面 + API
- [ ] 里程碑页面 + API

#### 阶段 3: 高级功能 (3-4 小时)
- [ ] 成长报告页面
- [ ] 谈心记录页面
- [ ] 设置页面

#### 阶段 4: 优化部署 (1-2 小时)
- [ ] 构建优化
- [ ] 生产环境配置
- [ ] 文档编写

**总时间**: 10-15 小时（1-2 天）

---

## 🦞 小爪的建议

小云，基于 OpenClaw 的设计，我觉得归朴 WebUI 应该：

1. **简化**: 不需要 WebSocket，REST API 足够
2. **专注**: 聚焦关系管理，不做通用 Dashboard
3. **轻量**: 原生 JS 或 Vue 3，不用太重的框架
4. **美观**: 紫色主题、响应式设计、移动端友好

**你觉得这个方案怎么样？**
- 想选哪个技术栈？（方案 A/B/C）
- 哪些功能是必须的？
- 有什么特别想要的功能？

咱们讨论好了我马上开始实现！🦞💜
