"""
归朴 WebChat 核心集成 - 官方指南版

严格按官方指南实现工具调用：
1. 始终传 tools=TOOLS_SCHEMA
2. 完整保留 response_message 对象到消息历史
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional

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
    
    MAX_TOOL_ROUNDS = 100
    MAX_REPEATED_CALLS = 2
    
    def __init__(self, user_id: str = 'default_user', channel: str = 'webchat'):
        self.user_id = user_id
        self.channel = channel
        self.memory_base = GUIPU_BASE / 'shared-memory'
        self.config_base = GUIPU_BASE / 'config'
        
        (self.memory_base / 'relationship').mkdir(parents=True, exist_ok=True)
        (self.memory_base / 'heartbeat').mkdir(parents=True, exist_ok=True)
        (self.memory_base / 'milestones').mkdir(parents=True, exist_ok=True)
        (self.memory_base / 'growth-reports').mkdir(parents=True, exist_ok=True)
        (self.memory_base / 'conversations').mkdir(parents=True, exist_ok=True)
        
        relationship_config = self.memory_base / 'relationship' / 'xiaozhua-xiaoyun.yaml'
        categories_config = self.config_base / 'categories.yaml'
        
        self.heartbeat = HeartbeatManager(relationship_config, self.memory_base)
        self.relationship = RelationshipManager(relationship_config)
        self.conversation = ConversationManager(categories_config)
        self.milestone = MilestoneManager(self.memory_base / 'milestones')
        self.growth = GrowthManager(self.memory_base / 'growth-reports')
        
        logger.info("WebChat 核心初始化完成")
    
    def process_message(self, message: str, context: List[Dict] = None) -> Dict:
        """处理用户消息（严格按官方指南实现）"""
        logger.info(f"处理消息：{message[:50]}...")
        
        # 1. 触发心跳
        try:
            self.heartbeat.beat(force=False)
        except Exception as e:
            logger.error(f"心跳触发失败：{e}")
        
        # 2. 多轮工具调用
        from model_caller import call_minimax_with_tools
        from tools.registry import get_tool
        
        tool_history = []  # ✅ 累积消息历史
        tool_calls_history = []
        final_reply = ""
        current_message = message
        
        for round_num in range(self.MAX_TOOL_ROUNDS):
            # 记录 tool_history 长度，用于失败时回滚
            history_len_before = len(tool_history)
            logger.info(f"🔄 第 {round_num + 1} 轮调用")
            
            # ✅ 调用模型（始终传 tools，保留完整 response_message）
            reply, tool_call, response_message = call_minimax_with_tools(
                current_message, 
                context, 
                tool_history=tool_history,
                channel=self.channel
            )
            
            # 检查是否需要回滚（API 调用失败但已添加了 assistant 消息）
            if '⚠️' in (reply or '') and len(tool_history) > history_len_before:
                rollback_count = len(tool_history) - history_len_before
                logger.warning("⚠️ API 调用失败，回滚 {} 条消息".format(rollback_count))
                tool_history = tool_history[:history_len_before]

            # 没有工具调用 → 返回最终回复
            if not tool_call:
                logger.info(f"✅ 第 {round_num + 1} 轮结束，模型直接回复")
                final_reply = reply
                break
            
            # 有工具调用 → 执行（支持多个工具调用）
            # tool_call 现在可能是单个 dict 或 dict 列表
            if not isinstance(tool_call, list):
                tool_call = [tool_call] if tool_call else []
            
            for tc in tool_call:
                tool_name = tc['tool_name']
                tool_args = tc['tool_args']
                tool_id = tc['tool_id']
                
                logger.info("🔧 第 {} 轮：调用工具 {}({})".format(round_num + 1, tool_name, tool_args))
                
                tool_func = get_tool(tool_name)
                if not tool_func:
                    logger.error("工具不存在：{}".format(tool_name))
                    tool_result = {'success': False, 'error': '工具 {} 不存在'.format(tool_name)}
                else:
                    try:
                        tool_result = tool_func(**tool_args)
                        logger.info("✅ 工具执行成功：{}".format(tool_name))
                    except Exception as e:
                        logger.error("工具执行失败：{}".format(e))
                        tool_result = {'success': False, 'error': str(e)}
                
                tool_calls_history.append({
                    'round': round_num + 1,
                    'tool_name': tool_name,
                    'tool_args': tool_args,
                    'tool_result': str(tool_result)[:500] if tool_result else None
                })
                
                # 检测重复调用
                if len(tool_calls_history) >= self.MAX_REPEATED_CALLS:
                    recent_calls = tool_calls_history[-self.MAX_REPEATED_CALLS:]
                    if all(c['tool_name'] == tool_name and c['tool_args'] == tool_args for c in recent_calls):
                        logger.warning("⚠️ 检测到连续 {} 次相同调用".format(self.MAX_REPEATED_CALLS))
                        final_reply = "⚠️ 检测到重复的工具调用，可能是模型陷入循环。"
                        break
                
                # 添加 assistant 消息和 tool 消息
                if response_message:
                    msg_dict = {
                        "role": "assistant",
                        "content": response_message.content,
                        "reasoning_content": getattr(response_message, "reasoning_content", None)
                    }
                    if hasattr(response_message, 'tool_calls') and response_message.tool_calls:
                        tc_list = []
                        for t in response_message.tool_calls:
                            tc_dict = {
                                "id": t.id,
                                "type": "function",
                                "function": {
                                    "name": t.function.name,
                                    "arguments": t.function.arguments
                                }
                            }
                            tc_list.append(tc_dict)
                        msg_dict["tool_calls"] = tc_list
                    tool_history.append(msg_dict)
                
                # 添加工具执行结果
                tool_history.append({
                    "role": "tool",
                    "tool_call_id": tool_id,
                    "content": str(tool_result)[:1000] if tool_result else ""
                })
                
                self._save_tool_result(tool_name, tool_result)
            
            # 多个 tool_calls 时直接继续下一轮
            if len(tool_call) > 1:
                current_message = None
                continue
        else:
            if not final_reply:
                final_reply = "⚠️ 任务执行过程中，达到了最大工具调用轮数限制。"
        
        self._save_conversation(message, final_reply)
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
        """保存工具执行结果"""
        tools_log_dir = self.memory_base / 'tools'
        tools_log_dir.mkdir(parents=True, exist_ok=True)
        
        date_str = datetime.now().strftime('%Y-%m-%d')
        log_file = tools_log_dir / f"tools_{date_str}.json"
        
        logs = []
        if log_file.exists():
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    logs = json.load(f)
            except:
                pass
        
        logs.append({
            'timestamp': datetime.now().isoformat(),
            'tool_name': tool_name,
            'user_id': self.user_id,
            'channel': self.channel,
            'result': str(result)[:1000] if result else None
        })
        
        logs = logs[-100:]
        try:
            with open(log_file, 'w', encoding='utf-8') as f:
                json.dump(logs, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存工具日志失败：{e}")
    
    def _save_conversation(self, user_message: str, ai_response: str):
        """保存对话"""
        date_str = datetime.now().strftime('%Y-%m-%d')
        conversation_file = self.memory_base / 'conversations' / 'webchat' / f"{self.user_id}_{date_str}.json"
        conversation_file.parent.mkdir(parents=True, exist_ok=True)
        
        conversations = []
        if conversation_file.exists():
            try:
                with open(conversation_file, 'r', encoding='utf-8') as f:
                    conversations = json.load(f)
            except:
                pass
        
        conversations.append({
            'session_id': 'webchat_session',
            'message': {
                'role': 'user',
                'content': user_message,
                'timestamp': datetime.now().isoformat()
            },
            'saved_at': datetime.now().isoformat()
        })
        conversations.append({
            'session_id': 'webchat_session',
            'message': {
                'role': 'assistant',
                'content': ai_response,
                'timestamp': datetime.now().isoformat(),
                'metadata': {'model': 'MiniMax-M2.7'}
            },
            'saved_at': datetime.now().isoformat()
        })
        
        conversations = conversations[-100:]
        try:
            with open(conversation_file, 'w', encoding='utf-8') as f:
                json.dump(conversations, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存对话失败：{e}")
    
    def trigger_heartbeat(self, intensity: str = 'normal') -> Dict:
        """手动触发心跳"""
        result = self.heartbeat.beat(force=True)
        return {
            'reply': f"💓 心跳已记录！\n\n时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}\n强度：{intensity}\n通道：{self.channel}\n\n我们的每次互动都会被记住～ 🦞",
            'timestamp': datetime.now().isoformat(),
            'action': 'heartbeat',
            'intensity': intensity,
            'data': result
        }
    
    def create_milestone(self, title: str, description: str = '', milestone_type: str = 'general') -> Dict:
        """创建里程碑"""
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
        """生成成长报告"""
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
        return []

    def _update_last_interaction(self):
        """更新最后互动时间"""
        try:
            import yaml
            relationship_path = Path("/归朴/return/config/relationship.yaml")
            if not relationship_path.exists():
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
        except Exception as e:
            logger.error(f"更新互动时间失败：{e}")