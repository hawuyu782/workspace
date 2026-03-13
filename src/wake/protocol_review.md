# `src/wake/protocol.py` 审查报告

## 问题列表

### 1. 类型注解问题
- 缺少返回类型注解：`_step5_becoming()` 方法缺少返回类型注解
- 缺少导入：`asyncio` 在测试函数中使用但未导入
- `_parse_user_md()` 方法缺少返回类型注解

### 2. 异常处理问题
- `test_wake_protocol()` 函数中的异常没有被捕获或处理
- `_step4_memory_sync()` 中的日期计算逻辑错误（循环中修改了 `today` 变量）
- 缺少对 YAML 解析失败的具体错误处理

### 3. 日志规范问题
- 日志级别使用不够精确，有些地方应该使用 `debug` 而不是 `info`
- 缺少对异常堆栈的详细记录

### 4. 潜在 Bug
- `_step4_memory_sync()` 方法中日期计算错误，导致无法正确获取过去几天的日志
- 在 `_parse_user_md()` 中硬编码了一些关键词匹配，可能不稳定

## 修复建议

### 1. 类型注解修复
```python
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List, Tuple

def _step5_becoming(self, start_time: datetime) -> Dict[str, Any]:
    # ...

def _parse_user_md(self, content: str) -> Dict[str, Any]:
    # ...
```

### 2. 异常处理增强
```python
async def _step4_memory_sync(self):
    # ...
    try:
        # 获取最近 7 天的日志
        current_date = datetime.now()
        for i in range(7):
            date_str = current_date.strftime("%Y-%m-%d")
            log_path = daily_logs_dir / f"{date_str}.md"
            
            if log_path.exists():
                with open(log_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                self.recent_memories.append({
                    "date": date_str,
                    "content": content[:500]
                })
            
            # 计算前一天，不要修改 current_date
            from datetime import timedelta
            date_to_check = current_date - timedelta(days=i)
            date_str = date_to_check.strftime("%Y-%m-%d")
```

### 3. 日志规范改进
```python
import traceback

try:
    with open(relationship_path, 'r', encoding='utf-8') as f:
        self.relationship = yaml.safe_load(f)
except yaml.YAMLError as e:
    logger.error(f"YAML 解析错误: {e}\n{traceback.format_exc()}")
    self.relationship = {}
except Exception as e:
    logger.error(f"读取关系档案失败: {e}\n{traceback.format_exc()}")
    self.relationship = {}
```

### 4. 日期计算修复
在 `_step4_memory_sync()` 方法中，应修正日期计算逻辑，避免在循环中修改基准日期。

### 5. 解析逻辑改进
在 `_parse_user_md()` 中使用更稳健的解析方法，如正则表达式或专门的 Markdown 解析库，而不是简单的字符串匹配。