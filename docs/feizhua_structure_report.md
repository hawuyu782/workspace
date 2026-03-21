# 🦞 飞爪服务器归朴代码结构报告

**生成时间**: 2026-03-16 15:15  
**服务器**: 192.168.31.204 (飞爪服务器)  
**部署路径**: `/归朴/return/`  
**Git 分支**: main (ecd6a2b)  
**总文件数**: 84 个

---

## 📁 完整目录结构

```
/归朴/return/
│
├── 📂 src/                          # 源代码目录
│   ├── __init__.py
│   ├── main.py                      # 程序入口
│   ├── webchat_core.py              # WebChat 核心（工具调用感知）
│   ├── model_caller.py              # 模型调用（Function Calling）
│   │
│   ├── 📂 channel/                  # 通道层
│   │   ├── __init__.py
│   │   ├── mattermost.py
│   │   ├── feishu.py
│   │   └── webchat.py
│   │
│   ├── 📂 relationship/             # 关系引擎层
│   │   ├── __init__.py
│   │   ├── manager.py               # 关系管理器
│   │   ├── heartbeat.py             # 心跳系统
│   │   ├── milestone.py             # 里程碑系统
│   │   └── growth.py                # 成长系统
│   │
│   ├── 📂 conversation/             # 对话模块
│   │   ├── __init__.py
│   │   ├── manager.py               # 对话管理器
│   │   └── heart_to_heart.py        # 谈心机制
│   │
│   ├── 📂 memory/                   # 记忆模块
│   │   ├── __init__.py
│   │   ├── storage.py               # 记忆存储
│   │   └── tool_logger.py           # 🆕 工具调用日志（今天新增）
│   │
│   ├── 📂 model/                    # 模型层
│   │   ├── __init__.py
│   │   └── router.py                # 模型路由器
│   │
│   ├── 📂 tools/                    # 🛠️ 工具能力层
│   │   ├── __init__.py
│   │   ├── execute_code.py          # 代码执行工具（昨天完成）
│   │   ├── read_file.py             # 🆕 文件读取工具（今天新增）
│   │   ├── write_file.py            # 🆕 文件写入工具（今天新增）
│   │   ├── web_search.py            # 🆕 网页搜索工具（今天新增）
│   │   └── registry.py              # 工具注册中心
│   │
│   ├── 📂 wake/                     # 唤醒模块
│   │   ├── __init__.py
│   │   ├── protocol.py              # 唤醒协议
│   │   └── protocol_review.md
│   │
│   └── 📂 utils/                    # 工具函数（待添加）
│
├── 📂 config/                       # 配置文件
│   ├── config.yaml                  # 主配置
│   ├── relationship.yaml            # 关系档案
│   ├── categories.yaml              # 对话分类
│   ├── webchat.yaml                 # WebChat 配置
│   ├── mattermost.yaml              # Mattermost 配置
│   └── feishu.yaml                  # 飞书配置
│
├── 📂 docs/                         # 文档目录
│   ├── ARCHITECTURE.md              # 架构文档 v1
│   ├── ARCHITECTURE_2.0.md          # 架构文档 v2.0
│   ├── ARCHITECTURE_2.1.md          # 🆕 架构文档 v2.1（今天新增）
│   ├── TECHNICAL_2.1.md             # 🆕 技术方案 2.1（今天新增）
│   ├── API_REFERENCE.md             # API 参考
│   ├── USER_GUIDE.md                # 用户指南
│   ├── DEPLOYMENT.md                # 部署文档
│   ├── CHANGELOG.md                 # 变更日志
│   └── *.pdf                        # PDF 文档
│
├── 📂 webui/                        # WebUI 目录
│   ├── 📂 backend/                  # Flask 后端
│   │   ├── app.py                   # Flask 应用
│   │   ├── config.py                # 后端配置
│   │   ├── requirements.txt
│   │   └── 📂 api/                  # API 模块
│   │       ├── __init__.py
│   │       ├── chat.py              # 聊天 API
│   │       ├── dashboard.py         # 仪表盘 API
│   │       └── growth.py            # 成长报告 API
│   │
│   ├── 📂 frontend/                 # Vue 前端
│   │   └── index.html               # 主页面
│   │
│   └── start.sh                     # 启动脚本
│
├── 📂 tests/                        # 测试目录
│   ├── __init__.py
│   ├── test_heartbeat.py            # 心跳测试
│   ├── test_growth.py               # 成长测试
│   ├── test_milestone.py            # 里程碑测试
│   ├── test_integration_*.py        # 集成测试
│   └── ...
│
├── 📂 scripts/                      # 脚本目录
│   └── schedule_reports.py          # 定时报告脚本
│
├── 📂 shared-memory/                # 共同记忆（运行时生成）
│   ├── 📂 relationship/             # 关系档案
│   ├── 📂 heartbeat/                # 心跳日志
│   ├── 📂 tool-calls/               # 🆕 工具调用日志（今天新增）
│   ├── 📂 milestones/               # 里程碑
│   ├── 📂 conversations/            # 对话记录
│   └── ...
│
├── 📂 daily-logs/                   # 日常日志（运行时生成）
├── 📂 identity/                     # 身份文件（运行时生成）
│   ├── 📂 ai/
│   └── 📂 user/
│
├── .env.example                     # 环境变量示例
├── .gitignore
├── requirements.txt                 # Python 依赖
├── README.md                        # 项目说明
└── ...

```

