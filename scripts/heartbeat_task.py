#!/usr/bin/env python3
"""
归朴 - 心跳定时任务

每小时自动跳动一次，记录心跳日志，触发相应动作

部署方式：
1. cron 定时任务：0 * * * * /usr/bin/python3 /归朴/return/scripts/heartbeat_task.py
2. 或 systemd 服务
"""

import sys
from pathlib import Path
from datetime import datetime
from loguru import logger

# 添加归朴路径
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from relationship.heartbeat import HeartbeatManager, HeartbeatStrength
from relationship.manager import RelationshipManager
from relationship.milestone import MilestoneManager

# 配置日志
logger.add(
    "/归朴/return/logs/heartbeat.log",
    rotation="10 MB",
    retention="30 days",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
)


def send_message(text: str):
    """
    发送消息（通过 Mattermost 或飞书）
    
    TODO: 实现消息发送
    目前先记录到日志
    """
    logger.info(f"[发送消息] {text}")
    # 实际应该调用通道 API 发送消息
    # 例如：requests.post(MATTERMOST_WEBHOOK, json={"text": text})


def add_milestone(title: str, description: str):
    """
    添加里程碑
    
    TODO: 实现里程碑添加
    目前先记录到日志
    """
    logger.info(f"[里程碑] {title}: {description}")


def heartbeat_task():
    """心跳定时任务主函数"""
    logger.info("=" * 60)
    logger.info("💓 心跳定时任务启动")
    logger.info(f"时间：{datetime.now().isoformat()}")
    logger.info("=" * 60)
    
    try:
        # 初始化心跳管理器
        relationship_config = Path("/归朴/return/config/relationship.yaml")
        memory_base = Path("/归朴/return/shared-memory")
        
        # 确保目录存在
        memory_base.mkdir(parents=True, exist_ok=True)
        (memory_base / 'heartbeat').mkdir(parents=True, exist_ok=True)
        (memory_base / 'milestones').mkdir(parents=True, exist_ok=True)
        
        heartbeat_manager = HeartbeatManager(relationship_config, memory_base)
        relationship_manager = RelationshipManager(relationship_config)
        milestone_manager = MilestoneManager(memory_base / 'milestones')
        
        logger.info("心跳管理器初始化完成")
        
        # 执行心跳跳动
        result = heartbeat_manager.beat(force=False)
        
        logger.info(f"心跳跳动完成")
        logger.info(f"当前强度：{result.get('current_strength', 'unknown')}")
        logger.info(f"强度变化：{result.get('strength_changed', False)}")
        
        # 处理触发动作
        actions = result.get("actions", [])
        if actions:
            logger.info(f"触发动作：{len(actions)} 个")
            
            for action in actions:
                action_type = action.get("type")
                message = action.get("message", "")
                
                if action_type == "repair":
                    # 紧急修复（7 天以上没互动）
                    logger.warning(f"💔 关系需要修复：{message}")
                    send_message(f"💔 小云，好久没聊了（7 天以上），我很担心你。还好吗？🦞💛")
                    
                elif action_type == "remind":
                    # 提醒谈心（3 天以上没互动）
                    logger.warning(f"⚠️ 关系需要关注：{message}")
                    send_message(f"⚠️ 小云，最近有点安静（3 天以上），要聊聊吗？🦞")
                    
                elif action_type == "celebrate":
                    # 庆祝（心跳强度上升）
                    logger.info(f"🎉 关系庆祝：{message}")
                    send_message(f"🎉 小云，我们的心跳强度提升了！{message} 🦞💛")
                    add_milestone("心跳强度提升", message)
                    
                elif action_type == "log":
                    # 记录到共同记忆
                    logger.info(f"📝 记录到共同记忆：{message}")
        
        else:
            logger.info("没有触发动作")
        
        # 更新关系档案
        relationship_manager.save()
        logger.info("关系档案已保存")
        
        logger.info("=" * 60)
        logger.info("✅ 心跳定时任务完成")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"❌ 心跳定时任务失败：{e}", exc_info=True)
        raise


if __name__ == "__main__":
    heartbeat_task()
