"""
归朴 WebChat 核心集成 - 修复版

直接调用归朴原生核心模块，实现完全融合
"""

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
    
    def __init__(self, user_id: str = 'default_user', channel: str = 'webchat'):
        """
        初始化 WebChat 核心
        
        Args:
            user_id: 用户 ID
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
        处理用户消息（完全使用归朴核心 + 工具调用）
        """
        logger.info(f"处理消息：{message[:50]}...")
        
        # 1. 触发心跳
        try:
            logger.info("触发心跳...")
            self.heartbeat.beat(force=False)
            logger.info("心跳触发完成")
        except Exception as e:
            logger.error(f"心跳触发失败：{e}", exc_info=True)
        
        # 2. 获取关系状态
        trust_level = 5  # 默认信任度
        
        # 3. 判断是否需要工具
        tool_result = None
        tool_name = self._check_tool_needed(message, trust_level)
        
        if tool_name:
            logger.info(f"需要使用工具：{tool_name}")
            tool_result = self._execute_tool(tool_name, message)
            
            # 保存工具执行结果到记忆
            if tool_result:
                self._save_tool_result(tool_name, tool_result)
        
        # 4. 调用模型（带上工具结果）
        from model_caller import call_minimax
        response_text = call_minimax(message, context, tool_result, channel=self.channel)
        
        logger.info(f"模型响应：{response_text[:50]}...")
        
        # 5. 保存对话到 shared-memory
        self._save_conversation(message, response_text)
        
        # 更新最后互动时间
        self._update_last_interaction()
        
        return {
            'reply': response_text,
            'timestamp': datetime.now().isoformat(),
            'user_id': self.user_id,
            'channel': 'webchat',
            'tool_used': tool_name,
            'tool_result': tool_result
        }
    
    def _check_tool_needed(self, message: str, trust_level: int) -> Optional[str]:
        """
        判断是否需要调用工具
        
        Args:
            message: 用户消息
            trust_level: 信任度
        
        Returns:
            工具名称或 None
        """
        from tools.registry import list_tools, check_tool_access
        
        # 检查工具访问权限
        available_tools = [
            tool for tool in list_tools()
            if check_tool_access(tool['name'], trust_level)
        ]
        
        if not available_tools:
            return None
        
        # 让模型判断是否需要工具
        tools_desc = '\n'.join([f"- {t['name']}: {t['description']}" for t in available_tools])
        
        prompt = f"""用户消息：{message}
当前信任度：{trust_level}/10

可用工具：
{tools_desc}

请判断是否需要调用工具：
- 如果需要执行 Python 代码或 Shell 命令 → 返回 "execute_code"
- 如果不需要工具 → 返回 "None"

只返回工具名（execute_code）或 None，不要其他内容。"""
        
        from model_caller import call_minimax
        decision = call_minimax(prompt, context=None)
        decision = decision.strip()
        
        logger.info(f"工具决策原始响应：{decision}")
        
        # 解析决策（支持多种格式）
        if 'execute_code' in decision.lower():
            logger.info("工具决策：需要 execute_code")
            return 'execute_code'
        
        if decision.upper() == 'NONE' or decision == 'None' or decision == 'none' or not decision:
            logger.info("工具决策：不需要工具")
            return None
        
        # 检查是否是已知的工具名
        if decision in [t['name'] for t in available_tools]:
            logger.info(f"工具决策：需要 {decision}")
            return decision
        
        logger.info(f"工具决策：无法解析，返回 None")
        return None
    
    def _execute_tool(self, tool_name: str, message: str) -> Optional[Dict]:
        """
        执行工具
        
        Args:
            tool_name: 工具名称
            message: 用户消息
        
        Returns:
            工具执行结果
        """
        from tools.registry import get_tool
        
        tool_func = get_tool(tool_name)
        if not tool_func:
            logger.error(f"工具不存在：{tool_name}")
            return None
        
        try:
            # 从消息中提取代码
            code = self._extract_code_from_message(message)
            
            if not code:
                logger.warning("未能从消息中提取代码")
                return {'error': '未能识别代码'}
            
            # 执行工具
            if tool_name == 'execute_code_with_context':
                result = tool_func(code, {'user_id': self.user_id})
            else:
                result = tool_func(code)
            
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
        
        # 尝试匹配 ```python 代码块
        match = re.search(r'```(?:python)?\s*(.*?)\s*```', message, re.DOTALL)
        if match:
            return match.group(1).strip()
        
        # 尝试匹配 ```bash 命令块
        match = re.search(r'```(?:bash|shell|cmd)?\s*(.*?)\s*```', message, re.DOTALL)
        if match:
            return match.group(1).strip()
        
        # 检查是否包含常见的命令关键词
        command_keywords = ['ipconfig', 'ifconfig', 'ip addr', 'ping', 'curl', 'wget', '查看 IP', '查看 ip', '本机 IP', '本机 ip']
        if any(kw in message.lower() for kw in command_keywords):
            # 自动转换为命令
            if 'windows' in message.lower() or 'ipconfig' in message.lower():
                return 'ipconfig'
            else:
                return 'ip addr'
        
        # 如果没有代码块，尝试提取整个消息作为代码
        # 但要排除明显的自然语言
        if any(kw in message.lower() for kw in ['print', 'def ', 'import ', '=', '+', '-', '*', '/', 'ipconfig', 'ifconfig', 'ip addr']):
            return message.strip()
        
        return None
    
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
    
    def trigger_heartbeat(self, intensity: str = 'normal') -> Dict:
        """
        手动触发心跳（/心跳 命令）
        """
        # 使用归朴心跳 beat 方法
        result = self.heartbeat.beat(force=True)
        
        return {
            'reply': f"💓 心跳已记录！\n\n时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}\n强度：{intensity}\n通道：webchat\n\n我们的每次互动都会被记住～ 🦞",
            'timestamp': datetime.now().isoformat(),
            'action': 'heartbeat',
            'intensity': intensity,
            'data': result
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
            channel='webchat'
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
    
    def get_history(self, limit: int = 50) -> List[Dict]:
        """
        获取对话历史
        """
        # ConversationManager 没有 get_history 方法，使用 get_recent_messages
        # 返回空列表作为临时方案
        return []

    def _update_last_interaction(self):
        """
        更新最后互动时间到 relationship.yaml
        
        这会让心跳系统能准确计算互动频率
        """
        try:
            from pathlib import Path
            import yaml
            
            relationship_path = Path("/归朴/return/config/relationship.yaml")
            if not relationship_path.exists():
                logger.warning(f"关系档案不存在：{relationship_path}")
                return
            
            # 加载关系档案
            with open(relationship_path, "r", encoding="utf-8") as f:
                relationship_data = yaml.safe_load(f)
            
            # 更新互动时间
            if "auto" not in relationship_data:
                relationship_data["auto"] = {}
            
            relationship_data["auto"]["last_interaction"] = datetime.now().isoformat()
            
            # 增加对话计数
            current_count = relationship_data["auto"].get("total_conversations", 0)
            relationship_data["auto"]["total_conversations"] = current_count + 1
            
            # 原子性保存
            temp_path = relationship_path.with_suffix(".tmp")
            with open(temp_path, "w", encoding="utf-8") as f:
                yaml.dump(relationship_data, f, allow_unicode=True, default_flow_style=None)
            temp_path.replace(relationship_path)
            
            logger.info(f"互动时间已更新：{relationship_data['auto']['last_interaction']}")
        except Exception as e:
            logger.error(f"更新互动时间失败：{e}")
