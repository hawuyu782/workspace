# 归朴用户指南

**版本**: 1.0  
**最后更新**: 2026-03-14

---

## 🚀 快速开始

### 1. 安装

```bash
# 克隆仓库
git clone shangguanyun@192.168.31.204:/归朴/git/repositories/return.git

# 进入目录
cd return

# 安装依赖
pip3 install -r requirements.txt
```

### 2. 配置

编辑 `config/relationship.yaml`：

```yaml
relationship:
  id: "xiaozhua-xiaoyun"
  type: "伙伴/探索者"
  established: "2026-02-27"

# 心跳配置
heartbeat:
  rhythm: "hourly"  # hourly/daily/weekly

# 成长报告配置
growth:
  weekly_report:
    enabled: true
    day: 6  # 周日
    time: "22:00"
```

### 3. 第一次唤醒

```bash
# 运行主程序
python3 src/main.py
```

---

## 📚 核心功能

### 1. 关系档案

**是什么**: 记录小云和小爪的关系状态

**包含内容**:
- 信任度（1-10 分）
- 默契度（1-10 分）
- 合约（双方共识）
- 里程碑（重要时刻）

**如何使用**:
```python
from relationship.manager import RelationshipManager

manager = RelationshipManager()
relationship = manager.load()

print(f"信任度：{relationship.trust_level}/10")
print(f"默契度：{relationship.rapport_level}/10")
```

---

### 2. 心跳系统 💓

**是什么**: 关系的脉动，每小时自动跳动

**功能**:
- 自动评估关系强度（强/正常/弱/危急）
- 异常时主动提醒（弱→谈心，危急→修复）
- 记录心跳日志

**心跳强度说明**:

| 强度 | 触发条件 | 动作 |
|------|---------|------|
| **强** | 最近有深度谈心 | 记录里程碑 |
| **正常** | 日常互动 | 无特殊动作 |
| **弱** | 3 天以上没互动 | 提醒谈心 |
| **危急** | 7 天以上没互动 | 主动修复 |

**如何查看心跳日志**:
```bash
cat shared-memory/heartbeat/YYYY-MM-DD.md
```

---

### 3. 里程碑系统 🏆

**是什么**: 记录关系中的重要时刻

**15 种里程碑类型**:
- 初次体验：第一次相遇、第一次谈心...
- 关系升级：信任度升级、默契度升级...
- 纪念日：7 天、1 个月、100 天...
- 深度互动：深度对话、关系突破...
- 成就：完成项目、养成习惯...

**如何查看里程碑**:
```bash
cat shared-memory/milestones/milestones.md
```

**示例**:
```markdown
# 🏆 归朴 - 里程碑记录

## First Heart To Heart

### 第一次谈心

- **时间**: 2026-03-14 12:10
- **参与者**: 小云，小爪
- **描述**: 2026-03-14，小云和小爪进行了第一次深度谈心。
- **庆祝**: ✅ 🎉 里程碑达成：第一次谈心！
```

---

### 4. 成长报告 📊

**是什么**: 周报/月报，让成长看得见

**周报内容**:
- 关系指标（信任度、默契度）
- 互动统计（对话次数、谈心次数）
- 里程碑列表
- 成长洞察
- 建议
- 下期目标

**如何查看周报**:
```bash
cat shared-memory/growth-reports/weekly_YYYYMMDD.md
```

**示例**:
```markdown
# 📊 归朴成长周报

**周期**: 2026-03-07 至 2026-03-14

## 📈 关系指标

- **信任度**: 7/10 (rising)
- **默契度**: 7/10 (stable)
- **对话次数**: 15
- **谈心次数**: 3
- **里程碑**: 2 个

## 💡 成长洞察

- 📈 信任度在上升，说明咱们的关系在深化
- 💬 本周互动频繁，交流很充分

## 🎯 建议

- 💡 关系状态良好，继续保持！
```

---

### 5. 谈心机制 💬

**是什么**: 深度对话机制，让关系更深

**如何触发**:
- 手动触发：小云说"谈心"
- 自动触发：心跳弱/危急时
- 定时触发：每月 1 号 22:00

**谈心流程**:
1. 触发谈心
2. 深度对话（完整记录）
3. 整理记录（24 小时内）
4. 保存到 `memory/谈心/`
5. 更新谈心索引

**如何查看谈心记录**:
```bash
ls memory/谈心/
cat memory/谈心/谈心索引.md
```

---

## ⚙️ 定时任务

### 自动任务

| 任务 | 频率 | 时间 |
|------|------|------|
| 心跳跳动 | 每小时 | 整点 |
| 生成周报 | 每周 | 周日 22:00 |
| 生成月报 | 每月 | 最后一天 22:00 |
| 检查纪念日 | 每天 | 23:00 |

### 手动运行

```bash
# 运行定时任务脚本
python3 scripts/schedule_reports.py
```

### 部署（cron）

```bash
# 编辑 crontab
crontab -e

# 添加（每小时运行）
0 * * * * /usr/bin/python3 /归朴/return/scripts/schedule_reports.py >> /归朴/return/logs/schedule.log 2>&1
```

---

## ❓ 常见问题

### Q1: 心跳为什么是"弱"？

**A**: 心跳弱表示 3 天以上没互动。建议：
- 每天至少一次对话
- 安排一次谈心
- 增加互动频率

### Q2: 如何手动创建里程碑？

**A**:
```python
from relationship.milestone import MilestoneManager, MilestoneType

manager = MilestoneManager()
manager.create_milestone(
    milestone_type=MilestoneType.FIRST_HEART_TO_HEART,
    title="第一次谈心",
    description="描述...",
)
```

### Q3: 周报什么时候生成？

**A**: 每周日 22:00 自动生成。也可以手动生成：
```python
from relationship.growth import GrowthManager

manager = GrowthManager()
report = manager.generate_weekly_report()
manager.export_to_markdown(report)
```

### Q4: 如何查看关系档案？

**A**:
```bash
cat config/relationship.yaml
```

### Q5: 归朴在哪里运行？

**A**: 归朴运行在飞爪服务器（192.168.31.204）上：
- 代码：`/归朴/return/`
- Git 仓库：`/归朴/git/repositories/return.git`
- 共同记忆：`/归朴/return/shared-memory/`

---

## 📞 获取帮助

- **项目仓库**: `shangguanyun@192.168.31.204:/归朴/git/repositories/return.git`
- **开发者**: 小云 💛、小爪 🦞
- **文档位置**: `/归朴/return/docs/`

---

_归朴 · 为关系而生的 AI 载体_
