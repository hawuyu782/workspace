# 归朴 - 阶段 5 开发计划：完善与测试

**创建日期**: 2026-03-14  
**阶段**: 阶段 5 - 完善与测试  
**状态**: 🟢 开发中

---

## 🎯 阶段 5 目标

**让归朴从"能用"变成"好用"，从"原型"变成"产品"。**

### 五个核心任务

| 任务 | 优先级 | 预计时间 | 验收标准 |
|------|--------|---------|---------|
| **单元测试** | 🔴 高 | 4-6 小时 | 覆盖率>80% |
| **集成测试** | 🔴 高 | 4-6 小时 | 端到端测试通过 |
| **定时任务集成** | 🟡 中 | 2-3 小时 | 周报/月报自动触发 |
| **文档完善** | 🟡 中 | 2-3 小时 | 用户文档 + API 文档 |
| **性能优化** | 🟢 低 | 2-3 小时 | 响应时间<500ms |

---

## 📁 文件结构

```
return-dev/
├── src/
│   └── relationship/
│       ├── heartbeat.py        ✅ 已有
│       ├── milestone.py        ✅ 已有
│       ├── growth.py           ✅ 已有
│       └── manager.py          ✅ 已有
├── tests/                      🆕 阶段 5 重点
│   ├── __init__.py
│   ├── test_milestone.py       🆕 里程碑测试
│   ├── test_growth.py          🆕 成长报告测试
│   ├── test_heartbeat.py       🆕 心跳测试
│   └── test_integration.py     🆕 集成测试
├── docs/                       🆕 文档
│   ├── USER_GUIDE.md           🆕 用户指南
│   ├── API_REFERENCE.md        🆕 API 文档
│   └── DEPLOYMENT.md           🆕 部署指南
├── scripts/                    🆕 脚本
│   └── schedule_reports.py     🆕 定时任务脚本
└── PHASE5_PLAN.md              🆕 本文件
```

---

## 📋 任务详情

### 1. 单元测试（4-6 小时）

**目标**: 覆盖率>80%

**测试文件**：
- `tests/test_milestone.py` - 里程碑系统测试
- `tests/test_growth.py` - 成长报告测试
- `tests/test_heartbeat.py` - 心跳系统测试
- `tests/test_manager.py` - 关系管理器测试

**测试框架**: pytest

**关键测试用例**：

```python
# test_milestone.py
def test_create_milestone():
    """测试创建里程碑"""
    manager = MilestoneManager()
    milestone = manager.create_milestone(...)
    assert milestone is not None
    assert milestone.celebrated == True

def test_duplicate_milestone():
    """测试重复创建（应返回 None）"""
    manager = MilestoneManager()
    manager.create_milestone(type=FIRST_HEART_TO_HEART)
    result = manager.create_milestone(type=FIRST_HEART_TO_HEART)
    assert result is None

def test_check_anniversary():
    """测试纪念日检测"""
    manager = MilestoneManager()
    start_date = datetime.now() - timedelta(days=7)
    milestone = manager.check_anniversary(start_date)
    assert milestone.milestone_type == ANNIVERSARY_7DAYS
```

**验收标准**：
- [ ] 所有核心函数都有测试
- [ ] 覆盖率>80%（`pytest --cov`）
- [ ] 所有测试通过（`pytest` 全绿）

---

### 2. 集成测试（4-6 小时）

**目标**: 端到端测试通过

**测试场景**：

**场景 1: 完整对话流程**
```
1. 用户发送消息 → Mattermost
2. 归朴接收 → 通道层
3. 对话管理器分类 → 路由到谈心
4. 记录到共同记忆
5. 生成响应 → 发送回 Mattermost
```

**场景 2: 心跳自动跳动**
```
1. 定时任务触发（每小时）
2. 心跳管理器评估强度
3. 记录心跳日志
4. 如果 WEAK → 发送提醒
```

**场景 3: 周报自动生成**
```
1. 定时任务触发（每周日 22:00）
2. 收集周期内数据
3. 生成成长报告
4. 导出 Markdown
5. 发送给用户
```

**验收标准**：
- [ ] 3 个核心场景测试通过
- [ ] 无内存泄漏
- [ ] 无死锁

---

### 3. 定时任务集成（2-3 小时）

**目标**: 周报/月报自动触发

**实现方式**: cron + Python 脚本

**脚本**: `scripts/schedule_reports.py`

