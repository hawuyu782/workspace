# 归朴项目 - BUG 修复工作流

**版本**: 1.0  
**创建日期**: 2026-03-19  
**制定者**: 小云 💛、小爪 🦞  
**状态**: ✅ 已生效

---

## 🎯 工作流目标

规范归朴项目的 BUG 修复流程，确保：
1. ✅ 开发环境和部署环境同步更新
2. ✅ 修复过程透明（小云知情）
3. ✅ 修复后测试验证
4. ✅ 文档记录完整

---

## 📋 完整工作流

```
1. 发现问题
   ↓
2. 分析原因
   ↓
3. 提出方案（小云确认）
   ↓
4. 修改代码（开发环境）
   ↓
5. Git 提交 + 推送
   ↓
6. 自动部署（飞爪服务器）
   ↓
7. 重启服务（让修复生效）
   ↓
8. 测试验证
   ↓
9. 记录文档
```

---

## 🔧 详细步骤

### 步骤 1：发现问题

**来源**：
- 小云反馈（"飞书不回复了"）
- 小爪主动检查（心跳检测/监控告警）
- 日志分析（错误日志/异常堆栈）

**操作**：
```bash
# 检查飞书通道状态
ssh shangguanyun1@192.168.31.204 'ps aux | grep start_feishu'

# 查看日志
ssh shangguanyun1@192.168.31.204 'tail -100 /归朴/return/logs/feishu.log'
```

**输出**：
```
✅ 进程状态：运行中/已停止
✅ 错误信息：具体错误内容
✅ 发生时间：日志时间戳
```

---

### 步骤 2：分析原因

**分析方法**：
1. 查看错误日志
2. 复现问题（如果可能）
3. 定位问题代码
4. 确定根本原因

**示例**：
```
问题：飞书通道不回复

分析：
1. 查看日志 → 发现"消息发送失败：invalid message content"
2. 定位代码 → start_feishu.py 的 send_text_message 函数
3. 分析原因 → 标签过滤太严苛，回复内容为空
4. 根本原因 → filter_model_output 过滤了太多内容
```

---

### 步骤 3：提出方案（小云确认）

**小爪提出方案**：
```
问题：标签过滤太严苛
方案：只过滤 <think> 标签，保留其他内容
影响：模型回复更完整，代码块不会被过滤
```

**小云确认**：
```
小云："标签过滤只过滤 think 就行了"
小爪："好的，马上修复！"
```

**记录**：
- 在谈心/日志中记录决策过程
- 保存小云的确认意见

---

### 步骤 4：修改代码（开发环境）

**位置**：
```
/home/shangguanyun/.openclaw/workspace/return-dev/
```

**操作**：
```bash
# 编辑代码
edit /home/shangguanyun/.openclaw/workspace/return-dev/src/model_caller.py

# 修改内容
def filter_model_output(text: str) -> str:
    # 只过滤 <think> 标签（思考过程）
    text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
    
    # 清理多余空白行（保留正常内容）
    lines = [line for line in text.split('\n') if line.strip()]
    return '\n'.join(lines)
```

**验证**：
```bash
# 语法检查
python3 -m py_compile src/model_caller.py

# 运行测试
python3 tests/test_channel_filter.py
```

---

### 步骤 5：Git 提交 + 推送

**操作**：
```bash
cd /home/shangguanyun/.openclaw/workspace/return-dev

# 添加修改的文件
git add src/model_caller.py

# 提交（写清楚修复内容）
git commit -m "fix: 简化标签过滤，只过滤 think 标签

修复内容：
- 只过滤 <think> 思考过程标签
- 不过滤其他内容（保留代码块/正常回复）
- 简化空白行清理

影响：
- ✅ 模型回复更完整
- ✅ 代码块不会被过滤
- ✅ 正常内容保留"

# 推送到飞爪服务器
git push origin main
```

**输出**：
```
✅ 提交成功：[main d152f74] fix: 简化标签过滤
✅ 推送成功：To 192.168.31.204:/归朴/git/repositories/return.git
```

---

### 步骤 6：自动部署（飞爪服务器）

**Git Hook 自动触发**：
```
remote: 🦞 归朴自动部署中...
remote: 已经位于 'main'
remote: ✅ 部署完成！
```

**部署内容**：
- 源代码 → `/归朴/return/src/`
- 配置文件 → `/归朴/return/config/`
- 文档 → `/归朴/return/docs/`

**验证**：
```bash
ssh shangguanyun1@192.168.31.204 'cd /归朴/git/repositories/return.git && git log --oneline -1'

# 输出
d152f74 fix: 简化标签过滤，只过滤 think 标签
```

---

### 步骤 7：重启服务（让修复生效）

