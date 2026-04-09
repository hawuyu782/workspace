#!/usr/bin/env python3
"""
归朴 - 信任检查定时任务

职责：
1. 检查承诺履行情况
2. 逾期提醒
3. 周期性承诺自动更新
4. 主动发送提醒消息
"""

import sys
from pathlib import Path
from datetime import datetime

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.relationship.trust import TrustManager
from loguru import logger

def send_feishu_message(content: str) -> bool:
    """发送飞书消息"""
    try:
        from src.middleware.feishu_client import FeishuClient
        client = FeishuClient()
        client.send_message(content)
        return True
    except Exception as e:
        logger.warning(f"飞书消息发送失败: {e}")
        return False

def main():
    """主函数"""
    logger.info("=== 开始信任检查任务 ===")
    
    # 初始化信任管理器
    trust_manager = TrustManager()
    
    # 检查承诺（仅每日一次）
    report = trust_manager.check_and_log()
    
    if report:
        print(report)
        
        # 如果有逾期或即将到期的承诺，发送飞书提醒
        if "⚠️ 逾期提醒" in report or "🔔 即将到期" in report:
            logger.info("发现需要提醒的承诺，发送飞书通知...")
            send_feishu_message(f"【归朴信任提醒】\n\n{report}")
    else:
        print("今日已检查过承诺，无需重复检查")
    
    logger.info("=== 信任检查任务完成 ===")

if __name__ == "__main__":
    main()
