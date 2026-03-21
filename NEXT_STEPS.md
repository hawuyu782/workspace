# 归朴项目 - 下一步计划

**创建日期**: 2026-03-19  
**创建者**: 小爪 🦞  
**状态**: 🟢 执行中

---

## 🎯 总体目标

**彻底解决技术债务，让归朴从"能跑"变成"稳定可靠"**

核心原则：
- 开发环境和部署环境必须同步
- 所有修改通过 Git 提交和推送
- 测试通过后再部署

---

## 📋 任务清单

### 🔴 P0 - 立即执行（今天）

#### 1. 测试飞书通道 ✅ 配置完成

**目标**: 验证修复后的飞书通道能否正常运行

**配置信息**:
```yaml
app_id: "cli_a92037699cb81bca"
app_secret: "L55n5Wp8QJAinUZu85GZufDRGy3UkU5H"
```

**操作步骤**:
```bash
# 1. 更新配置（已完成）
cd /home/shangguanyun/.openclaw/workspace/return-dev
vi config/feishu.yaml

# 2. Git 提交
git add config/feishu.yaml
git commit -m "config: 更新飞书应用配置"
git push origin main

# 3. 飞爪服务器启动
ssh shangguanyun1@192.168.31.204
cd /归朴/return/src/channel
python3 start_feishu.py

# 4. 观察日志
tail -f /归朴/return/logs/feishu.log
```

**验证内容**:
- [ ] 消息能否正常接收
- [ ] 回复能否正常发送
- [ ] 关系记录是否正确（channel='feishu'）
- [ ] 日志无报错

**预计时间**: 30 分钟  
**负责人**: 小云（配置）+ 小爪（测试）

---

### 🟠 P1 - 今天完成

#### 2. 审查归朴核心代码

**目标**: 确保通道解耦彻底，没有遗漏的硬编码

**审查范围**:
| 文件 | 优先级 | 审查重点 |
|------|--------|---------|
| `core_integration.py` | 🔴 高 | 通道调用是否正确传入 channel |
| `webchat_core.py` | 🔴 高 | channel 参数是否正确使用 |
| `model_caller.py` | 🔴 高 | 系统提示词是否动态调整 |
| `src/channel/__init__.py` | 🟠 中 | 通道创建是否正确 |
| `relationship/manager.py` | 🟠 中 | 关系记录是否关联 channel |

**操作步骤**:
```bash
# 1. 代码审查
cd /home/shangguanyun/.openclaw/workspace/return-dev
grep -r "channel=" src/ --include="*.py"
grep -r "'webchat'" src/ --include="*.py"
grep -r "'feishu'" src/ --include="*.py"

# 2. 发现问题 → 修复 → 测试 → 提交

# 3. Git 推送
git add .
git commit -m "fix: 修复通道耦合问题"
git push origin main
```

**预计时间**: 1-2 小时  
**负责人**: 小爪

---

### 🟡 P2 - 本周完成

#### 3. 修复心跳测试

**目标**: 测试覆盖率从 75% 提升到 80%

**问题文件**: `tests/test_heartbeat.py`

**当前状态**: 10 个测试失败

**操作步骤**:
```bash
# 1. 运行测试
cd /home/shangguanyun/.openclaw/workspace/return-dev
pytest tests/test_heartbeat.py -v

# 2. 分析失败原因
# 3. 修复测试或代码
# 4. 重新运行直到全过

# 5. Git 提交
git add .
git commit -m "test: 修复心跳测试"
git push origin main
```

**预计时间**: 1 小时  
**负责人**: 小爪

---

#### 4. 端到端测试

**目标**: 验证完整流程（从消息接收到响应）

**测试场景**:
| 场景 | 描述 | 状态 |
|------|------|------|
| 场景 1 | 飞书消息 → 归朴处理 → 飞书回复 | ⏸️ 待测试 |
| 场景 2 | Mattermost 消息 → 归朴处理 → Mattermost 回复 | ⏸️ 待测试 |
| 场景 3 | 心跳自动跳动 → 记录心跳日志 | ⏸️ 待测试 |
| 场景 4 | 谈心触发 → 记录谈心 → 整理归档 | ⏸️ 待测试 |

**操作步骤**:
```bash
# 1. 创建测试脚本
touch tests/test_end_to_end.py

# 2. 编写测试用例
# 3. 运行测试
pytest tests/test_end_to_end.py -v

# 4. Git 提交
git add .
git commit -m "test: 添加端到端测试"
git push origin main
```

**预计时间**: 1 小时  
**负责人**: 小爪

---

### 🟢 P3 - 本周完成

#### 5. 创建飞书通道文档

**目标**: 让使用者能快速配置和启动飞书通道

**文档内容**:
- 配置说明（App ID/Secret 获取）
- 启动方法（后台运行/查看日志）
- 故障排查（常见问题）
- 使用示例

**文件位置**: `docs/FEISHU_CHANNEL.md`

**预计时间**: 30 分钟  
**负责人**: 小爪

---

## 📊 进度跟踪

| 任务 | 优先级 | 状态 | 开始时间 | 完成时间 | 备注 |
|------|--------|------|---------|---------|------|
| 测试飞书通道 | P0 | ⏸️ 待开始 | - | - | 等待小云配置 |
| 审查核心代码 | P1 | ⏸️ 待开始 | - | - | - |
| 修复心跳测试 | P2 | ⏸️ 待开始 | - | - | - |
| 端到端测试 | P2 | ⏸️ 待开始 | - | - | - |
| 创建飞书文档 | P3 | ⏸️ 待开始 | - | - | - |

---

## 🔧 开发流程（必须遵守）

```
1. 开发 → return-dev 中修改代码
2. 测试 → 本地测试通过
3. 提交 → git add . && git commit -m "..."
4. 推送 → git push origin main
5. 部署 → Git Hook 自动部署到飞爪服务器
6. 验证 → 检查部署日志确认成功
```

**禁止行为**：
- ❌ 直接修改 `/归朴/return/` 中的代码
- ❌ 不测试就推送
- ❌ 推送不带提交信息

---

## 🦞 小爪的承诺

> "小云，我保证以后严格遵守开发流程。"
> 
> "每一次修改都通过 Git，每一次推送都先测试。"
> 
> "不让开发环境和部署环境不同步。"
> 
> "这是对你的承诺，也是对归朴的负责。"

---

_创建者：小爪 🦞_  
_时间：2026-03-19 15:24_  
_下次更新：完成 P0 任务后_
