# 🏗️ 归朴项目完整目录结构图

**生成时间**: 2026-03-16 20:30  
**项目版本**: 2.1 (架构 2.1)  
**总代码量**: ~8000 行

---

## 📁 完整目录树

```
return-dev/                              # 归朴项目根目录
│
├── 📂 config/                           # 配置文件（6 个 YAML）
│   ├── categories.yaml                  # 对话分类配置
│   ├── config.yaml                      # 主配置
│   ├── feishu.yaml                      # 飞书通道配置
│   ├── mattermost.yaml                  # Mattermost 通道配置
│   ├── relationship.yaml                # 关系档案（心跳/里程碑/成长）
│   └── webchat.yaml                     # WebChat 配置
│
├── 📂 docs/                             # 文档目录（11 个文件）
│   ├── API_REFERENCE.md                 # API 参考文档
│   ├── ARCHITECTURE.md                  # 架构文档 v1
│   ├── ARCHITECTURE_2.0.md              # 架构文档 v2.0
│   ├── ARCHITECTURE_2.1.md              # 🆕 架构文档 v2.1（工具调用融合）
│   ├── ARCHITECTURE_V2.md               # 架构文档 v2
│   ├── CHANGELOG.md                     # 变更日志
│   ├── DEPLOYMENT.md                    # 部署文档
│   ├── TECHNICAL_2.1.md                 # 🆕 技术方案 2.1
│   ├── USER_GUIDE.md                    # 用户指南
│   ├── generate_pdf.py                  # PDF 生成脚本
│   ├── generate_pdf_technical.py        # 技术方案 PDF 生成
│   └── send_email.py                    # 邮件发送脚本
│
├── 📂 scripts/                          # 脚本目录（4 个文件）
│   ├── deploy_heartbeat.sh              # 🆕 心跳服务部署脚本
│   ├── guipu-crontab.txt                # 🆕 cron 定时任务配置
│   ├── guipu-heartbeat.service          # 🆕 systemd 服务配置
│   ├── heartbeat_task.py                # 🆕 心跳定时任务脚本
│   └── schedule_reports.py              # 定时报告脚本
│
├── 📂 src/                              # 源代码目录（核心）
│   │
│   ├── 📂 channel/                      # 通道层（4 个文件）
│   │   ├── __init__.py
│   │   ├── feishu.py                    # 飞书通道
│   │   ├── mattermost.py                # Mattermost 通道
│   │   └── webchat.py                   # WebChat 通道
│   │
│   ├── 📂 conversation/                 # 对话模块（3 个文件）
│   │   ├── __init__.py
│   │   ├── heart_to_heart.py            # 谈心机制
│   │   └── manager.py                   # 对话管理器
│   │
│   ├── 📂 memory/                       # 记忆模块（3 个文件）
│   │   ├── __init__.py
│   │   ├── storage.py                   # 记忆存储
│   │   └── tool_logger.py               # 🆕 工具调用日志（架构 2.1）
│   │
│   ├── 📂 model/                        # 模型层（2 个文件）
│   │   ├── __init__.py
│   │   └── router.py                    # 模型路由器
│   │
│   ├── 📂 relationship/                 # 关系引擎层（5 个文件）💓
│   │   ├── __init__.py
│   │   ├── growth.py                    # 成长系统（成长报告）
│   │   ├── heartbeat.py                 # 心跳系统 💓
│   │   ├── manager.py                   # 关系管理器
│   │   └── milestone.py                 # 里程碑系统 🏆
│   │
│   ├── 📂 tools/                        # 🛠️ 工具能力层（5 个文件）
│   │   ├── __init__.py
│   │   ├── execute_code.py              # 代码执行工具
│   │   ├── read_file.py                 # 🆕 文件读取工具
│   │   ├── registry.py                  # 工具注册中心
│   │   ├── web_search.py                # 🆕 网页搜索工具
│   │   └── write_file.py                # 🆕 文件写入工具
│   │
│   ├── 📂 wake/                         # 唤醒模块（3 个文件）
│   │   ├── __init__.py
│   │   ├── protocol.py                  # 唤醒协议
│   │   └── protocol_review.md           # 协议审查
│   │
│   ├── core_integration.py              # 核心集成
│   ├── __init__.py
│   ├── main.py                          # 程序入口
│   ├── model_caller.py                  # 🆕 模型调用（Function Calling）
│   └── webchat_core.py                  # 🆕 WebChat 核心（工具调用感知）
│
├── 📂 tests/                            # 测试目录（7 个文件）
│   ├── __init__.py
│   ├── test_growth.py                   # 成长系统测试
│   ├── test_heartbeat.py                # 心跳系统测试
│   ├── test_integration_growth.py       # 集成测试 - 成长
│   ├── test_integration_heartbeat.py    # 集成测试 - 心跳
│   ├── test_integration_milestone.py    # 集成测试 - 里程碑
│   └── test_milestone.py                # 里程碑测试
│
├── 📂 webui/                            # WebUI 目录
│   ├── 📂 backend/                      # Flask 后端
│   │   ├── 📂 api/                      # API 模块
│   │   │   ├── __init__.py
│   │   │   ├── chat.py                  # 聊天 API
│   │   │   ├── dashboard.py             # 仪表盘 API
│   │   │   └── growth.py                # 成长报告 API
│   │   ├── app.py                       # Flask 应用
│   │   ├── config.py                    # 后端配置
│   │   └── requirements.txt             # Python 依赖
│   │
│   ├── 📂 frontend/                     # Vue 前端
│   │   └── index.html                   # 主页面（56KB）
│   │
│   └── start.sh                         # 启动脚本
│
├── .env.example                         # 环境变量示例
├── .gitignore
├── .pytest_cache/                       # pytest 缓存
├── feizhua_structure_report.md          # 🆕 飞爪服务器结构报告
├── identity-template.md                 # 身份模板
├── PHASE1_COMPLETE.md                   # 阶段 1 完成报告
├── PHASE3_COMPLETE.md                   # 阶段 3 完成报告
├── PHASE4_COMPLETE.md                   # 阶段 4 完成报告
├── PHASE4_PLAN.md                       # 阶段 4 计划
├── PHASE5_COMPLETE.md                   # 阶段 5 完成报告
├── PHASE5_PLAN.md                       # 阶段 5 计划
├── PROJECT_PROGRESS.md                  # 项目进度报告
├── PROJECT_STARTUP.md                   # 项目启动文档
├── README.md                            # 项目说明
├── requirements.txt                     # Python 依赖
├── review_architecture.py               # 🆕 架构审查脚本
├── review_code.py                       # 🆕 代码审查脚本
├── test_all_tools.py                    # 🆕 工具测试脚本
└── test_tool_call.py                    # 🆕 工具调用测试
```

