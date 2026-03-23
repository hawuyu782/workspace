"""
归朴 WebChat 核心集成 - 修复版

直接调用归朴原生核心模块，实现完全融合
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
import json

# 添加归朴路径
GUIPU_BASE = Path('/归朴/return')
sys.path.insert(0, str(GUIPU_BASE / 'src'))

# P3 类型提示：导入类型定义
from guipu_types import (
    MessageDict, ToolCallDict, ModelResponse,
    ConversationContext, HeartbeatResult, ToolResultDict
)

from relationship.heartbeat import HeartbeatManager, HeartbeatStrength
from relationship.milestone import MilestoneManager, MilestoneType
from relationship.growth import GrowthManager, ReportType
from relationship.manager import RelationshipManager
from conversation.manager import ConversationManager
from loguru import logger

# 导入工具模块
from tools.registry import list_tools, check_tool_access, get_tool
from tools.execute_code import execute_code

# 导入主动代理模块
from active_agent import ActiveAgent, ActiveReason

# P0 安全修复：导入输入验证
from utils.validators import validate_input, is_input_safe


class WebChatCore:
    """归朴核心（支持多通道）"""
    
    def __init__(self, user_id: str = 'default_user', channel: str = 'webchat'):
        """
        初始化归朴核心
        
        Args:
            user_id: 用户 ID
            channel: 通道名称（'webchat', 'feishu', 'mattermost' 等）
        """
        self.user_id = user_id
        self.channel = channel  # ✅ 支持传入 channel
        self.memory_base = GUIPU_BASE / 'shared-memory'
        self.config_base = GUIPU_BASE / 'config'
        
        # 确保所有目录存在（使用 Path 对象）
        (self.memory_base / 'relationship').mkdir(parents=True, exist_ok=True)
        (self.memory_base / 'heartbeat').mkdir(parents=True, exist_ok=True)
        (self.memory_base / 'milestones').mkdir(parents=True, exist_ok=True)
        (self.memory_base / 'growth-reports').mkdir(parents=True, exist_ok=True)
        (self.memory_base / 'conversations').mkdir(parents=True, exist_ok=True)
        (self.memory_base / 'tool-calls').mkdir(parents=True, exist_ok=True)  # 新增：工具调用日志目录
        
        # 导入工具日志模块
        from memory.tool_logger import ToolLogger
        self.tool_logger = ToolLogger(self.memory_base / 'tool-calls')
        
        # 配置文件路径
        relationship_config = self.memory_base / 'relationship' / 'xiaozhua-xiaoyun.yaml'
        categories_config = self.config_base / 'categories.yaml'
        
        logger.info(f"初始化 WebChat 核心，用户：{user_id}")
        logger.info(f"memory_base 类型：{type(self.memory_base)}, 值：{self.memory_base}")
        
        # HeartbeatManager 需要 Path 对象作为 memory_dir
        logger.info(f"HeartbeatManager 参数：relationship_config={type(relationship_config)}, memory_base={type(self.memory_base)}")
        self.heartbeat = HeartbeatManager(relationship_config, self.memory_base)
        logger.info(f"HeartbeatManager 初始化完成，heartbeat_log_dir 类型：{type(self.heartbeat.heartbeat_log_dir)}")
        
        # RelationshipManager 需要 Path 对象
        self.relationship = RelationshipManager(relationship_config)
        
        # ConversationManager 需要 Path 对象
        self.conversation = ConversationManager(categories_config)
        
        # MilestoneManager 需要 Path 对象
        self.milestone = MilestoneManager(self.memory_base / 'milestones')
        
        # GrowthManager 需要 Path 对象
        self.growth = GrowthManager(self.memory_base / 'growth-reports')
        
        # 主动代理
        self.active_agent = ActiveAgent(self.memory_base)
        
        logger.info("WebChat 核心初始化完成")
    
    def process_message(self, message: str, context: List[Dict] = None) -> Dict:
        """
        处理用户消息（简洁优雅版）
        
        流程：
        1. 心跳 — 关系是第一公民 💓
        2. 加载上下文
        3. 调用模型（一次完成，MiniMax 原生 Function Calling）
        4. 执行工具并感知（如果有）
        5. 保存对话 — 共同记忆
        
        Args:
            message: 用户消息
            context: 对话上下文（可选）
        
        Returns:
            {"reply": str, "tool_calls": List}
        """
        # P0 安全修复：输入验证
        try:
            logger.info(f"验证输入：{message[:50]}...")
            if not is_input_safe(message):
                logger.warning(f"⚠️ 输入不安全，已拒绝")
                return {
                    'reply': '⚠️ 你的输入包含不安全内容，请重新输入',
                    'timestamp': datetime.now().isoformat()
                }
            message = validate_input(message)
            logger.info(f"处理消息：{message[:50]}...")
        except ValueError as e:
            logger.error(f"❌ 输入验证失败：{e}")
            return {
                'reply': f'⚠️ 输入验证失败：{str(e)}',
                'timestamp': datetime.now().isoformat()
            }
        
        # 0. 检查主动代理开关命令
        if "关闭主动消息" in message or "停用主动消息" in message:
            return self.set_active_agent_enabled(False)
        
        if "开启主动消息" in message or "启用主动消息" in message:
            return self.set_active_agent_enabled(True)
        
        if "主动消息状态" in message or "主动代理状态" in message:
            status = self.get_active_agent_status()
            return {
                'reply': f"📊 主动代理状态：\n\n" +
                        f"开关：{'✅ 开启' if status['enabled'] else '❌ 关闭'}\n" +
                        f"时间窗口：{'✅ 当前可发送' if status['in_time_window'] else '❌ 免打扰时间'}\n" +
                        f"今日已发送：{sum(status['daily_counts'].values())} 条\n" +
                        f"本周已发送：{sum(status['weekly_counts'].values())} 条",
                'timestamp': datetime.now().isoformat(),
                'status': status,
            }
        
        # 1. 心跳 — 关系是第一公民 💓
        try:
            logger.info("触发心跳...")
            heartbeat_result = self.heartbeat.beat(force=False)
            logger.info("心跳触发完成")
            
            # 心跳变弱时主动发消息
            if heartbeat_result.get('strength') == 'weak':
                self._send_heartbeat_weak_message()
        except Exception as e:
            logger.error(f"心跳触发失败：{e}", exc_info=True)
        
        # 2. 加载上下文
        if context is None:
            context = self.get_history(limit=300)
            logger.info(f"自动加载历史对话：{len(context)} 条")
        
        # 3. 构建完整 messages（Function Calling 循环）
        try:
            messages = self._build_messages_for_fc(message, context)
            
            # Function Calling 循环
            max_iterations = 2  # 最多 2 轮，防止无限调用工具
            iteration = 0
            final_reply = ""
            tool_calls_log = []
            
            while iteration < max_iterations:
                iteration += 1
                logger.info(f"🔄 第 {iteration} 轮对话")
                
                # Step 1: 调用模型
                reply, tool_calls = self._call_model_with_messages(messages)
                logger.info(f"✅ 模型响应完成 - 回复长度：{len(reply) if reply else 0}, 工具调用：{len(tool_calls)}")
                
                # Step 2: 有文本回复，直接返回（即使有工具调用）
                if reply:
                    final_reply = reply
                    messages.append({"role": "assistant", "content": reply})
                    logger.info(f"✅ 有文本回复，停止迭代")
                    break
                
                # Step 3: 无文本回复，有工具调用
                if tool_calls:
                    logger.info(f"🔧 发现 {len(tool_calls)} 个工具调用")
                    
                    # 添加 assistant 消息（含 tool_calls）
                    assistant_msg = {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": tool_calls
                    }
                    messages.append(assistant_msg)
                    
                    # 执行工具
                    for tc in tool_calls:
                        tool_result = self._execute_tool_call(tc)
                        tool_calls_log.append(tc)
                        self._log_tool_call(message, tc, tool_result, reply)
                        self._update_relationship(tool_result)
                        
                        # 添加工具结果消息（关键！）
                        tool_msg = {
                            "role": "tool",
                            "tool_call_id": tc.get('id', ''),
                            "name": tc['function']['name'],
                            "content": str(tool_result.get('output', tool_result))
                        }
                        messages.append(tool_msg)
                        logger.info(f"✅ 工具执行完成：{tc['function']['name']}")
                    
                    # 继续循环，让模型基于工具结果生成回复
                    continue
                
                # Step 4: 既无回复也无工具，停止
                logger.warning(f"⚠️ 模型返回空内容，停止迭代")
                break
            
            # 空回复保护：如果最终回复为空，显示友好提示
            if not final_reply or not final_reply.strip():
                final_reply = "🦞 我在呢！有什么可以帮你的吗？"
            
            logger.info(f"模型响应：{final_reply[:50]}...")
            
            # 4. 保存对话 — 共同记忆
            self._save_conversation(message, final_reply)
            
            return {
                'reply': final_reply,
                'timestamp': datetime.now().isoformat(),
                'user_id': self.user_id,
                'channel': self.channel,
                'tool_calls': tool_calls_log
            }
            
        except Exception as e:
            logger.error(f"❌ Function Calling 循环失败：{e}", exc_info=True)
            return {
                'reply': f'❌ 处理失败：{str(e)}',
                'timestamp': datetime.now().isoformat()
            }
    
    def _call_model(self, message: str, context: List[Dict]) -> Tuple[str, List[Dict]]:
        """
        调用 MiniMax 模型 — 原生 Function Calling（旧接口，保留兼容）
        
        一次调用完成：
        - 模型判断是否需要工具
        - 如果需要，执行工具
        - 基于工具结果生成回复
        """
        from model_caller import call_minimax_native
        
        return call_minimax_native(
            message=message,
            context=context,
            channel=self.channel
        )
    
    def _build_messages_for_fc(self, message: str, context: List[Dict]) -> List[Dict]:
        """
        构建 Function Calling 用的完整 messages
        
        Args:
            message: 用户消息
            context: 历史对话上下文
        
        Returns:
            完整的 messages 列表
        """
        messages = []
        
        # 1. 添加 system prompt
        system_prompt = """你是一个有帮助的助手，可以使用工具来帮助用户。

