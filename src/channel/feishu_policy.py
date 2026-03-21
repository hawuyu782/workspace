#!/usr/bin/env python3
"""
归朴 - 飞书权限控制器

负责飞书通道的权限控制，包括 DM 配对、群聊白名单、@提及检测等。
参考 OpenClaw 的 policy.ts 设计。
"""

from typing import Dict, List, Optional, Set, Any
from dataclasses import dataclass, field
from loguru import logger
from pathlib import Path
import json
import time


@dataclass
class PairingRequest:
    """DM 配对请求"""
    code: str
    sender_id: str
    sender_name: Optional[str]
    created_at: float
    approved: bool = False


class FeishuPolicyManager:
    """
    飞书权限管理器
    
    职责：
    1. DM 权限控制（open/pairing/allowlist）
    2. 群聊权限控制（open/allowlist/disabled）
    3. 配对管理
    4. @提及检测
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化权限管理器
        
        Args:
            config: 飞书配置字典
        """
        self.dm_policy = config.get('dm_policy', 'pairing')  # open | pairing | allowlist
        self.group_policy = config.get('group_policy', 'allowlist')  # open | allowlist | disabled
        self.allow_from: Set[str] = set(config.get('allow_from', []))
        self.group_allow_from: Set[str] = set(config.get('group_allow_from', []))
        
        # 配对请求存储（内存 + 持久化）
        self.pairing_requests: Dict[str, PairingRequest] = {}  # sender_id -> PairingRequest
        self.paired_users: Set[str] = set()  # 已配对的用户 ID
        
        # 加载已配对用户
        self._load_paired_users()
        
        logger.info(f"飞书权限管理器初始化完成")
        logger.info(f"DM 策略：{self.dm_policy}")
        logger.info(f"群聊策略：{self.group_policy}")
        logger.info(f"允许列表：{len(self.allow_from)} 个用户/群组")
    
    def _ensure_paired_users_file(self) -> Path:
        """确保配对用户文件存在"""
        paired_file = Path("/归朴/return/shared-memory/feishu_paired_users.json")
        paired_file.parent.mkdir(parents=True, exist_ok=True)
        return paired_file
    
    def _load_paired_users(self):
        """加载已配对用户"""
        paired_file = self._ensure_paired_users_file()
        
        if paired_file.exists():
            try:
                with open(paired_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.paired_users = set(data.get('paired_users', []))
                logger.info(f"已加载 {len(self.paired_users)} 个已配对用户")
            except Exception as e:
                logger.error(f"加载配对用户失败：{e}")
                self.paired_users = set()
        else:
            self.paired_users = set()
    
    def _save_paired_users(self):
        """保存已配对用户"""
        paired_file = self._ensure_paired_users_file()
        
        try:
            with open(paired_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'paired_users': list(self.paired_users),
                    'updated_at': time.time()
                }, f, ensure_ascii=False, indent=2)
            logger.debug("已保存配对用户列表")
        except Exception as e:
            logger.error(f"保存配对用户失败：{e}")
    
    def check_dm_permission(
        self,
        sender_id: str,
        sender_name: Optional[str] = None
    ) -> tuple[bool, Optional[str]]:
        """
        检查 DM 权限
        
        Args:
            sender_id: 发送者 ID（open_id）
            sender_name: 发送者名称（可选）
            
        Returns:
            tuple[bool, Optional[str]]: (是否允许，拒绝原因)
        """
        if self.dm_policy == 'open':
            # 开放模式：允许所有
            logger.debug(f"DM 权限检查（open）：{sender_id} ✅")
            return True, None
        
        elif self.dm_policy == 'pairing':
            # 配对模式：检查是否已配对
            if sender_id in self.paired_users:
                logger.debug(f"DM 权限检查（pairing-已配对）：{sender_id} ✅")
                return True, None
            
            # 未配对，创建配对请求
            if sender_id not in self.pairing_requests:
                code = self._generate_pairing_code()
                self.pairing_requests[sender_id] = PairingRequest(
                    code=code,
                    sender_id=sender_id,
                    sender_name=sender_name,
                    created_at=time.time()
                )
                logger.info(f"创建配对请求：{sender_id} - {code}")
            
            return False, f"需要配对，配对码：{self.pairing_requests[sender_id].code}"
        
        elif self.dm_policy == 'allowlist':
            # 白名单模式：检查是否在允许列表
            if sender_id in self.allow_from:
                logger.debug(f"DM 权限检查（allowlist）：{sender_id} ✅")
                return True, None
            
            logger.warning(f"DM 权限检查（allowlist-拒绝）：{sender_id} ❌")
            return False, "不在白名单中"
        
        # 默认拒绝
        return False, "未知 DM 策略"
    
    def check_group_permission(
        self,
        group_id: str,
        sender_id: Optional[str] = None
    ) -> tuple[bool, Optional[str]]:
        """
        检查群聊权限
        
        Args:
            group_id: 群聊 ID
            sender_id: 发送者 ID（可选，用于 sender 级别的 allowlist）
            
        Returns:
            tuple[bool, Optional[str]]: (是否允许，拒绝原因)
        """
        if self.group_policy == 'disabled':
            # 禁用模式：拒绝所有
            logger.warning(f"群聊权限检查（disabled-拒绝）：{group_id} ❌")
            return False, "群聊已禁用"
        
        elif self.group_policy == 'open':
            # 开放模式：允许所有
            logger.debug(f"群聊权限检查（open）：{group_id} ✅")
            return True, None
        
        elif self.group_policy == 'allowlist':
            # 白名单模式：检查群聊是否在允许列表
            if group_id in self.group_allow_from:
                logger.debug(f"群聊权限检查（allowlist）：{group_id} ✅")
                return True, None
            
            # 检查 sender 是否在群聊 sender 允许列表
            if sender_id and sender_id in self.allow_from:
                logger.debug(f"群聊权限检查（sender allowlist）：{sender_id} ✅")
                return True, None
            
            logger.warning(f"群聊权限检查（allowlist-拒绝）：{group_id} ❌")
            return False, "群聊不在白名单中"
        
        # 默认拒绝
        return False, "未知群聊策略"
    
    def _generate_pairing_code(self) -> str:
        """生成配对码（6 位数字）"""
        import random
        return ''.join([str(random.randint(0, 9)) for _ in range(6)])
    
    def approve_pairing(self, sender_id: str, code: str) -> tuple[bool, Optional[str]]:
        """
        批准配对请求
        
        Args:
            sender_id: 发送者 ID
            code: 配对码
            
        Returns:
            tuple[bool, Optional[str]]: (是否成功，错误信息)
        """
        if sender_id not in self.pairing_requests:
            return False, "配对请求不存在"
        
        request = self.pairing_requests[sender_id]
        
        if request.code != code:
            return False, "配对码错误"
        
        # 批准配对
        request.approved = True
        self.paired_users.add(sender_id)
        self._save_paired_users()
        
        # 清理配对请求
        del self.pairing_requests[sender_id]
        
        logger.info(f"配对已批准：{sender_id}")
        return True, None
    
    def get_pairing_info(self, sender_id: str) -> Optional[PairingRequest]:
        """
        获取配对请求信息
        
        Args:
            sender_id: 发送者 ID
            
        Returns:
            Optional[PairingRequest]: 配对请求信息
        """
        return self.pairing_requests.get(sender_id)
    
    def build_pairing_reply(self, sender_id: str) -> str:
        """
        构建配对回复消息
        
        Args:
            sender_id: 发送者 ID
            
        Returns:
            str: 配对回复消息
        """
        request = self.get_pairing_info(sender_id)
        
        if not request:
            return "配对请求不存在"
        
        return f"""🦞 归朴助手配对请求

您的配对码是：**{request.code}**

请在管理员处输入此配对码完成配对。
配对成功后，您将可以与我私聊。

配对码有效期：24 小时
"""
    
    def check_mention(
        self,
        content: str,
        bot_open_id: Optional[str] = None,
        mentions: Optional[List[Dict]] = None
    ) -> tuple[bool, List[str]]:
        """
        检查@提及
        
        Args:
            content: 消息内容
            bot_open_id: Bot 的 open_id
            mentions: 提及列表
            
        Returns:
            tuple[bool, List[str]]: (是否提及 Bot，提及的用户 ID 列表)
        """
        mentioned_bot = False
        mentioned_users = []
        
        # 检查 mentions 列表
        if mentions:
            for mention in mentions:
                mention_id = mention.get('id', {}).get('open_id', '')
                mention_name = mention.get('name', '')
                
                if bot_open_id and mention_id == bot_open_id:
                    mentioned_bot = True
                    logger.debug(f"检测到@Bot：{mention_name}")
                
                mentioned_users.append(mention_id)
        
        # 检查内容中是否有@bot（备用检测）
        if not mentioned_bot and bot_open_id:
            # 简单检测：内容中包含 bot_open_id
            if bot_open_id in content:
                mentioned_bot = True
        
        return mentioned_bot, mentioned_users
    
    def strip_bot_mention(self, content: str, mentions: Optional[List[Dict]] = None) -> str:
        """
        移除@Bot 提及
        
        Args:
            content: 消息内容
            mentions: 提及列表
            
        Returns:
            str: 清理后的内容
        """
        if not mentions:
            return content
        
        result = content
        for mention in mentions:
            mention_name = mention.get('name', '')
            mention_key = mention.get('key', '')
            
            # 移除 @name
            if mention_name:
                result = result.replace(f"@{mention_name}", "").strip()
            
            # 移除 mention key（飞书内部格式）
            if mention_key:
                result = result.replace(mention_key, "").strip()
        
        return result.strip()


