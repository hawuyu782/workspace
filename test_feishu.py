#!/usr/bin/env python3
"""
归朴 - 飞书 SDK 测试脚本

验证飞书应用配置是否正确，测试基础 API 调用
"""

import sys
sys.path.insert(0, '/归朴/return/src')

import lark_oapi as lark
from lark_oapi.api.im.v1 import *
from loguru import logger
import yaml

# 加载配置
with open('/归朴/return/config/feishu_config.yaml', 'r', encoding='utf-8') as f:
    config = yaml.safe_load(f)

feishu_config = config.get('channels', {}).get('feishu', {})
APP_ID = feishu_config.get('app_id')
APP_SECRET = feishu_config.get('app_secret')

print("=" * 60)
print("归朴 - 飞书 SDK 测试")
print("=" * 60)
print(f"App ID: {APP_ID}")
print(f"App Secret: {APP_SECRET[:10]}...")
print("=" * 60)

# 测试 1: 创建 API Client
print("\n测试 1: 创建 API Client...")
try:
    client = lark.Client.builder() \
        .app_id(APP_ID) \
        .app_secret(APP_SECRET) \
        .log_level(lark.LogLevel.INFO) \
        .build()
    print("✅ API Client 创建成功")
except Exception as e:
    print(f"❌ API Client 创建失败：{e}")
    sys.exit(1)

# 测试 2: 获取 Bot 自身信息
print("\n测试 2: 获取 Bot 自身信息...")
try:
    # 使用原生模式调用获取应用信息
    request = lark.BaseRequest.builder() \
        .http_method(lark.HttpMethod.GET) \
        .uri("/open-apis/application/v4/app_info") \
        .token_types({lark.AccessTokenType.TENANT}) \
        .build()
    
    response = client.request(request)
    
    if response.success():
        print("✅ 获取应用信息成功")
        print(f"响应：{response.raw.content[:200]}")
    else:
        print(f"⚠️  获取应用信息失败：{response.code} - {response.msg}")
        print("这可能是正常的，因为某些 API 需要额外权限")
        
except Exception as e:
    print(f"⚠️  获取应用信息异常：{e}")
    print("这可能是正常的，继续测试...")

# 测试 3: 发送测试消息（需要聊天 ID）
print("\n测试 3: 发送测试消息...")
chat_id = feishu_config.get('default_chat_id', '')

if not chat_id:
    print("⚠️  未配置 default_chat_id，跳过发送测试")
    print("\n💡 提示：需要在飞书中获取群聊 ID 或用户 ID")
    print("方法：")
    print("1. 在飞书群里@归朴助手")
    print("2. 查看日志获取 chat_id")
    print("3. 更新配置文件的 default_chat_id")
else:
    try:
        request = CreateMessageRequest.builder() \
            .receive_id_type("chat_id") \
            .request_body(CreateMessageRequestBody.builder()
                          .receive_id(chat_id)
                          .msg_type("text")
                          .content(lark.JSON.marshal({"text": "归朴飞书通道测试 🦞"}))
                          .build()) \
            .build()
        
        response = client.im.v1.message.create(request)
        
        if response.success():
            print(f"✅ 消息发送成功：{response.data.message_id}")
        else:
            print(f"❌ 消息发送失败：{response.code} - {response.msg}")
            
    except Exception as e:
        print(f"❌ 消息发送异常：{e}")

print("\n" + "=" * 60)
print("测试完成！")
print("=" * 60)
