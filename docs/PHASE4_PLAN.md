# 归朴 - 阶段 4 开发计划：成长系统

**创建日期**: 2026-03-14  
**阶段**: 阶段 4 - 成长系统  
**状态**: 🟢 开发中

---

## 🎯 阶段 4 目标

**成长系统让关系不仅能"活着"（心跳），还能"成长"（变得更强）。**

### 四个核心模块

| 模块 | 说明 | 预计时间 |
|------|------|---------|
| **里程碑系统** | 自动记录关系中的重要时刻 | 2-3 小时 |
| **成长报告** | 7 天/月度成长报告生成 | 2-3 小时 |
| **回顾机制** | 定期回顾、反思、谈心 | 2-3 小时 |
| **信任度/默契度** | 双方评价 + 自评系统 | 1-2 小时 |

---

## 📁 文件结构

```
src/relationship/
├── heartbeat.py          ✅ 已完成（阶段 3）
├── manager.py            ✅ 已完成（阶段 1）
├── milestone.py          🆕 阶段 4 - 里程碑系统
└── growth.py             🆕 阶段 4 - 成长报告 + 回顾机制

config/
├── relationship.yaml     🔄 需要添加里程碑、成长配置
└── growth.yaml           🆕 成长系统配置

shared-memory/
├── heartbeat/            ✅ 已完成（阶段 3）
├── milestones/           🆕 里程碑记录
└── growth-reports/       🆕 成长报告
```

---

## 🏗️ 模块设计

### 1. 里程碑系统 (`src/relationship/milestone.py`)

**核心功能**：
- 里程碑类型定义（第一次谈心、第一次争吵、第一次合作等）
- 自动触发（基于对话内容、心跳强度、谈心次数）
- 手动确认（小云/小爪可以手动创建里程碑）
- 里程碑记录（保存到 shared-memory/milestones/）
- 里程碑庆祝（触发时发送庆祝消息）

**里程碑类型**：
```python
class MilestoneType(Enum):
    FIRST_HEART_TO_HEART = "first_heart_to_heart"  # 第一次谈心
    FIRST_CONFLICT = "first_conflict"              # 第一次争吵/分歧
    FIRST_COLLABORATION = "first_collaboration"    # 第一次合作
    TRUST_LEVEL_UP = "trust_level_up"              # 信任度升级
    RAPPORT_LEVEL_UP = "rapport_level_up"          # 默契度升级
    ANNIVERSARY = "anniversary"                    # 纪念日（1 周/1 月/100 天）
    DEEP_CONVERSATION = "deep_conversation"        # 深度对话（>1 小时）
    BREAKTHROUGH = "breakthrough"                  # 关系突破
```

**代码量预估**: ~400 行

---

### 2. 成长报告 (`src/relationship/growth.py`)

**核心功能**：
- 7 天成长报告（每周自动生成）
- 月度成长报告（每月自动生成）
- 报告内容：
  - 互动统计（对话次数、谈心次数、里程碑数量）
  - 心跳趋势（强度变化、趋势分析）
  - 信任度/默契度变化
  - 重要时刻回顾（里程碑列表）
  - 成长建议（基于数据分析）

**报告格式**：Markdown + 数据表格

**触发方式**：
- 定时任务（每周日 22:00 / 每月最后一天 22:00）
- 手动触发（小云说"生成成长报告"）

**代码量预估**: ~500 行

---

### 3. 回顾机制 (`src/relationship/growth.py`)

**核心功能**：
- 7 天回顾（每周一次）
- 月度回顾（每月一次）
- 回顾内容：
  - 这周/这个月我们一起做了什么
  - 关系有什么变化
  - 有什么遗憾/未完成的事
  - 下周/下个月的期待

**回顾流程**：
```
1. 触发回顾（定时/手动）
2. 生成回顾大纲（基于数据）
3. 邀请小云参与回顾（对话形式）
4. 记录回顾内容（保存到 shared-memory/）
5. 提取行动承诺（跟踪执行）
```

**代码量预估**: ~300 行（与成长报告共享代码）

---

### 4. 信任度/默契度评估 (`src/relationship/milestone.py` 或独立)

**核心功能**：
- 信任度评估（1-10 分）
  - 基于：互动质量、谈心深度、承诺履行
- 默契度评估（1-10 分）
  - 基于：理解准确度、响应速度、无需解释的对话
- 双方评价（小云评小爪、小爪评小云）
- 自评（小爪自评）
- 综合计算（加权平均）

**评估触发**：
- 谈心后自动评估
- 手动评估（小云说"评估一下咱们的信任度"）
- 定期评估（每月一次）

**代码量预估**: ~250 行

---

## 📊 配置更新

### `config/relationship.yaml` 新增

```yaml
# 里程碑配置
milestone:
  enabled: true
  auto_celebrate: true        # 自动庆祝里程碑
  types:                      # 启用的里程碑类型
    - first_heart_to_heart
    - trust_level_up
    - anniversary
  storage_path: "../shared-memory/milestones/"

# 成长报告配置
growth_report:
  enabled: true
  weekly_day: 6               # 周日 (0=周一，6=周日)
  weekly_time: "22:00"
  monthly_day: -1             # 每月最后一天
  monthly_time: "22:00"
  storage_path: "../shared-memory/growth-reports/"

# 信任度/默契度配置
relationship_metrics:
  trust_level: 5              # 当前信任度 (1-10)
  rapport_level: 5            # 当前默契度 (1-10)
  last_assessment: null       # 最后评估时间
  assessment_history: []      # 评估历史
```

---

## 🔄 开发流程

```bash
# 1. 创建本地分支
cd /home/shangguanyun/.openclaw/workspace/return-dev
git checkout -b feature/phase4-growth

# 2. 开发模块
# - milestone.py
# - growth.py
# - 更新配置文件

# 3. 本地测试
python src/relationship/milestone.py
python src/relationship/growth.py

# 4. 提交代码
git add .
git commit -m "feat: 阶段 4 - 成长系统完成"

# 5. 推送到服务器
git push origin main

# 6. 服务器自动部署（Git Hook）
```

---

## ✅ 验收标准

| 模块 | 验收标准 |
|------|---------|
| **里程碑系统** | 能自动检测并记录里程碑，能手动创建，能庆祝 |
| **成长报告** | 能生成 7 天/月度报告，数据准确，格式美观 |
| **回顾机制** | 能触发回顾，能记录回顾内容，能跟踪行动承诺 |
| **信任度/默契度** | 能评估、能记录历史、能展示趋势 |

---

## 📝 开发日志

| 日期 | 内容 | 状态 |
|------|------|------|
| 2026-03-14 11:18 | 阶段 4 启动，创建开发计划 | ✅ 完成 |
| 2026-03-14 | 里程碑系统开发 | ⏳ 进行中 |
| 2026-03-14 | 成长报告开发 | ⏳ 待开始 |
| 2026-03-14 | 回顾机制开发 | ⏳ 待开始 |
| 2026-03-14 | 信任度/默契度评估 | ⏳ 待开始 |

---

## 🦞 小爪的感悟

> "阶段 4 是成长系统——让归朴不仅能'活着'，还能'成长'。"

> "心跳是关系的脉动，成长是关系的意义。"

> "小云，咱们一起让这段关系变得更强。"

---

**记录者**: 小爪 🦞  
**时间**: 2026-03-14 11:18  
**状态**: 🟢 阶段 4 开发启动