# ===== 便捷函数 =====

def create_feishu_policy_manager(config: Dict[str, Any]) -> FeishuPolicyManager:
    """
    创建飞书权限管理器
    
    Args:
        config: 飞书配置字典
        
    Returns:
        FeishuPolicyManager: 权限管理器实例
    """
    return FeishuPolicyManager(config)


# ===== 使用示例 =====

if __name__ == "__main__":
    # 示例配置
    config = {
        'dm_policy': 'pairing',
        'group_policy': 'allowlist',
        'allow_from': ['ou_xxx'],
        'group_allow_from': ['oc_xxx']
    }
    
    # 创建权限管理器
    manager = create_feishu_policy_manager(config)
    
    # 测试 DM 权限
    allowed, reason = manager.check_dm_permission("ou_new_user")
    print(f"DM 权限：{allowed}, 原因：{reason}")
    
    # 测试群聊权限
    allowed, reason = manager.check_group_permission("oc_allowed_group")
    print(f"群聊权限：{allowed}, 原因：{reason}")
    
    # 测试@提及检测
    content = "@归朴助手 你好"
    mentions = [{'id': {'open_id': 'ou_bot'}, 'name': '归朴助手'}]
    mentioned_bot, mentioned_users = manager.check_mention(content, 'ou_bot', mentions)
    print(f"提及 Bot: {mentioned_bot}, 提及用户：{mentioned_users}")
