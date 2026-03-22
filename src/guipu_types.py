"""
归朴 - 类型定义模块

提供完整的类型提示，增强代码可读性和 IDE 支持
"""
from typing import Dict, List, Optional, Any, Union, TypedDict, Literal
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


# === 枚举类型 ===

class MessageType(str, Enum):
    """消息类型"""
    TEXT = "text"
    IMAGE = "image"
    FILE = "file"
    VOICE = "voice"


class MessageRole(str, Enum):
    """消息角色"""
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class HeartbeatStrength(str, Enum):
    """心跳强度"""
    CRITICAL = "critical"
    WEAK = "weak"
    NORMAL = "normal"
    STRONG = "strong"


class ReportType(str, Enum):
    """报告类型"""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


# === TypedDict 类型 ===

class MessageDict(TypedDict, total=False):
    """消息字典"""
    role: str
    content: str
    name: Optional[str]
    tool_calls: Optional[List[Dict[str, Any]]]
    tool_call_id: Optional[str]


class ToolCallDict(TypedDict):
    """工具调用字典"""
    id: str
    type: Literal["function"]
    function: Dict[str, Any]


class ToolResultDict(TypedDict):
    """工具结果字典"""
    success: bool
    output: Optional[str]
    error: Optional[str]
    execution_time: Optional[float]


class ConversationContext(TypedDict, total=False):
    """对话上下文"""
    user_id: str
    channel: str
    messages: List[MessageDict]
    timestamp: str


class ModelResponse(TypedDict, total=False):
    """模型响应"""
    reply: str
    tool_calls: List[ToolCallDict]
    timestamp: str
    user_id: str
    channel: str
    metadata: Dict[str, Any]


class HeartbeatResult(TypedDict, total=False):
    """心跳结果"""
    strength: str
    trend: str
    last_interaction: str
    interaction_count_1h: int
    alerts: List[str]


class MilestoneData(TypedDict, total=False):
    """里程碑数据"""
    id: str
    type: str
    title: str
    description: str
    achieved_at: str
    metadata: Dict[str, Any]


class GrowthReport(TypedDict, total=False):
    """成长报告"""
    period: str
    start_date: str
    end_date: str
    heartbeat_count: int
    conversation_count: int
    milestone_count: int
    trust_level: int
    rapport_level: int
    summary: str


# === Dataclass 类型 ===

@dataclass
class ToolCall:
    """工具调用"""
    id: str
    name: str
    arguments: Dict[str, Any]
    
    def to_dict(self) -> ToolCallDict:
        """转换为字典"""
        return {
            "id": self.id,
            "type": "function",
            "function": {
                "name": self.name,
                "arguments": self.arguments
            }
        }


@dataclass
class ToolExecutionResult:
    """工具执行结果"""
    success: bool
    output: Optional[str] = None
    error: Optional[str] = None
    execution_time: float = 0.0
    
    def to_dict(self) -> ToolResultDict:
        """转换为字典"""
        return {
            "success": self.success,
            "output": self.output,
            "error": self.error,
            "execution_time": self.execution_time
        }


@dataclass
class ConversationMessage:
    """对话消息"""
    role: MessageRole
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    name: Optional[str] = None
    tool_calls: Optional[List[ToolCall]] = None
    tool_call_id: Optional[str] = None
    
    def to_dict(self) -> MessageDict:
        """转换为字典"""
        result: MessageDict = {
            "role": self.role.value,
            "content": self.content
        }
        if self.name:
            result["name"] = self.name
        if self.tool_calls:
            result["tool_calls"] = [tc.to_dict() for tc in self.tool_calls]
        if self.tool_call_id:
            result["tool_call_id"] = self.tool_call_id
        return result


@dataclass
class APIConfig:
    """API 配置"""
    endpoint: str
    model: str
    temperature: float
    top_p: float
    max_tokens: int
    timeout: int
    api_key: Optional[str] = None
    group_id: Optional[str] = None


@dataclass
class ServerConfig:
    """服务器配置"""
    host: str
    port: int
    debug: bool
    reload: bool = False


@dataclass
class RateLimitConfig:
    """频率限制配置"""
    enabled: bool
    requests_per_minute: int
    requests_per_hour: int
    burst: int = 20


@dataclass
class LogConfig:
    """日志配置"""
    level: str
    file: str
    format: str
    rotation: str = "daily"
    retention: str = "7 days"


# === 函数类型别名 ===

MessageHandler = callable
ToolFunction = callable
ErrorHandler = callable

# === 通用类型 ===

JSONValue = Union[str, int, float, bool, None, Dict[str, Any], List[Any]]
JSONObject = Dict[str, JSONValue]