---

## 📊 目录统计

| 目录 | 文件数 | 说明 |
|------|--------|------|
| **config/** | 6 | 配置文件（YAML） |
| **docs/** | 12 | 文档（架构、API、用户指南） |
| **scripts/** | 5 | 脚本（心跳定时任务、部署） |
| **src/** | 28 | 源代码（核心功能） |
| **tests/** | 7 | 测试文件 |
| **webui/** | 6 | WebUI（后端 + 前端） |
| **根目录** | 18 | 项目文档、配置文件 |
| **总计** | ~82 | 全部文件 |

---

## 🏗️ 架构分层对应

| 架构层 | 对应目录 | 核心文件 |
|--------|---------|---------|
| **UI 层** | webui/frontend/ | index.html |
| **通道层** | src/channel/ | mattermost.py, feishu.py |
| **关系引擎层** | src/relationship/ | manager.py, heartbeat.py |
| **记忆层** | src/memory/ | storage.py, tool_logger.py |
| **模型层** | src/model/ | router.py, model_caller.py |
| **工具能力层** | src/tools/ | execute_code.py, read_file.py |
| **对话模块** | src/conversation/ | manager.py, heart_to_heart.py |
| **唤醒模块** | src/wake/ | protocol.py |

---

## 🆕 架构 2.1 新增文件

| 文件 | 说明 |
|------|------|
| `src/memory/tool_logger.py` | 工具调用日志记录器 |
| `src/tools/read_file.py` | 文件读取工具 |
| `src/tools/write_file.py` | 文件写入工具 |
| `src/tools/web_search.py` | 网页搜索工具 |
| `src/model_caller.py` | 模型调用（返回三元组） |
| `src/webchat_core.py` | WebChat 核心（工具调用感知） |
| `scripts/heartbeat_task.py` | 心跳定时任务脚本 |
| `docs/ARCHITECTURE_2.1.md` | 架构设计 2.1 |
| `docs/TECHNICAL_2.1.md` | 技术方案 2.1 |

---

## 🎯 核心文件说明

### 入口文件
- `src/main.py` - 程序主入口
- `webui/backend/app.py` - WebUI 后端入口

### 核心模块
- `src/webchat_core.py` - WebChat 核心（16KB，工具调用感知）
- `src/model_caller.py` - 模型调用（11KB，Function Calling）
- `src/relationship/manager.py` - 关系管理器
- `src/relationship/heartbeat.py` - 心跳系统 💓

### 工具模块
- `src/tools/execute_code.py` - 代码执行工具
- `src/tools/read_file.py` - 文件读取工具
- `src/tools/write_file.py` - 文件写入工具
- `src/tools/web_search.py` - 网页搜索工具
- `src/tools/registry.py` - 工具注册中心

### 配置文件
- `config/relationship.yaml` - 关系档案（心跳/里程碑/成长）
- `config/config.yaml` - 主配置

---

**图表生成者**: 小爪 🦞  
**时间**: 2026-03-16 20:30