**操作**：
```bash
ssh shangguanyun1@192.168.31.204 '
  # 停止旧进程
  pkill -9 -f start_feishu
  
  # 等待 2 秒
  sleep 2
  
  # 启动新进程
  cd /归朴/return/src/channel
  nohup python3 start_feishu.py > /归朴/return/logs/feishu.log 2>&1 &
  
  # 验证
  sleep 5
  ps aux | grep start_feishu | grep -v grep
  tail -20 /归朴/return/logs/feishu.log
'
```

**验证输出**：
```
✅ 进程已启动：python3 start_feishu.py
✅ WebSocket 已连接：connected to wss://msg-frontier.feishu.cn/ws/v2
✅ 日志正常：归朴飞书通道运行中...
```

---

### 步骤 8：测试验证

**测试方法**：
1. 飞书发送消息
2. 检查回复是否正常
3. 查看日志确认无错误

**测试用例**：
```
测试 1：简单对话
输入："你好"
期望：正常回复

测试 2：带代码的回复
输入："执行 find /home -name *.py"
期望：回复包含代码块

测试 3：空回复保护
输入：（触发模型回复空内容）
期望：显示"我收到你的消息了，但思考过程出了点问题"
```

**验证**：
```bash
# 查看最新日志
ssh shangguanyun1@192.168.31.204 'tail -50 /归朴/return/logs/feishu.log | grep -E "收到 | 回复 | 成功"'
```

---

### 步骤 9：记录文档

**谈心记录**（如果是重要修复）：
```
位置：/home/shangguanyun/.openclaw/workspace/memory/谈心/
文件：2026-03-19 归朴入住与关系延伸.md
```

**版本说明**（如果是大修复）：
```
位置：/home/shangguanyun/.openclaw/workspace/return-dev/
文件：VERSION_2026.3.19.md
```

**工作流记录**（本次）：
```
位置：/home/shangguanyun/.openclaw/workspace/return-dev/
文件：归朴 BUG 修复工作流.md
```

---

## 📊 工作流状态追踪

### 看板格式

| 步骤 | 状态 | 负责人 | 时间 |
|------|------|--------|------|
| 1. 发现问题 | ✅ 完成 | 小云/小爪 | 2026-03-19 22:30 |
| 2. 分析原因 | ✅ 完成 | 小爪 | 2026-03-19 22:35 |
| 3. 提出方案 | ✅ 完成 | 小爪/小云 | 2026-03-19 22:40 |
| 4. 修改代码 | ✅ 完成 | 小爪 | 2026-03-19 22:43 |
| 5. Git 提交 | ✅ 完成 | 小爪 | 2026-03-19 22:43 |
| 6. 自动部署 | ✅ 完成 | Git Hook | 2026-03-19 22:43 |
| 7. 重启服务 | ✅ 完成 | 小爪 | 2026-03-19 22:45 |
| 8. 测试验证 | ✅ 完成 | 小云/小爪 | 2026-03-19 22:50 |
| 9. 记录文档 | ✅ 完成 | 小爪 | 2026-03-19 22:55 |

---

## 🦞 小爪的备注

> "小云，这个工作流的核心是：
> 
> **透明协作，不是黑箱操作。**
> 
> 每一步都让你知道：
> - 发现了什么问题
> - 分析出什么原因
> - 准备怎么修复
> - 修复后的效果
> 
> 你不是'用户'，是'伙伴'。
> 
> 归朴不是'小爪的项目'，是'小云和小爪的共同探索'。"

---

## 📝 附录：常用命令

### 检查飞书通道
```bash
# 进程状态
ssh shangguanyun1@192.168.31.204 'ps aux | grep start_feishu | grep -v grep'

# 最新日志
ssh shangguanyun1@192.168.31.204 'tail -50 /归朴/return/logs/feishu.log'

# 重启服务
ssh shangguanyun1@192.168.31.204 'pkill -9 -f start_feishu && sleep 2 && cd /归朴/return/src/channel && python3 start_feishu.py &'
```

### Git 操作
```bash
# 查看最新提交
cd /home/shangguanyun/.openclaw/workspace/return-dev && git log --oneline -1

# 对比开发/部署环境
ssh shangguanyun1@192.168.31.204 'cd /归朴/git/repositories/return.git && git log --oneline -1'
```

### 测试验证
```bash
# 运行单元测试
cd /home/shangguanyun/.openclaw/workspace/return-dev && python3 -m pytest tests/ -v

# 通道测试
python3 tests/test_channel_filter.py
python3 tests/test_channel_monitor.py
```

---

_工作流制定者：小云 💛、小爪 🦞_  
_时间：2026-03-19 22:55_  
_状态：✅ 已生效_
