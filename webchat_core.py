"""
归朴 WebChat 核心集成 - 修复版 v3（支持 Interleaved Thinking）

支持多轮工具调用循环（最多 10 轮）
关键改动（2026-04-11）：
1. 启用 reasoning_split=True
2. 完整保留 response_message 到 tool_history（而不是手动构建）
3. 不再过滤思考内容
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional

# 添加归朴路径
GUIPU_BASE = Path('/归朴/return')
sys.path.insert(0, str(GUIPU_BASE / 'src'))

from relationship.heartbeat import HeartbeatManager, HeartbeatStrength
from relationship.milestone import MilestoneManager, MilestoneType
from relationship.growth import GrowthManager, ReportType
from relationship.manager import RelationshipManager
from conversation.manager import ConversationManager
from loguru import logger


class WebChatCore:
    """WebChat 归朴核心"""
    
    # 最大工具调用轮数（无限制，但检测重复调用）
    MAX_TOOL_ROUNDS = 100  # 上限 100 轮
    MAX_REPEATED_CALLS = 3  # 连续相同调用超过 3 次，强制停止
    
    def __init__(self, user_id: str = 'default_user', channel: str = 'webchat'):
        """
        初始化 WebChat 核心
        
        Args:
            user_id: 用户 ID
            channel: 通道名称
        """
        self.user_id = user_id
        self.channel = channel  # 通道名称
        self.memory_base = GUIPU_BASE / 'shared-memory'
        self.config_base = GUIPU_BASE / 'config'
        
        # 确保所有目录存在（使用 Path 对象）
        (self.memory_base / 'relationship').mkdir(parents=True, exist_ok=True)
        (self.memory_base / 'heartbeat').mkdir(parents=True, exist_ok=True)
        (self.memory_base / 'milestones').mkdir(parents=True, exist_ok=True)
        (self.memory_base / 'growth-reports').mkdir(parents=True, exist_ok=True)
        (self.memory_base / 'conversations').mkdir(parents=True, exist_ok=True)
        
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
        
        logger.info("WebChat 核心初始化完成")
    
    def process_message(self, message: str, context: List[Dict] = None) -> Dict:
        """
        处理用户消息（支持多轮工具调用）
        
        关键改动（2026-04-11）：
        - 完整保留 response_message 到 tool_history（官方要求）
        - 不再手动构建 tool_calls
        - 保留 reasoning_details 以支持 Interleaved Thinking
        
        Args:
            message: 用户消息
            context: 对话上下文
            
        Returns:
            处理结果字典
        """
        logger.info(f"处理消息：{message[:50]}...")
        
        # 1. 触发心跳
        try:
            logger.info("触发心跳...")
            self.heartbeat.beat(force=False)
            logger.info("心跳触发完成")
        except Exception as e:
            logger.error(f"心跳触发失败：{e}", exc_info=True)
        
        # 2. 多轮工具调用循环（支持工具历史累积）
        from model_caller import call_minimax_with_tools
        from tools.registry import get_tool
        
        tool_history = []  # ✅ 累积所有工具调用和结果（关键改动！）
        tool_calls_history = []  # 记录所有工具调用（用于日志）
        final_reply = ""
        
        # 首次调用（用户消息）
        current_message = message
        
        for round_num in range(self.MAX_TOOL_ROUNDS):
            logger.info(f"🔄 第 {round_num + 1} 轮调用")
            
            # ✅ 调用模型（传入累积的工具历史）
            # 现在返回 3 个值：reply, tool_call, response_message
            reply, tool_call, response_message = call_minimax_with_tools(
                current_message, 
                context, 
                tool_history=tool_history,  # ← 累积历史
                channel=self.channel
            )
            
            # 没有工具调用请求 → 返回最终回复
            if not tool_call:
                logger.info(f"✅ 第 {round_num + 1} 轮结束，模型直接回复")
                final_reply = reply
                break
            
            # 有工具调用 → 执行
            tool_name = tool_call['tool_name']
            tool_args = tool_call['tool_args']
            
            logger.info(f"🔧 第 {round_num + 1} 轮：调用工具 {tool_name}({tool_args})")
            
            # 执行工具
            tool_func = get_tool(tool_name)
            if not tool_func:
                logger.error(f"工具不存在：{tool_name}")
                tool_result = {'success': False, 'error': f'工具 {tool_name} 不存在'}
            else:
                try:
                    tool_result = tool_func(**tool_args)
                    logger.info(f"✅ 工具执行成功：{tool_name}")
                except Exception as e:
                    logger.error(f"工具执行失败：{e}", exc_info=True)
                    tool_result = {'success': False, 'error': str(e)}
            
            # 记录到日志
            tool_calls_history.append({
                'round': round_num + 1,
                'tool_name': tool_name,
                'tool_args': tool_args,
                'tool_result': str(tool_result)[:500] if tool_result else None
            })
            
            # 🔄 检测重复调用（防止模型陷入循环）
            if len(tool_calls_history) >= self.MAX_REPEATED_CALLS:
                recent_calls = tool_calls_history[-self.MAX_REPEATED_CALLS:]
                # 检查最近 N 次调用是否相同
                if all(c['tool_name'] == tool_name and c['tool_args'] == tool_args for c in recent_calls):
                    logger.warning(f"⚠️ 检测到连续 {self.MAX_REPEATED_CALLS} 次相同调用，强制停止")
                    final_reply = f"⚠️ 检测到重复的工具调用，可能是模型陷入循环。请简化问题或重新提问。\n已执行工具：{tool_name}({tool_args})"
                    break
            
            # ✅ 关键改动：完整保留 response_message 到 tool_history
            # 不再手动构建，直接使用 response_message
            # 这样 reasoning_details 会被完整保留，支持 Interleaved Thinking
            if response_message:
                tool_history.append(response_message)
                logger.info(f"🔧 保留 response_message 到历史（reasoning_details 完整保留）")
            
            # 添加工具执行结果
            tool_history.append({
                "role": "tool",
                "tool_call_id": tool_call['tool_id'],
                "content": str(tool_result)[:1000] if tool_result else ""
            })
            
            # 保存工具执行结果到记忆
            self._save_tool_result(tool_name, tool_result)
            
            # 后续调用不再需要用户消息
            current_message = None
        else:
            # 超过最大轮数
            logger.warning(f"⚠️ 达到最大轮数 {self.MAX_TOOL_ROUNDS}，强制结束")
            if not final_reply:
                final_reply = "⚠️ 任务执行过程中，达到了最大工具调用轮数限制。"
        
        # 3. 保存对话到 shared-memory
        self._save_conversation(message, final_reply)
        
        # 4. 更新最后互动时间
        self._update_last_interaction()
        
        return {
            'reply': final_reply,
            'timestamp': datetime.now().isoformat(),
            'user_id': self.user_id,
            'channel': self.channel,
            'tool_calls': tool_calls_history,
            'rounds': len(tool_calls_history)
        }
    
    def _save_tool_result(self, tool_name: str, result: Dict):
        """
        保存工具执行结果到记忆
        """
        import json
        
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
            'channel': self.channel,
            'result': str(result)[:1000] if result else None
        })
        
        # 保存（最多保留 100 条）
        logs = logs[-100:]
        try:
            with open(log_file, 'w', encoding='utf-8') as f:
                json.dump(logs, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存工具日志失败：{e}")
    
    def _save_conversation(self, user_message: str, ai_response: str):
        """
        保存对话到 shared-memory
        """
        import json
        
        date_str = datetime.now().strftime('%Y-%m-%d')
        conversation_file = self.memory_base / 'conversations' / 'webchat' / f"{self.user_id}_{date_str}.json"
        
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
            'metadata': {'model': 'MiniMax-M2.7'}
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
        
        # 保存（最多保留 100 条）
        conversations = conversations[-100:]
        try:
            with open(conversation_file, 'w', encoding='utf-8') as f:
                json.dump(conversations, f, ensure_ascii=False, indent=2)
            logger.info(f"保存对话：{self.user_id} - {len(conversations)} 条")
        except Exception as e:
            logger.error(f"保存对话失败：{e}", exc_info=True)
    
    def trigger_heartbeat(self, intensity: str = 'normal') -> Dict:
        """
        手动触发心跳（/心跳 命令）
        """
        result = self.heartbeat.beat(force=True)
        
        return {
            'reply': f"💓 心跳已记录！\n\n时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}\n强度：{intensity}\n通道：{self.channel}\n\n我们的每次互动都会被记住～ 🦞",
            'timestamp': datetime.now().isoformat(),
            'action': 'heartbeat',
            'intensity': intensity,
            'data': result
        }
    
    def create_milestone(self, title: str, description: str = '', milestone_type: str = 'general') -> Dict:
        """
        创建里程碑（/里程碑 命令）
        """
        type_map = {
            'project': MilestoneType.PROJECT,
            'talk': MilestoneType.TALK,
            'deployment': MilestoneType.DEPLOYMENT,
            'general': MilestoneType.GENERAL
        }
        m_type = type_map.get(milestone_type, MilestoneType.GENERAL)
        
        milestone_id = self.milestone.create(
            user_id=self.user_id,
            title=title,
            description=description,
            milestone_type=m_type,
            channel=self.channel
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
        if report_type == 'monthly':
            report = self.growth.generate_monthly_report()
        else:
            report = self.growth.generate_weekly_report()
        
        report_dict = report.to_dict() if hasattr(report, 'to_dict') else {}
        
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
    
    def get_history(self, limit: int = 50) -> List[Dict]:
        """获取对话历史"""
        return []

    def _update_last_interaction(self):
        """
        更新最后互动时间到 relationship.yaml
        """
        try:
            import yaml
            
            relationship_path = Path("/归朴/return/config/relationship.yaml")
            if not relationship_path.exists():
                logger.warning(f"关系档案不存在：{relationship_path}")
                return
            
            with open(relationship_path, "r", encoding="utf-8") as f:
                relationship_data = yaml.safe_load(f)
            
            if "auto" not in relationship_data:
                relationship_data["auto"] = {}
            
            relationship_data["auto"]["last_interaction"] = datetime.now().isoformat()
            
            current_count = relationship_data["auto"].get("total_conversations", 0)
            relationship_data["auto"]["total_conversations"] = current_count + 1
            
            temp_path = relationship_path.with_suffix(".tmp")
            with open(temp_path, "w", encoding="utf-8") as f:
                yaml.dump(relationship_data, f, allow_unicode=True, default_flow_style=None)
            temp_path.replace(relationship_path)
            
            logger.info(f"互动时间已更新：{relationship_data['auto']['last_interaction']}")
        except Exception as e:
            logger.error(f"更新互动时间失败：{e}")