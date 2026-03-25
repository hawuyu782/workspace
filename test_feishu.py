#!/usr/bin/env python3
"""
归朴 - 飞书通道测试脚本

测试内容：
1. 核心导入测试
2. 通道初始化测试
3. 消息处理测试（模拟）
"""

import sys
from pathlib import Path

# 添加路径
sys.path.insert(0, str(Path(__file__).parent / 'src'))

print("=" * 60)
print("归朴 - 飞书通道测试")
print("=" * 60)

# 测试 1：核心导入
print("\n[测试 1] 核心导入...")
try:
    from webchat_core import WebChatCore
    print("✅ WebChatCore 导入成功")
except Exception as e:
    print(f"❌ WebChatCore 导入失败：{e}")
    sys.exit(1)

# 测试 2：核心初始化（飞书通道）
print("\n[测试 2] 核心初始化（飞书通道）...")
try:
    core = WebChatCore(user_id='feishu_test', channel='feishu')
    print(f"✅ 核心初始化成功")
    print(f"   - user_id: {core.user_id}")
    print(f"   - channel: {core.channel}")
except Exception as e:
    print(f"❌ 核心初始化失败：{e}")
    sys.exit(1)

# 测试 3：模型调用（需要 API Key）
print("\n[测试 3] 模型调用测试...")
import os
api_key = os.getenv('MINIMAX_API_KEY', '')
if api_key:
    print(f"✅ MiniMax API Key 已配置")
    print("   提示：完整测试需要启动飞书通道并发送真实消息")
else:
    print("⚠️  Mini  ️Max API Key 未配置（设置环境变量 MINIMAX_API_KEY）")

# 测试 4：关系配置
print("\n[测试 4] 关系配置检查...")
config_path = Path('/归朴/return/shared-memory/relationship/xiaozhua-xiaoyun.yaml')
if config_path.exists():
    print(f"✅ 关系配置文件存在：{config_path}")
else:
    print(f"⚠️  关系配置文件不存在：{config_path}")

print("\n" + "=" * 60)
print("测试完成！")
print("=" * 60)
print("\n下一步：")
print("1. 配置飞书 App ID 和 App Secret（config/feishu_config.yaml）")
print("2. 设置环境变量：export MINIMAX_API_KEY='your-key'")
print("3. 启动飞书通道：python3 start_feishu.py")