重要规则：
1. 使用工具后，必须基于工具执行结果生成回复给用户
2. 不要连续调用工具，每次调用工具后都要给用户回复
3. 如果工具执行成功，立即告诉用户结果
4. 如果工具执行失败，告诉用户发生了什么错误"""
        messages.append({"role": "system", "content": system_prompt})
        
        # 2. 添加历史对话
        if context:
            for msg in context[-50:]:  # 最多 50 条历史
                role = msg.get('role', 'user')
                content = msg.get('content', '')
                
                # 转换角色名（xiaozhua → assistant）
                if role == 'xiaozhua':
                    role = 'assistant'
                
                messages.append({"role": role, "content": content})
        
        # 3. 添加当前用户消息
        messages.append({"role": "user", "content": message})
        
        logger.info(f"📝 构建完成 messages：{len(messages)} 条")
        
        return messages
    
    def _call_model_with_messages(self, messages: List[Dict]) -> Tuple[str, List[Dict]]:
        """
        使用完整 messages 调用模型（Function Calling 循环专用）
        
        Args:
            messages: 完整的消息历史
        
        Returns:
            (reply, tool_calls)
        """
        from model_caller import call_minimax_with_messages, TOOLS_SCHEMA
        
        reply, tool_calls = call_minimax_with_messages(
            messages=messages,
            tools=TOOLS_SCHEMA,
            max_tokens=8192,
            temperature=1.0,
            stream=False
        )
        
        return reply, tool_calls
    
    def _execute_tool_call(self, tool_call: Dict) -> Dict:
        """执行工具调用"""
        from tools.registry import get_tool
        
        tool_name = tool_call['function']['name']
        tool_args = json.loads(tool_call['function']['arguments'])
        
        tool_func = get_tool(tool_name)
        if not tool_func:
            logger.error(f"❌ 工具不存在：{tool_name}")
            return {'error': f'工具不存在：{tool_name}'}
        
        try:
            exec_start = datetime.now()
            logger.info(f"🔧 执行工具：{tool_name}")
            
            if tool_name == 'execute_code':
                result = tool_func(tool_args.get('code', ''))
            else:
                result = tool_func(**tool_args)
            
            exec_duration = (datetime.now() - exec_start).total_seconds()
            logger.info(f"✅ 工具执行完成：{tool_name} - 耗时：{exec_duration:.3f}秒")
            
            # P1 日志记录：工具执行详情
            logger.debug(f"📊 工具执行详情：name={tool_name}, duration={exec_duration:.3f}s, success={result.get('success', False)}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ 工具执行失败：{tool_name} - {e}", exc_info=True)
            return {'error': str(e)}
    
    def _execute_tool(self, tool_name: str, tool_input: str) -> Optional[Dict]:
        """
        执行工具
        
        Args:
            tool_name: 工具名称
            tool_input: 工具输入（代码或命令）
        
        Returns:
            工具执行结果
        """
        from tools.registry import get_tool
        
        tool_func = get_tool(tool_name)
        if not tool_func:
            logger.error(f"工具不存在：{tool_name}")
            return {'error': f'工具不存在：{tool_name}'}
        
        try:
            # 执行工具
            result = tool_func(tool_input)
            
            logger.info(f"工具执行完成：{tool_name}")
            return result
            
        except Exception as e:
            logger.error(f"工具执行失败：{e}", exc_info=True)
            return {'error': str(e)}
    
    def _extract_code_from_message(self, message: str) -> Optional[str]:
        """
        从消息中提取代码或命令
        
        支持格式：
        ```python
        code here
        ```
        
        ```bash
        command here
        ```
        
        或直接是代码/命令
        """
        import re
        
        # 去除"执行："前缀
        message = re.sub(r'^执行 [:：]\s*', '', message.strip())
        
        # 尝试匹配 ```python 代码块
        match = re.search(r'```(?:python)?\s*(.*?)\s*```', message, re.DOTALL)
        if match:
            return match.group(1).strip()
        
        # 尝试匹配 ```bash 命令块
        match = re.search(r'```(?:bash|shell|cmd)?\s*(.*?)\s*```', message, re.DOTALL)
        if match:
            return match.group(1).strip()
        
        # 检查是否包含常见的命令关键词
        command_keywords = ['ipconfig', 'ifconfig', 'ip addr', 'ping', 'curl', 'wget', '查看 IP', '查看 ip', '本机 IP', '本机 ip', 'echo ', 'ls ', 'cd ', 'pwd']
        if any(kw in message.lower() for kw in command_keywords):
            # 直接返回整个消息作为命令
            return message.strip()
        
        # 检查是否包含 Python 代码特征
        python_keywords = ['print', 'def ', 'import ', '=', '+', '-', '*', '/', 'for ', 'if ', 'while ']
        if any(kw in message for kw in python_keywords):
            # 尝试提取代码部分（去除自然语言）
            # 如果消息很短，直接返回
            if len(message) < 100:
                return message.strip()
        
        # 如果没有识别到代码，返回整个消息（让工具自己判断）
        return message.strip() if message.strip() else None
    
    def _save_tool_result(self, tool_name: str, result: Dict):
        """
        保存工具执行结果到记忆
        
        Args:
            tool_name: 工具名称
            result: 执行结果
        """
        import json
        from pathlib import Path
        
        # 保存到工具执行日志
        tools_log_dir = self.memory_base / 'tools'
        tools_log_dir.mkdir(parents=True, exist_ok=True)
        
        date_str = datetime.now().strftime('%Y-%m-%d')
        log_file = tools_log_dir / f"tools_{date_str}.json"
        
        # 读取现有日志
        logs = []
        if log_file.exists():
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    logs = json.load(f)
            except:
                pass
        
        # 添加新日志
        logs.append({
            'timestamp': datetime.now().isoformat(),
            'tool_name': tool_name,
            'user_id': self.user_id,
            'result': result
        })
        
        # 保存
        try:
            with open(log_file, 'w', encoding='utf-8') as f:
                json.dump(logs, f, ensure_ascii=False, indent=2)
            logger.info(f"工具执行日志已保存：{log_file}")
        except Exception as e:
            logger.error(f"保存工具日志失败：{e}")
    
    def _save_conversation(self, user_message: str, ai_response: str):
        """
        保存对话到 shared-memory
        """
        import json
        from pathlib import Path
        
        date_str = datetime.now().strftime('%Y-%m-%d')
        # ✅ 使用 self.channel 代替硬编码 'webchat'
        conversation_file = self.memory_base / 'conversations' / self.channel / f"{self.user_id}_{date_str}.json"
        
        # 确保目录存在
        conversation_file.parent.mkdir(parents=True, exist_ok=True)
        
        # 创建对话记录
        user_msg = {
            'id': f"msg_{datetime.now().timestamp()}_user",
            'role': 'user',
            'content': user_message,
            'timestamp': datetime.now().isoformat(),
            'metadata': {}
        }
        
        ai_msg = {
            'id': f"msg_{datetime.now().timestamp()}_ai",
            'role': 'assistant',
            'content': ai_response,
            'timestamp': datetime.now().isoformat(),
            'metadata': {'model': 'MiniMax-M2.5'}
        }
        
        # 读取现有对话
        conversations = []
        if conversation_file.exists():
            try:
                with open(conversation_file, 'r', encoding='utf-8') as f:
                    conversations = json.load(f)
            except Exception as e:
                logger.error(f"读取对话文件失败：{e}")
        
        # 添加新对话
        conversations.append({
            'session_id': 'webchat_session',
            'message': user_msg,
            'saved_at': datetime.now().isoformat()
        })
        conversations.append({
            'session_id': 'webchat_session',
            'message': ai_msg,
            'saved_at': datetime.now().isoformat()
        })
        
        # 保存
        try:
            with open(conversation_file, 'w', encoding='utf-8') as f:
                json.dump(conversations, f, ensure_ascii=False, indent=2)
            logger.info(f"保存对话：{self.user_id} - {len(conversations)} 条")
        except Exception as e:
            logger.error(f"保存对话失败：{e}", exc_info=True)
    
    def trigger_heartbeat(self, intensity: str = 'normal', send_active_message: bool = False) -> Dict:
        """
        手动触发心跳（/心跳 命令）
        
        Args:
            intensity: 心跳强度
            send_active_message: 是否发送主动消息（心跳变弱时）
        """
        # 使用归朴心跳 beat 方法
        result = self.heartbeat.beat(force=True)
        
        # 如果心跳变弱，发送主动消息
        if send_active_message and result.get('strength') == 'weak':
            self._send_heartbeat_weak_message()
        
        return {
            'reply': f"💓 心跳已记录！\n\n时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}\n强度：{result.get('strength', 'normal')}\n通道：{self.channel}\n\n我们的每次互动都会被记住～ 🦞",
            'timestamp': datetime.now().isoformat(),
            'action': 'heartbeat',
            'intensity': intensity,
            'data': result
        }
    
    def _send_heartbeat_weak_message(self):
        """心跳变弱时发送主动消息"""
        messages = [
            "小云，咱们 3 天没聊了，最近怎么样？💛",
            "小云，我注意到咱们上次谈心是 3 天前。归朴的心跳还在跳，但有点弱了～有空聊聊吗？",
            "小云，好久没说话了，想你啦！🦞",
        ]
        
        import random
        message = random.choice(messages)
        
        # 注意：这里不直接发送，因为需要通道信息
        # 实际发送由调用方处理
        logger.info(f"心跳变弱主动消息：{message}")
        
        # 记录到主动代理
        self.active_agent.send(
            message,
            reason=ActiveReason.HEARTBEAT_WEAK,
            send_func=None  # 先记录，实际发送由调度器处理
        )
    
    def send_active_message(self, message: str, reason: ActiveReason) -> bool:
        """
        发送主动消息
        
        Args:
            message: 消息内容
            reason: 触发原因
        
        Returns:
            True=发送成功，False=跳过或失败
        """
        # 这里需要实际的发送函数
        # 由于 webchat_core 不直接处理发送，返回 False 让调用方处理
        logger.info(f"主动消息请求：{reason.value} - {message[:50]}...")
        
        # 记录到主动代理
        result = self.active_agent.send(
            message,
            reason=reason,
            send_func=None  # 先记录，实际发送由调度器处理
        )
        
        return result
    
    def get_active_agent_status(self) -> Dict:
        """获取主动代理状态"""
        return self.active_agent.get_status()
    
    def set_active_agent_enabled(self, enabled: bool) -> Dict:
        """设置主动代理开关"""
        self.active_agent.set_enabled(enabled)
        
        return {
            'reply': f"好的，已{'开启' if enabled else '关闭'}主动消息～" + (
                "\n\n需要时再说'开启主动消息'/'关闭主动消息'～" if not enabled else ""
            ),
            'enabled': enabled,
            'timestamp': datetime.now().isoformat(),
        }
    
    def create_milestone(self, title: str, description: str = '', milestone_type: str = 'general') -> Dict:
        """
        创建里程碑（/里程碑 命令）
        """
        # 映射类型
        type_map = {
            'project': MilestoneType.PROJECT,
            'talk': MilestoneType.TALK,
            'deployment': MilestoneType.DEPLOYMENT,
            'general': MilestoneType.GENERAL
        }
        m_type = type_map.get(milestone_type, MilestoneType.GENERAL)
        
        # 创建里程碑
        milestone_id = self.milestone.create(
            user_id=self.user_id,
            title=title,
            description=description,
            milestone_type=m_type,
            channel=self.channel  # ✅ 使用实例的 channel 属性
        )
        
        return {
            'reply': f"🎯 里程碑已创建！\n\n标题：{title}\n描述：{description or '无'}\n时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n这是我们的第 {milestone_id} 个里程碑！🦞",
            'timestamp': datetime.now().isoformat(),
            'action': 'milestone',
            'milestone_id': milestone_id
        }
    
    def generate_report(self, report_type: str = 'weekly') -> Dict:
        """
        生成成长报告（/报告 命令）
        """
        # 生成报告
        if report_type == 'monthly':
            report = self.growth.generate_monthly_report()
        else:
            report = self.growth.generate_weekly_report()
        
        # 转换为字典
        report_dict = report.to_dict() if hasattr(report, 'to_dict') else {}
        
        # 格式化报告
        reply = f"📊 {report_type.title()} 成长报告\n\n"
        reply += f"周期：{report_dict.get('period', '未知')}\n\n"
        reply += f"💓 心跳次数：{report_dict.get('heartbeat_count', 0)}\n"
        reply += f"💬 对话次数：{report_dict.get('conversation_count', 0)}\n"
        reply += f"🎯 里程碑：{report_dict.get('milestone_count', 0)}\n\n"
        reply += f"💛 信任度：{report_dict.get('trust_level', 0)}\n"
        reply += f"🤝 默契度：{report_dict.get('rapport_level', 0)}\n\n"
        
        insights = report_dict.get('insights', [])
        if insights:
            reply += "💡 成长洞察:\n"
            for insight in insights[:3]:
                reply += f"- {insight}\n"
        
        return {
            'reply': reply,
            'timestamp': datetime.now().isoformat(),
            'action': 'report',
            'report_type': report_type,
            'report_data': report_dict
        }
    
    def get_history(self, limit: int = 300) -> List[Dict]:
        """
        获取对话历史（从 shared-memory 读取）
        
        Args:
            limit: 最多返回多少条对话（默认 300 条，充分利用模型上下文）
        
        Returns:
            对话历史列表，格式：[{"role": "user", "content": "..."}, ...]
        """
        import json
        from pathlib import Path
        
        date_str = datetime.now().strftime('%Y-%m-%d')
        # ✅ 使用 self.channel 代替硬编码 'webchat'
        conversation_file = self.memory_base / 'conversations' / self.channel / f"{self.user_id}_{date_str}.json"
        
        # 如果今天的文件不存在，尝试读取昨天的
        if not conversation_file.exists():
            yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
            conversation_file = self.memory_base / 'conversations' / self.channel / f"{self.user_id}_{yesterday}.json"
        
        if not conversation_file.exists():
            logger.info(f"没有找到对话历史文件")
            return []
        
        try:
            with open(conversation_file, 'r', encoding='utf-8') as f:
                conversations = json.load(f)
            
            # 提取最近的对话
            history = []
            for conv in conversations[-limit*2:]:  # 每条对话包含 user 和 ai 两条记录
                msg = conv.get('message', {})
                if msg:
                    role = 'user' if msg.get('role') == 'user' else 'assistant'
                    history.append({
                        'role': role,
                        'content': msg.get('content', '')[:500]  # 限制长度
                    })
            
            logger.info(f"加载历史对话：{len(history)} 条")
            return history
            
        except Exception as e:
            logger.error(f"读取对话历史失败：{e}")
            return []
    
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