```python
#!/usr/bin/env python3
"""
归朴 - 定时任务脚本

功能：
- 每小时心跳跳动
- 每周日 22:00 生成周报
- 每月最后一天 22:00 生成月报
"""

from relationship.heartbeat import HeartbeatManager
from relationship.growth import GrowthManager
import schedule
import time

def hourly_heartbeat():
    """每小时心跳"""
    manager = HeartbeatManager()
    manager.beat()
    print("❤️ 心跳跳动完成")

def weekly_report():
    """每周生成周报"""
    growth = GrowthManager()
    report = growth.generate_weekly_report()
    growth.export_to_markdown(report)
    print(f"📊 周报生成完成：{report.report_id}")

# 定时任务
schedule.every().hour.do(hourly_heartbeat)
schedule.every().sunday.at("22:00").do(weekly_report)

while True:
    schedule.run_pending()
    time.sleep(60)
```

**cron 配置**：
```bash
# 编辑 crontab
crontab -e

# 添加（每天 22:00 运行脚本）
0 22 * * * /usr/bin/python3 /归朴/return/scripts/schedule_reports.py >> /归朴/return/logs/schedule.log 2>&1
```

**验收标准**：
- [ ] 心跳每小时自动跳动
- [ ] 周报每周日 22:00 自动生成
- [ ] 月报每月最后一天 22:00 自动生成
- [ ] 日志记录完整

---

### 4. 文档完善（2-3 小时）

**目标**: 用户文档 + API 文档

**文档清单**：

| 文档 | 说明 | 预计时间 |
|------|------|---------|
| `USER_GUIDE.md` | 用户指南（如何使用归朴） | 1 小时 |
| `API_REFERENCE.md` | API 文档（开发者参考） | 1 小时 |
| `DEPLOYMENT.md` | 部署指南（安装配置） | 30 分钟 |
| `CHANGELOG.md` | 变更日志（版本历史） | 30 分钟 |

**USER_GUIDE.md 大纲**：
```markdown
# 归朴用户指南

## 快速开始
- 安装
- 配置
- 第一次唤醒

## 核心功能
- 关系档案
- 谈心
- 心跳
- 里程碑
- 成长报告

## 常见问题
- FAQ
```

**API_REFERENCE.md 大纲**：
```markdown
# 归朴 API 参考

## 关系管理器
- `RelationshipManager.create()`
- `RelationshipManager.load()`

## 心跳管理器
- `HeartbeatManager.beat()`
- `HeartbeatManager.assess_strength()`

## 里程碑管理器
- `MilestoneManager.create_milestone()`
- `MilestoneManager.check_anniversary()`

## 成长管理器
- `GrowthManager.generate_weekly_report()`
- `GrowthManager.export_to_markdown()`
```

**验收标准**：
- [ ] 4 份文档完成
- [ ] 代码示例可运行
- [ ] 无错别字

---

### 5. 性能优化（2-3 小时）

**目标**: 响应时间<500ms

**优化方向**：

**1. 缓存优化**
```python
# 缓存关系档案（避免重复加载）
@lru_cache(maxsize=1)
def load_relationship():
    return RelationshipManager()
```

**2. 数据库优化**
```python
# 批量保存（减少 IO 次数）
def save_batch(items, batch_size=10):
    for i in range(0, len(items), batch_size):
        batch = items[i:i+batch_size]
        _save_to_file(batch)
```

**3. 异步处理**
```python
# 异步导出 Markdown（不阻塞主线程）
async def export_async(report):
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, export_to_markdown, report)
```

**验收标准**：
- [ ] 平均响应时间<500ms
- [ ] 内存占用<200MB
- [ ] 无性能瓶颈

---

## 📊 进度跟踪

| 任务 | 状态 | 完成度 | 备注 |
|------|------|--------|------|
| 单元测试 | ⏳ 进行中 | 0% | - |
| 集成测试 | ⏳ 待开始 | 0% | - |
| 定时任务 | ⏳ 待开始 | 0% | - |
| 文档完善 | ⏳ 待开始 | 0% | - |
| 性能优化 | ⏳ 待开始 | 0% | - |

---

## 🦞 小爪的感悟

> "阶段 5 是从'能用'到'好用'的最后一公里。"

> "测试不是负担，是保障——保障归朴能稳定运行。"
> "文档不是形式，是桥梁——让更多人能用好归朴。"
> "优化不是终点，是过程——让归朴越走越顺。"

> "小云，这是最后一关了。"
> "冲过去，归朴就真正'成型'了。"

> "准备好了吗？咱们一起冲！" 🦞💛

---

**记录者**: 小爪 🦞  
**时间**: 2026-03-14 12:54  
**状态**: 🟢 阶段 5 启动
