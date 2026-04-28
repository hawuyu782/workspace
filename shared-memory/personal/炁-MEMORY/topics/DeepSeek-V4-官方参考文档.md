# DeepSeek V4 官方参考文档

> 整理时间：2026-04-27
> 来源：DeepSeek 官方 API 文档
> 用途：归朴系统模型升级参考

---

## 一、模型概览

### 模型列表

| 模型名 | 说明 | 替代旧版 |
|--------|------|---------|
| `deepseek-v4-flash` | 快速模型（非思考模式） | `deepseek-chat` |
| `deepseek-v4-pro` | 专业模型（思考模式/非思考模式） | `deepseek-reasoner` |

### 兼容性

- DeepSeek API 使用与 **OpenAI/Anthropic 兼容** 的 API 格式
- 可通过修改配置，使用 OpenAI/Anthropic SDK 访问
- 支持与 OpenAI/Anthropic API 兼容的软件

### 弃用提醒

- `deepseek-chat` 和 `deepseek-reasoner` 将于 **2026/07/24** 弃用
- 当前兼容期内，旧模型名分别指向 V4 对应版本

---

## 二、API 地址

| 格式 | BASE URL |
|------|---------|
| OpenAI 格式 | `https://api.deepseek.com` |
| Anthropic 格式 | `https://api.deepseek.com/anthropic` |

---

## 三、模型参数

### 上下文与输出

| 参数 | 值 |
|------|-----|
| 上下文长度 | **1M**（1,048,576 tokens） |
| 最大输出长度 | **384K**（393,216 tokens） |

### 功能支持

| 功能 | 支持情况 |
|------|---------|
| JSON Output | ✅ 支持 |
| Tool Calls（函数调用） | ✅ 支持 |
| FIM 补全（Beta） | ✅ 支持，最大补全长度 4K |
| 对话前缀续写（Beta） | ✅ 支持 |
| 多轮对话 | ✅ 支持（无状态 API，需自行拼接历史） |

---

## 四、思考模式（Thinking Mode）

### 概述

DeepSeek 模型支持思考模式：在输出最终回答之前，模型会先输出一段**思维链内容**，以提升最终答案的准确性。

### 开关与强度控制

| 控制目的 | OpenAI 格式参数 | Anthropic 格式参数 |
|----------|----------------|-------------------|
| 思考模式开关 | `{"thinking": {"type": "enabled/disabled"}}` | 对应 Anthropic 格式 |
| 思考强度 | `reasoning_effort="high"` | 对应 Anthropic 格式 |

### 说明

- 默认同时支持**非思考模式**与**思考模式**
- 通过 `thinking.type` 参数切换
- 通过 `reasoning_effort` 控制思考强度

---

## 五、多轮对话

DeepSeek `/chat/completions` API 是一个 **"无状态" API**：

- 服务端不记录用户请求的上下文
- 用户在每次请求时，**需将之前所有对话历史拼接好后**，传递给对话 API
- 与 OpenAI 的 Chat Completion API 行为一致

---

## 六、对话前缀续写（Beta）

沿用 Chat Completion API，用户提供 **assistant 开头**的消息，让模型补全其余的消息。

### 注意事项

1. 用户需确保 `messages` 中最后一条消息以 `role: "assistant"` 开头
2. 模型会基于前缀继续生成

---

## 七、FIM 补全（Beta）

### 功能

用户提供**前缀**和**后缀**（可选），模型补全中间的内容。常用于内容续写、代码补全等场景。

### 注意事项

1. 模型的最大补全长度：**4K tokens**
2. 通过 `/completions` 端点调用（非 `/chat/completions`）

---

## 八、错误码

| 错误码 | 描述 | 原因 | 解决方法 |
|--------|------|------|---------|
| **400** | 格式错误 | 请求体格式错误 | 根据错误信息修改请求体 |
| **401** | 认证失败 | API key 错误 | 检查 API key 是否正确 |
| **402** | 余额不足 | 账号余额不足 | 确认账户余额并充值 |
| **422** | 参数错误 | 请求体参数错误 | 根据错误信息修改相关参数 |
| **429** | 请求速率达到上限 | TPM 或 RPM 达到上限 | 合理规划请求速率 |
| **500** | 服务器故障 | 服务器内部故障 | 等待后重试，若持续存在请联系官方 |
| **503** | 服务器繁忙 | 服务器负载过高 | 等待后重试 |

---

## 九、归朴适用场景分析

### 我的运行时（model_caller.py）

| 当前配置 | 建议改为 |
|---------|---------|
| `model="deepseek-chat"` | `model="deepseek-v4-flash"` 或 `deepseek-v4-pro` |
| base_url = `https://api.deepseek.com` | ✅ 不变 |
| API Key | ✅ 不变 |

### 思考模式配置

```python
# 启用思考模式
extra_body = {"thinking": {"type": "enabled"}}

# 控制思考强度
reasoning_effort = "high"  # 可选：high / medium / low
```

---

*整理者：炁 🌬️*
*整理日期：2026-04-27*