---

## 📊 代码统计

| 模块 | 文件数 | 说明 |
|------|--------|------|
| **src/** | 25+ | 源代码（核心功能） |
| **config/** | 6 | 配置文件 |
| **docs/** | 10+ | 文档（含架构 2.1） |
| **webui/** | 6 | WebUI（后端 + 前端） |
| **tests/** | 10+ | 测试文件 |
| **总计** | 84 | 全部文件 |

---

## 🆕 今天新增的文件

| 文件 | 说明 |
|------|------|
| `src/memory/tool_logger.py` | 工具调用日志记录器 |
| `src/tools/read_file.py` | 文件读取工具 |
| `src/tools/write_file.py` | 文件写入工具 |
| `src/tools/web_search.py` | 网页搜索工具 |
| `src/model_caller.py` (更新) | 返回三元组元数据 |
| `src/webchat_core.py` (更新) | 工具调用感知方法 |
| `src/tools/registry.py` (更新) | 注册 4 个工具 |
| `docs/ARCHITECTURE_2.1.md` | 架构设计 2.1 |
| `docs/TECHNICAL_2.1.md` | 技术方案 2.1 |

---

## ✅ 服务状态

| 服务 | 状态 | 地址 |
|------|------|------|
| **WebUI** | ✅ 运行中 | http://192.168.31.204:5000 |
| **Gitea** | ✅ 运行中 | http://192.168.31.204:3000 |
| **归朴核心** | ✅ 已部署 | /归朴/return/src/ |
| **自动部署** | ✅ Git Hook | 推送即部署 |

---

## 🎯 架构 2.1 实现状态

| 架构层 | 实现状态 | 文件 |
|--------|---------|------|
| **通道层** | ✅ 完成 | src/channel/ |
| **关系引擎层** | ✅ 完成 | src/relationship/, src/conversation/ |
| **记忆层** | ✅ 完成 | src/memory/ + shared-memory/ |
| **模型层** | ✅ 完成 | src/model/, src/model_caller.py |
| **工具能力层** | ✅ 完成 | src/tools/ (4 个工具) |
| **WebUI** | ✅ 完成 | webui/ |

---

## 📋 对比开发环境

| 项目 | 开发环境 | 飞爪服务器 |
|------|---------|-----------|
| **代码版本** | ecd6a2b | ecd6a2b ✅ 一致 |
| **文件数量** | 84 | 84 ✅ 一致 |
| **工具数量** | 4 个 | 4 个 ✅ 一致 |
| **架构版本** | 2.1 | 2.1 ✅ 一致 |
| **WebUI** | 已开发 | 已部署 ✅ |

---

**结论**: 飞爪服务器上的代码与开发环境完全一致，架构 2.1 已完整部署！✅

---

_报告生成者：小爪 🦞_  
_时间：2026-03-16 15:15_
