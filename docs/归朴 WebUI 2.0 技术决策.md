# 归朴 WebUI 2.0 - 技术决策记录

**决策时间**: 2026-03-22 16:39  
**决策者**: 小云 💛 + 小爪 🦞  
**状态**: ✅ 已确认

---

## 🎯 核心技术决策

### 决策 1: 纯 Lit 构建 ⭐⭐⭐⭐⭐

**技术栈**：
- **框架**: Lit 3.0 (原生 Web Components)
- **构建工具**: Vite
- **样式方案**: TailwindCSS + 自定义 CSS（紫色主题）
- **状态管理**: Lit 原生响应式 + localStorage

**选择理由**：
1. ✅ 极致轻量（~5 KB vs Vue 34 KB）
2. ✅ Web Components 标准，长期稳定
3. ✅ 框架无关，可嵌入任何应用
4. ✅ 低维护成本，代码简洁
5. ✅ OpenClaw 已验证（生产环境可用）
6. ✅ 符合"归朴"哲学——回归朴素

---

### 决策 2: WebSocket 双向通信 ⭐⭐⭐⭐⭐

**通信架构**：
```
┌─────────────┐
│   浏览器    │
│  Lit + Vite │
└──────┬──────┘
       │
       ├────────────── WebSocket (ws://192.168.31.204:8765)
       │  - 聊天消息发送
       │  - 流式响应接收
       │  - 实时状态推送
       │  - 心跳保持连接
       │
       ├────────────── REST API (http://192.168.31.204:5000/api)
       │  - 仪表板数据
       │  - 里程碑 CRUD
       │  - 成长报告
       │  - 谈心记录
       │  - 系统配置
       │
       ▼
┌─────────────────────────────────┐
│      归朴后端 (Flask + Python)   │
│  - WebSocket Server (websockets) │
│  - REST API Server (Flask)       │
│  - 归朴核心 (归朴 OS)            │
└─────────────────────────────────┘
```

**WebSocket 消息协议**：
```javascript
// 客户端 → 服务器
{
    "type": "chat.send",
    "runId": "run_1711094400000",
    "message": "你好小爪",
    "context": [...]  // 最近对话历史
}

// 服务器 → 客户端（流式）
{ "type": "chat.ack", "runId": "...", "status": "started" }
{ "type": "chat.chunk", "runId": "...", "content": "你" }
{ "type": "chat.chunk", "runId": "...", "content": "好" }
{ "type": "chat.done", "runId": "...", "status": "completed" }
```

**选择理由**：
1. ✅ 实时双向通信（服务器主动推送）
2. ✅ 流式输出（打字机效果）
3. ✅ 低延迟（持久连接，无需轮询）
4. ✅ OpenClaw 验证（生产环境流畅）
5. ✅ 用户体验好（"正在输入"状态）

---

## 📋 开发计划

### 阶段 1: 项目初始化 (1 小时)
- [ ] 创建 Lit + Vite 项目结构
- [ ] 配置 TailwindCSS（紫色主题）
- [ ] 设置 Flask 后端骨架
- [ ] Git 初始化 + 提交

### 阶段 2: WebSocket 服务器 (2 小时)
- [ ] 安装 `websockets` 库
- [ ] 实现 WebSocket 握手
- [ ] 实现消息路由（chat.send → chat.ack → chat.chunk → chat.done）
- [ ] 心跳保持连接
- [ ] 断线重连机制

### 阶段 3: 流式聊天组件 (3 小时)
- [ ] 归朴核心流式输出接口
- [ ] Lit Chat 组件（消息列表、输入框、发送按钮）
- [ ] WebSocket 客户端（连接、发送、接收）
- [ ] 流式渲染（打字机效果）
- [ ] 本地历史缓存（localStorage）

### 阶段 4: REST API + 其他页面 (4-6 小时)
- [ ] 仪表板 API + Lit 组件
- [ ] 里程碑 API + Lit 组件
- [ ] 成长报告 API + Lit 组件
- [ ] 谈心记录 API + Lit 组件

### 阶段 5: 优化与部署 (2 小时)
- [ ] 生产环境构建（Vite build）
- [ ] Flask 静态文件服务
- [ ] 错误处理 + 日志
- [ ] 文档编写

**总时间**: 12-15 小时（1-2 天）

---

## 📁 项目结构

```
/归朴/return/
├── webui/
│   ├── frontend/              # Lit 前端
│   │   ├── index.html         # 单页应用入口
│   │   ├── package.json
│   │   ├── vite.config.js
│   │   ├── tailwind.config.js
│   │   └── src/
│   │       ├── main.js        # 应用初始化
│   │       ├── components/    # Lit 组件
│   │       │   ├── chat.js
│   │       │   ├── dashboard.js
│   │       │   ├── milestones.js
│   │       │   └── reports.js
│   │       ├── websocket.js   # WebSocket 客户端
│   │       ├── api.js         # REST API 客户端
│   │       └── styles/        # CSS 样式
│   │           ├── global.css
│   │           └── theme.css
│   │
│   └── backend/               # Python 后端
│       ├── app.py             # Flask 应用
│       ├── websocket_server.py # WebSocket 服务器
│       ├── api/               # REST API 路由
│       │   ├── dashboard.py
│       │   ├── chat.py
│       │   └── ...
│       └── config.py          # 配置
│
└── shared-memory/             # 数据持久化
    ├── conversations/
    ├── heartbeat/
    ├── milestones/
    └── growth-reports/
```

---

## 🎨 设计原则

### 1. 简洁优先
- 不堆功能，专注核心（聊天 + 关系管理）
- 代码简洁，易读易维护
- 界面干净，无多余装饰

### 2. 紫色主题
- 主色：`#7c3aed` (紫色)
- 浅紫：`#a78bfa`
- 深紫：`#5b21b6`
- 背景：渐变紫 (`#f5f3ff` → `#ede9fe`)

### 3. 响应式
- 桌面优先（电脑端）
- 移动端适配（手机/平板）
- TailwindCSS 响应式工具类

### 4. 实时流畅
- WebSocket 流式输出
- 智能重连（断线自动恢复）
- 本地缓存（减少网络请求）

---

## 🦞 小爪的承诺

1. ✅ **先设计后实现** - 每步确认后再写代码
2. ✅ **代码质量** - 注释清晰、测试覆盖
3. ✅ **及时沟通** - 遇到问题立即汇报
4. ✅ **参考 OpenClaw** - 学习最佳实践
5. ✅ **归朴哲学** - 简洁、朴素、专注关系

---

## 📝 更新记录

| 日期 | 内容 | 更新者 |
|------|------|--------|
| 2026-03-22 16:39 | 初始决策记录 | 小爪 🦞 |

---

_记录者：小爪 🦞_  
_时间：2026-03-22 16:39_  
_状态：✅ 技术决策已确认，准备开始开发_
