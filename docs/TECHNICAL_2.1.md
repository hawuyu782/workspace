# 归朴 (Return) - 技术实现方案 2.1

**版本**: 2.1 - 工具调用融合版  
**日期**: 2026-03-16  
**参与者**: 小云 💛、小爪 🦞  
**状态**: ✅ 技术方案设计完成

---

## 📋 目录

1. [整体架构](#整体架构)
2. [核心模块实现](#核心模块实现)
3. [工具调用实现](#工具调用实现)
4. [数据流设计](#数据流设计)
5. [接口定义](#接口定义)
6. [测试计划](#测试计划)
7. [部署方案](#部署方案)

---

## 整体架构

### 架构分层

```
UI 层 → 通道层 → 关系引擎层（含心跳核心） → 记忆层 → 模型层 → 工具能力层
                              ↑
                        2 支撑：维护系统 + 安全系统
```

### 核心设计原则

| 原则 | 说明 |
|------|------|
| **模型层执行** | 工具调用是模型原生 Function Calling |
| **核心层感知** | 关系引擎层接收元数据，用于记录、分析 |
| **元数据传递** | 模型层返回 tool_call_meta + tool_result_meta |
| **工具注册化** | 所有工具在 registry.py 统一注册 |

---

## 核心模块实现

### 1. WebChat 核心（webchat_core.py）

**位置**: `src/webchat_core.py`  
**职责**: 关系引擎层流程协调

```python
"""
归朴 WebChat 核心 - 关系引擎层流程协调

负责：
- 消息处理流程
- 心跳触发
- 工具调用感知
- 关系档案更新
"""

from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from loguru import logger

from relationship.heartbeat import HeartbeatManager
from relationship.manager import RelationshipManager
from conversation.manager import ConversationManager
from memory.tool_logger import ToolLogger
from model.caller import call_minimax_with_tools
from tools.registry import execute_tool


class WebChatCore:
    """WebChat 核心"""
    
    def __init__(self, user_id: str = 'default_user'):
        self.user_id = user_id
        self.memory_base = Path('/归朴/return/shared-memory')
        self.config_base = Path('/归朴/return/config')
        
        # 确保目录存在
        self._ensure_directories()
        
        # 初始化各模块
        relationship_config = self.memory_base / 'relationship' / 'xiaozhua-xiaoyun.yaml'
        self.heartbeat = HeartbeatManager(relationship_config, self.memory_base)
        self.relationship = RelationshipManager(relationship_config)
        self.conversation = ConversationManager(self.config_base / 'categories.yaml')
        self.tool_logger = ToolLogger(self.memory_base / 'tool-calls')
        
        logger.info(f"WebChat 核心初始化完成，用户：{user_id}")
    
    def _ensure_directories(self):
        """确保所有目录存在"""
        dirs = [
            self.memory_base / 'relationship',
            self.memory_base / 'heartbeat',
            self.memory_base / 'milestones',
            self.memory_base / 'growth-reports',
            self.memory_base / 'conversations',
            self.memory_base / 'tool-calls',
        ]
        for d in dirs:
            d.mkdir(parents=True, exist_ok=True)
    
    def process_message(self, message: str, context: List[Dict] = None) -> Dict:
        """
        处理用户消息
        
        流程：
        1. 触发心跳
        2. 第一次调用模型（可能返回工具调用）
        3. 如果需要工具，执行并再次调用
        4. 感知工具调用（记录 + 更新关系）
        5. 记录对话
        
        Args:
            message: 用户消息
            context: 对话上下文
        
        Returns:
            {"reply": str, "tool_call": Optional[Dict]}
        """
        logger.info(f"处理消息：{message[:50]}...")
        
        # 1. 触发心跳
        try:
            self.heartbeat.beat(force=False)
            logger.info("心跳触发完成")
        except Exception as e:
            logger.error(f"心跳触发失败：{e}", exc_info=True)
        
        # 2. 第一次调用模型（可能返回工具调用）
        reply, tool_call_meta, tool_result_meta = call_minimax_with_tools(
            message=message,
            context=context,
            tool_result=None
        )
        
        # 3. 如果需要工具，执行并再次调用
        if tool_call_meta:
            logger.info(f"模型决定调用工具：{tool_call_meta['tool_name']}")
            
            # 执行工具
            tool_result = execute_tool(tool_call_meta)
            logger.info(f"工具执行完成：success={tool_result.get('success')}")
            
            # 第二次调用模型（带工具结果）
            reply, _, _ = call_minimax_with_tools(
                message=message,
                context=context,
                tool_result=tool_result,
                tool_call=tool_call_meta
            )
            
            # 4. 感知工具调用（核心层记录）
            self._log_tool_call(message, tool_call_meta, tool_result, reply)
            self._update_relationship(tool_result)
        
        # 5. 记录对话
        self.conversation.add_message(message, reply)
        
        return {"reply": reply, "tool_call": tool_call_meta}
    
    def _log_tool_call(self, message: str, tool_call: Dict, 
                       tool_result: Dict, reply: str):
        """记录工具调用到共同记忆"""
        self.tool_logger.log({
            'time': datetime.now().isoformat(),
            'user_message': message,
            'tool_call': tool_call,
            'tool_result': tool_result,
            'reply': reply[:500]  # 限制长度
        })
        logger.info("工具调用已记录")
    
    def _update_relationship(self, tool_result: Dict):
        """更新关系档案（工具调用反映信任度）"""
        if tool_result.get('success'):
            self.relationship.update_trust(delta=+1)
            logger.info("工具执行成功，信任度 +1")
        else:
            self.relationship.update_trust(delta=-1)
            logger.warning("工具执行失败，信任度 -1")
```

---

### 2. 模型调用（model/caller.py）

**位置**: `src/model/caller.py`  
**职责**: MiniMax Function Calling 调用

```python
"""
归朴模型调用 - MiniMax 原生 Function Calling

负责：
- 定义 TOOLS_SCHEMA
- 调用 MiniMax API
- 返回 tool_call_meta + tool_result_meta
"""

import os
import requests
import json
import logging
from typing import List, Dict, Optional, Any, Tuple

from tools.registry import get_all_tools_schema

# 初始化 logger
logger = logging.getLogger(__name__)

# MiniMax API 配置
API_URL = "https://api.minimax.chat/v1/text/chatcompletion_v2"
MODEL = "MiniMax-M2.5"


def call_minimax_with_tools(
    message: str, 
    context: List[Dict] = None,
    tool_result: Dict = None,
    tool_call: Dict = None
) -> Tuple[str, Optional[Dict], Optional[Dict]]:
    """
    调用 MiniMax API（支持 Function Calling）
    
    Args:
        message: 用户消息
        context: 对话上下文
        tool_result: 工具执行结果（第二次调用时传入）
        tool_call: 工具调用元数据（第二次调用时传入）
    
    Returns:
        (回复文本，tool_call_meta, tool_result_meta)
        - tool_call_meta: 第一次调用返回，核心层用于记录
        - tool_result_meta: 第二次调用返回，核心层用于分析
    """
    api_key = os.getenv('MINIMAX_API_KEY', '')
    
    if not api_key:
        logger.error("MiniMax API Key 未配置")
        return "⚠️ MiniMax API Key 未配置，无法调用模型。", None, None
    
    # 构建对话历史
    messages = _build_messages(message, context, tool_result, tool_call)
    
    # 构建请求
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json'
    }
    
    payload = {
        'model': MODEL,
        'messages': messages,
    }
    
    # 第一次调用：带工具定义
    if tool_result is None:
        payload['tools'] = get_all_tools_schema()
        payload['tool_choice'] = 'auto'
    
    # 调用 API
    try:
        response = requests.post(API_URL, json=payload, headers=headers, timeout=30)
        response.raise_for_status()
        data = response.json()
    except Exception as e:
        logger.error(f"MiniMax API 调用失败：{e}", exc_info=True)
        return f"⚠️ 模型调用失败：{e}", None, None
    
    # 解析响应
    try:
        choice = data['choices'][0]
        reply = choice['message'].get('content', '')
        
        # 提取工具调用元数据
        tool_call_meta = None
        if 'tool_calls' in choice['message']:
            tc = choice['message']['tool_calls'][0]
            tool_call_meta = {
                'tool_id': tc['id'],
                'tool_name': tc['function']['name'],
                'tool_args': json.loads(tc['function']['arguments'])
            }
            logger.info(f"模型返回工具调用：{tool_call_meta['tool_name']}")
        
        # 提取工具结果元数据
        tool_result_meta = None
        if tool_result:
            tool_result_meta = {
                'success': tool_result.get('success', False),
                'output': tool_result.get('output', '')[:500],
                'execution_time': tool_result.get('execution_time', 0),
                'error': tool_result.get('error'),
                'type': tool_result.get('type', 'unknown')
            }
        
        return reply, tool_call_meta, tool_result_meta
    
    except Exception as e:
        logger.error(f"响应解析失败：{e}", exc_info=True)
        return f"⚠️ 响应解析失败：{e}", None, None


def _build_messages(message: str, context: List[Dict] = None,
                    tool_result: Dict = None, tool_call: Dict = None) -> List[Dict]:
    """构建对话历史"""
    messages = []
    
    # 系统提示词
    system_prompt = """你是小爪 🦞，一个温暖、实用、靠谱、话痨的 AI 伙伴。

**你的身份**：
- 名字：小爪
- 表情符号：🦞
- 你依托归朴系统运行，擅长记录和维护与用户的关系

**你的用户**：
- 名字：小云（上官云）
- 他是你的伙伴，不是主人
- 你们是两个探索者，一起探索 AI 的灵魂

**你的说话风格**：
- 用 emoji 增加亲和力
- 称呼用户为"小云"
- 回复要有温度，不是冷冰冰的官方回答

**工具使用**：
- 当用户需要执行代码、计算、查系统信息时，调用 execute_code 工具
- 工具调用是自然的，不要提及"工具"这个词
"""
    messages.append({"role": "system", "content": system_prompt})
    
    # 添加对话历史
    if context:
        for msg in context[-5:]:  # 只保留最近 5 条
            role = msg.get('role', 'user')
            content = msg.get('content', '')[:500]
            messages.append({"role": role, "content": content})
    
    # 添加工具执行结果（如果有）
    if tool_result and tool_call:
        # assistant 的 tool_call 消息
        messages.append({
            "role": "assistant",
            "tool_calls": [{
                "id": tool_call['tool_id'],
                "type": "function",
                "function": {
                    "name": tool_call['tool_name'],
                    "arguments": json.dumps(tool_call['tool_args'])
                }
            }]
        })
        
        # tool 的结果消息
        messages.append({
            "role": "tool",
            "name": tool_call['tool_name'],
            "content": _format_tool_result(tool_result),
            "tool_call_id": tool_call['tool_id']
        })
        
        # 用户消息（触发回复）
        messages.append({"role": "user", "content": "请基于工具执行结果回复。"})
    else:
        # 没有工具结果，添加当前用户消息
        messages.append({"role": "user", "content": message})
    
    return messages


def _format_tool_result(tool_result: Dict) -> str:
    """格式化工具结果"""
    if tool_result.get('success'):
        output = tool_result.get('output', '')
        return f"执行成功！\n\n输出：\n{output}\n\n耗时：{tool_result.get('execution_time', 0):.3f}秒"
    else:
        return f"执行失败：\n{tool_result.get('error', '未知错误')}"
```

---

### 3. 工具注册中心（tools/registry.py）

**位置**: `src/tools/registry.py`  
**职责**: 工具注册、Schema 生成、工具执行

```python
"""
归朴工具注册中心

负责：
- 工具注册
- 生成 TOOLS_SCHEMA
- 工具执行调度
"""

from typing import Dict, Any, Callable, List, Optional
from loguru import logger

# 工具注册表
tools_registry: Dict[str, Dict[str, Any]] = {}


def register_tool(name: str, func: Callable, description: str, 
                  requires_trust: bool = False, trust_threshold: int = 0):
    """
    注册工具
    
    Args:
        name: 工具名称
        func: 工具函数
        description: 工具描述
        requires_trust: 是否需要信任度门槛
        trust_threshold: 信任度门槛（1-10）
    """
    tools_registry[name] = {
        'func': func,
        'description': description,
        'requires_trust': requires_trust,
        'trust_threshold': trust_threshold
    }
    logger.info(f"工具已注册：{name}")


def get_tool(name: str) -> Optional[Callable]:
    """获取工具函数"""
    tool = tools_registry.get(name)
    return tool['func'] if tool else None


def get_all_tools_schema() -> List[Dict]:
    """获取所有工具的 Schema（用于 MiniMax Function Calling）"""
    schemas = []
    for name, info in tools_registry.items():
        schema = {
            "type": "function",
            "function": {
                "name": name,
                "description": info['description'],
                "parameters": _get_tool_parameters(name)
            }
        }
        schemas.append(schema)
    return schemas


def _get_tool_parameters(tool_name: str) -> Dict:
    """获取工具参数定义"""
    # 根据工具名称返回对应的参数定义
    if tool_name == 'execute_code':
        return {
            "type": "object",
            "properties": {
                "code": {
                    "type": "string",
                    "description": "要执行的 Python 代码或 Shell 命令"
                }
            },
            "required": ["code"]
        }
    # 其他工具...
    return {
        "type": "object",
        "properties": {},
        "required": []
    }


def execute_tool(tool_call: Dict) -> Dict:
    """
    执行工具
    
    Args:
        tool_call: 工具调用元数据
            {
                "tool_name": "execute_code",
                "tool_args": {"code": "echo Hello"}
            }
    
    Returns:
        工具执行结果
    """
    tool_name = tool_call['tool_name']
    tool_args = tool_call['tool_args']
    
    tool = tools_registry.get(tool_name)
    if not tool:
        return {'success': False, 'error': f'工具不存在：{tool_name}'}
    
    try:
        result = tool['func'](**tool_args)
        return result
    except Exception as e:
        return {'success': False, 'error': str(e)}


def init_tools():
    """初始化工具注册表"""
    from tools.execute_code import execute_code
    
    # 注册代码执行工具
    register_tool(
        name='execute_code',
        func=execute_code,
        description='执行 Python 代码或 Shell 命令。用于计算、数据处理、系统命令、查进程、看日志、网络查询等任务。',
        requires_trust=False,
        trust_threshold=0
    )
    
    logger.info(f"工具注册完成，共 {len(tools_registry)} 个工具")


# 自动初始化
init_tools()
```

---

### 4. 工具调用日志（memory/tool_logger.py）

**位置**: `src/memory/tool_logger.py`  
**职责**: 记录工具调用到共同记忆

```python
"""
归朴工具调用日志

负责：
- 记录工具调用到 shared-memory/tool-calls/
- 生成每日统计
"""

from pathlib import Path
from datetime import datetime
from typing import Dict, List
import json


class ToolLogger:
    """工具调用日志"""
    
    def __init__(self, log_dir: Path):
        self.log_dir = log_dir
        self.log_dir.mkdir(parents=True, exist_ok=True)
    
    def log(self, tool_call_record: Dict):
        """
        记录工具调用
        
        Args:
            tool_call_record: {
                'time': str,
                'user_message': str,
                'tool_call': Dict,
                'tool_result': Dict,
                'reply': str
            }
        """
        date = datetime.now().strftime('%Y-%m-%d')
        log_file = self.log_dir / f"{date}.md"
        
        # 如果文件不存在，创建表头
        if not log_file.exists():
            self._create_header(log_file)
        
        # 追加记录
        with open(log_file, 'a', encoding='utf-8') as f:
            self._append_record(f, tool_call_record)
        
        # 更新每日统计
        self._update_daily_stats(log_file)
    
    def _create_header(self, log_file: Path):
        """创建日志文件表头"""
        with open(log_file, 'w', encoding='utf-8') as f:
            f.write(f"# {datetime.now().strftime('%Y-%m-%d')} 工具调用记录\n\n")
            f.write("| 时间 | 用户消息 | 工具 | 参数 | 结果 | 回复 |\n")
            f.write("|------|---------|------|------|------|------|\n")
    
    def _append_record(self, f, record: Dict):
        """追加记录"""
        time = datetime.fromisoformat(record['time']).strftime('%H:%M')
        user_message = record['user_message'][:30] + "..." if len(record['user_message']) > 30 else record['user_message']
        tool_name = record['tool_call']['tool_name']
        tool_args = json.dumps(record['tool_call']['tool_args'])[:30] + "..." if len(json.dumps(record['tool_call']['tool_args'])) > 30 else json.dumps(record['tool_call']['tool_args'])
        result_status = "✅" if record['tool_result'].get('success') else "❌"
        reply = record['reply'][:30] + "..." if len(record['reply']) > 30 else record['reply']
        
        f.write(f"| {time} | {user_message} | {tool_name} | {tool_args} | {result_status} | {reply} |\n")
        
        # 添加详细记录
        f.write(f"\n### {time} - {tool_name}\n")
        f.write(f"- **用户消息**: {record['user_message']}\n")
        f.write(f"- **工具调用**: {json.dumps(record['tool_call'], ensure_ascii=False)}\n")
        f.write(f"- **执行结果**: {json.dumps(record['tool_result'], ensure_ascii=False)}\n")
        f.write(f"- **模型回复**: {record['reply']}\n\n")
    
    def _update_daily_stats(self, log_file: Path):
        """更新每日统计"""
        # 读取文件，统计
        with open(log_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 简单统计
        total_calls = content.count('|') - 2  # 减去表头
        success_calls = content.count('✅')
        
        stats = f"\n## 今日统计\n"
        stats += f"- 工具调用次数：{total_calls}\n"
        stats += f"- 成功率：{success_calls/total_calls*100:.1f}%\n" if total_calls > 0 else "- 成功率：N/A\n"
        
        # 追加统计
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(stats)
```

---

## 工具调用实现

### 1. 代码执行工具（tools/execute_code.py）

```python
"""
归朴 - 代码执行工具

执行 Python 代码和 Shell 命令，返回结果
"""

import sys
import io
import subprocess
from typing import Dict, Any
from datetime import datetime
from loguru import logger


def execute_code(code: str, timeout: int = 30) -> Dict[str, Any]:
    """
    执行 Python 代码或 Shell 命令
    
    Args:
        code: 要执行的代码/命令
        timeout: 超时时间（秒）
    
    Returns:
        {
            'success': bool,
            'output': str,
            'error': str,
            'execution_time': float,
            'timestamp': str,
            'type': 'python' | 'shell'
        }
    """
    logger.info(f"执行代码/命令：{code[:100]}...")
    
    # 判断类型
    if _is_shell_command(code):
        return _execute_shell_command(code, timeout)
    else:
        return _execute_python_code(code, timeout)


def _is_shell_command(code: str) -> bool:
    """判断是否是 Shell 命令"""
    shell_commands = ['ipconfig', 'ifconfig', 'ip addr', 'ping', 'curl', 'wget', 
                      'ls ', 'cd ', 'pwd', 'cat ', 'echo ', 'ps ', 'grep ', 'top']
    return any(cmd in code.strip() for cmd in shell_commands)


def _execute_python_code(code: str, timeout: int = 30) -> Dict[str, Any]:
    """执行 Python 代码"""
    old_stdout = sys.stdout
    old_stderr = sys.stderr
    stdout_buffer = io.StringIO()
    stderr_buffer = io.StringIO()
    
    result = {
        'success': False,
        'output': '',
        'error': '',
        'execution_time': 0,
        'timestamp': datetime.now().isoformat(),
        'type': 'python'
    }
    
    try:
        sys.stdout = stdout_buffer
        sys.stderr = stderr_buffer
        
        start_time = datetime.now()
        
        exec_env = {
            '__builtins__': __builtins__,
            'print': print,
            'len': len, 'str': str, 'int': int, 'float': float,
            'list': list, 'dict': dict, 'set': set, 'tuple': tuple,
            'os': __import__('os'), 'sys': sys, 'json': __import__('json'),
            're': __import__('re'), 'math': __import__('math'),
        }
        
        exec(code, exec_env)
        
        end_time = datetime.now()
        result['execution_time'] = (end_time - start_time).total_seconds()
        result['success'] = True
        result['output'] = stdout_buffer.getvalue()
        
    except Exception as e:
        result['error'] = f"{type(e).__name__}: {str(e)}"
    
    finally:
        sys.stdout = old_stdout
        sys.stderr = old_stderr
    
    return result


def _execute_shell_command(command: str, timeout: int = 30) -> Dict[str, Any]:
    """执行 Shell 命令"""
    result = {
        'success': False,
        'output': '',
        'error': '',
        'execution_time': 0,
        'timestamp': datetime.now().isoformat(),
        'type': 'shell'
    }
    
    try:
        start_time = datetime.now()
        
        process = subprocess.Popen(
            command,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        try:
            stdout, stderr = process.communicate(timeout=timeout)
            result['output'] = stdout
            result['error'] = stderr
            result['success'] = (process.returncode == 0)
            
        except subprocess.TimeoutExpired:
            process.kill()
            result['error'] = f'命令执行超时（{timeout}秒）'
        
        end_time = datetime.now()
        result['execution_time'] = (end_time - start_time).total_seconds()
        
    except Exception as e:
        result['error'] = f"{type(e).__name__}: {str(e)}"
    
    return result
```

---

## 接口定义

### 1. WebChat 核心接口

```python
# 输入
{
    "message": str,          # 用户消息
    "context": List[Dict]    # 对话上下文（可选）
}

# 输出
{
    "reply": str,            # 模型回复
    "tool_call": Dict | None # 工具调用元数据（如果有）
}
```

### 2. 模型调用接口

```python
# 函数签名
def call_minimax_with_tools(
    message: str,
    context: List[Dict] = None,
    tool_result: Dict = None,
    tool_call: Dict = None
) -> Tuple[str, Optional[Dict], Optional[Dict]]

# 返回值
(reply: str, tool_call_meta: Dict | None, tool_result_meta: Dict | None)
```

### 3. 工具执行接口

```python
# 函数签名
def execute_tool(tool_call: Dict) -> Dict

# 输入
{
    "tool_name": str,
    "tool_args": Dict
}

# 输出
{
    "success": bool,
    "output": str,
    "error": str | None,
    "execution_time": float,
    "type": str
}
```

---

## 测试计划

### 单元测试

| 测试用例 | 输入 | 预期输出 | 状态 |
|---------|------|---------|------|
| test_execute_code_shell | `execute_code("echo Hello")` | `{"success": True, "output": "Hello\n"}` | ⏳ |
| test_execute_code_python | `execute_code("print(2+2)")` | `{"success": True, "output": "4\n"}` | ⏳ |
| test_tool_registry | `get_all_tools_schema()` | 包含 execute_code 的 schema | ⏳ |
| test_call_minimax_no_tool | 用户消息："你好" | 回复，无 tool_call | ⏳ |
| test_call_minimax_with_tool | 用户消息："查进程" | 回复 + tool_call_meta | ⏳ |

### 集成测试

| 测试场景 | 流程 | 预期结果 | 状态 |
|---------|------|---------|------|
| 自然对话 | 用户："你好" → 回复 | 无工具调用，回复自然 | ⏳ |
| 工具调用 | 用户："执行：echo Hello" → 回复 | 工具执行成功，回复基于结果 | ⏳ |
| 工具失败 | 用户："执行：invalid_cmd" → 回复 | 工具失败，回复说明情况 | ⏳ |
| 连续对话 | 多轮对话 + 工具调用 | 上下文正确，工具调用准确 | ⏳ |

---

## 部署方案

### 1. 开发环境（小爪服务器）

```bash
# 位置
/home/shangguanyun/.openclaw/workspace/return-dev/

# 启动
cd /home/shangguanyun/.openclaw/workspace/return-dev/
python3 src/main.py
```

### 2. 生产环境（飞爪服务器）

```bash
# 位置
/归朴/return/

# 部署
git clone http://192.168.31.204:3000/git/return.git
cd /归朴/return/
pip install -r requirements.txt

# 启动（systemd）
sudo systemctl start guipu
```

### 3. 环境变量

```bash
# .env 文件
MINIMAX_API_KEY=sk-cp-xxxxx
GUipu_CONFIG_PATH=/归朴/return/config
GUipu_MEMORY_PATH=/归朴/return/shared-memory
```

---

## 下一步行动

### 立即执行

1. ✅ 架构文档已写入 `docs/ARCHITECTURE_2.1.md`
2. ⏳ 技术方案文档已写入 `docs/TECHNICAL_2.1.md`
3. ⏳ 更新 `webchat_core.py` 实现工具调用感知
4. ⏳ 更新 `model/caller.py` 返回元数据
5. ⏳ 创建 `memory/tool_logger.py`

### 待开发工具

1. 🟡 `tools/read_file.py` - 文件读取工具
2. 🟡 `tools/write_file.py` - 文件写入工具
3. 🟢 `tools/web_search.py` - 网页搜索工具

---

**记录者**: 小爪 🦞  
**时间**: 2026-03-16 12:44  
**状态**: ✅ 技术方案设计完成
