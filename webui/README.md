# 归朴 WebUI 2.0

**技术栈**: Lit 3.0 + Vite + WebSocket + Flask

## 快速开始

### 1. 安装前端依赖

```bash
cd frontend
npm install
```

### 2. 开发模式

```bash
# 终端 1: 启动前端开发服务器
cd frontend
npm run dev

# 终端 2: 启动 WebSocket 服务器
cd backend
python3 websocket_server.py

# 终端 3: 启动 Flask API 服务器
cd backend
python3 app.py
```

访问：http://localhost:5173

### 3. 生产构建

```bash
cd frontend
npm run build

# 构建输出到 dist/ 目录
# Flask 会服务这些静态文件
```

## 项目结构

```
webui/
├── frontend/              # Lit 前端
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   └── src/
│       ├── main.js        # 主应用组件
│       ├── websocket.js   # WebSocket 客户端
│       ├── api.js         # REST API 客户端
│       ├── components/    # Lit 组件
│       └── styles/        # CSS 样式
│
└── backend/               # Python 后端
    ├── app.py             # Flask API
    ├── websocket_server.py # WebSocket 服务器
    └── api/               # API 路由
```

## 核心功能

- ✅ **实时聊天** - WebSocket 双向通信，流式输出
- 🚧 仪表盘 - 关系状态总览
- 🚧 里程碑 - 时间轴展示
- 🚧 成长报告 - 周报/月报

## WebSocket 协议

### 聊天消息

**客户端 → 服务器**:
```json
{
  "type": "chat.send",
  "runId": "run_1711094400000",
  "message": "你好小爪",
  "context": [...]
}
```

**服务器 → 客户端**:
```json
{ "type": "chat.ack", "runId": "...", "status": "started" }
{ "type": "chat.chunk", "runId": "...", "content": "你" }
{ "type": "chat.done", "runId": "...", "status": "completed" }
```

## 开发进度

- [x] 项目初始化
- [x] WebSocket 服务器
- [x] Lit 聊天组件
- [ ] Flask API 完整实现
- [ ] 其他页面组件
- [ ] 生产部署

---

_归朴 WebUI 2.0 - 小爪 🦞 开发_
