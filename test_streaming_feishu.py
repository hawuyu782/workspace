#!/usr/bin/env python3
"""
归朴 - 飞书流式卡片测试脚本

用于测试流式卡片功能是否正常工作
"""

import asyncio
import sys
from pathlib import Path

# 添加归朴路径
sys.path.insert(0, str(Path(__file__).parent / 'src'))
sys.path.insert(0, str(Path(__file__).parent / 'src' / 'channel'))

import lark_oapi as lark
from streaming_card import FeishuStreamingSession, stream_feishu_message

# 配置（从 feishu.yaml 加载）
APP_ID = "cli_a92037699cb81bca"
APP_SECRET = "L55n5Wp8QJAinUZu85GZufDRGy3UkU5H"
TEST_USER_OPEN_ID = "ou_0421f42db9364e17418720d6f7632bab"  # 小云的 OpenID


async def test_streaming_card():
    """测试流式卡片功能"""
    print("=" * 60)
    print("归朴 - 飞书流式卡片测试")
    print("=" * 60)
    
    # 创建 API Client
    print("\n1. 创建 API Client...")
    client = lark.Client.builder() \
        .app_id(APP_ID) \
        .app_secret(APP_SECRET) \
        .log_level(lark.LogLevel.INFO) \
        .build()
    print("✅ API Client 创建成功")
    
    # 创建流式会话
    print("\n2. 创建流式会话...")
    session = FeishuStreamingSession(client, APP_ID, APP_SECRET)
    
    # 开始流式
    print("\n3. 开始流式（发送'正在思考'卡片）...")
    await session.start(
        receive_id=TEST_USER_OPEN_ID,
        receive_id_type="open_id",
        header_title="归朴助手测试 🦞"
    )
    print(f"✅ 流式卡片已创建：{session.card_id}")
    print(f"✅ 消息 ID: {session.message_id}")
    
    # 流式更新
    print("\n4. 开始流式更新（模拟打字机效果）...")
    test_text = "你好！我是归朴助手 🦞\n\n我正在测试流式卡片功能。\n\n这次测试将验证：\n1. 卡片创建\n2. 流式更新\n3. 卡片关闭\n\n测试成功！✨"
    
    chunk_size = 3
    for i in range(0, len(test_text), chunk_size):
        chunk = test_text[i:i+chunk_size]
        await session.update(chunk)
        print(f"  发送 chunk: {chunk!r}")
        await asyncio.sleep(0.1)  # 100ms 延迟
    
    # 关闭流式
    print("\n5. 关闭流式模式...")
    await session.close(test_text)
    print("✅ 流式卡片已关闭")
    
    print("\n" + "=" * 60)
    print("测试完成！请在飞书中查看效果。")
    print("=" * 60)


async def test_streaming_helper():
    """测试便捷函数"""
    print("\n" + "=" * 60)
    print("归朴 - 飞书流式卡片便捷函数测试")
    print("=" * 60)
    
    # 创建 API Client
    client = lark.Client.builder() \
        .app_id(APP_ID) \
        .app_secret(APP_SECRET) \
        .log_level(lark.LogLevel.INFO) \
        .build()
    
    # 消息生成器
    async def generate_reply():
        yield "⏳ 正在思考..."
        await asyncio.sleep(0.5)
        
        yield "\n\n你好！"
        await asyncio.sleep(0.3)
        
        yield "这是使用便捷函数的测试。"
        await asyncio.sleep(0.3)
        
        yield "\n\n体验非常好！🦞"
    
    # 使用便捷函数
    print("\n使用便捷函数发送流式消息...")
    await stream_feishu_message(
        client=client,
        app_id=APP_ID,
        app_secret=APP_SECRET,
        receive_id=TEST_USER_OPEN_ID,
        message_generator=generate_reply(),
        header_title="归朴助手 - 便捷函数测试"
    )
    
    print("\n✅ 便捷函数测试完成！")


if __name__ == "__main__":
    print("\n请选择测试模式：")
    print("1. 基础流式卡片测试")
    print("2. 便捷函数测试")
    print("3. 全部测试")
    
    choice = input("\n请输入选项 (1/2/3): ").strip()
    
    if choice == "1":
        asyncio.run(test_streaming_card())
    elif choice == "2":
        asyncio.run(test_streaming_helper())
    elif choice == "3":
        asyncio.run(test_streaming_card())
        asyncio.run(test_streaming_helper())
    else:
        print("无效选项，退出。")
