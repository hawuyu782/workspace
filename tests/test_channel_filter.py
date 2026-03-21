"""
归朴 - 通道单元测试

测试内容：
1. 标签过滤函数
2. 消息去重函数
3. 通道配置加载
"""

import sys
from pathlib import Path

# 添加路径
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

print("=" * 60)
print("归朴 - 通道单元测试")
print("=" * 60)

# ===== 测试 1：标签过滤函数 =====
print("\n[测试 1] 标签过滤函数...")
try:
    from model_caller import filter_model_output
    
    # 测试 1.1: 过滤 think 标签
    test_input = """<think>
    让我思考一下...
    </think>
    这是最终回复。"""
    result = filter_model_output(test_input)
    assert '<think>' not in result, "think 标签未被过滤"
    assert '这是最终回复' in result, "正常内容被误删"
    print("  ✅ think 标签过滤正常")
    
    # 测试 1.2: 过滤 tool_call 标签
    test_input = """<minimax:tool_call>
    {"name": "execute_code", "arguments": {"code": "print(1)"}}
    </minimax:tool_call>
    工具执行完成。"""
    result = filter_model_output(test_input)
    assert '<minimax:tool_call>' not in result, "tool_call 标签未被过滤"
    assert '工具执行完成' in result, "正常内容被误删"
    print("  ✅ tool_call 标签过滤正常")
    
    # 测试 1.3: 过滤单独标签
    test_input = """</minimax:tool_call>
    <minimax:thinking>思考内容</minimax:thinking>
    正常文本"""
    result = filter_model_output(test_input)
    assert '</minimax:' not in result, "单独标签未被过滤"
    assert '正常文本' in result, "正常内容被误删"
    print("  ✅ 单独标签过滤正常")
    
    # 测试 1.4: 清理空白行
    test_input = """
    
    第一行
    
    第二行
    
    """
    result = filter_model_output(test_input)
    lines = result.split('\n')
    assert len(lines) == 2, f"空白行未清理：{lines}"
    assert lines[0] == '第一行', "第一行错误"
    assert lines[1] == '第二行', "第二行错误"
    print("  ✅ 空白行清理正常")
    
    # 测试 1.5: 空输入
    result = filter_model_output("")
    assert result == "", "空输入应该返回空字符串"
    print("  ✅ 空输入处理正常")
    
    print("\n✅ 标签过滤函数测试全部通过！")
    
except Exception as e:
    print(f"\n❌ 标签过滤函数测试失败：{e}")
    import traceback
    traceback.print_exc()

# ===== 测试 2：消息去重函数 =====
print("\n[测试 2] 消息去重函数...")
try:
    # 模拟去重模块
    import time
    import json
    from pathlib import Path
    
    DEDUP_FILE = Path('/tmp/test_feishu_dedup.json')
    DEDUP_TTL_SECONDS = 2  # 2 秒 TTL（测试用）
    seen_messages = {}
    
    def is_duplicate(message_id: str) -> bool:
        now = time.time()
        if message_id in seen_messages:
            if now - seen_messages[message_id] > DEDUP_TTL_SECONDS:
                del seen_messages[message_id]
                return False
            return True
        seen_messages[message_id] = now
        return False
    
    # 测试 2.1: 首次消息不重复
    msg_id = "test_msg_1"
    assert is_duplicate(msg_id) == False, "首次消息应该是新的"
    print("  ✅ 首次消息不重复")
    
    # 测试 2.2: 短时间内重复消息
    assert is_duplicate(msg_id) == True, "短时间内重复消息应该被识别"
    print("  ✅ 重复消息被识别")
    
    # 测试 2.3: TTL 过期后不重复
    time.sleep(3)  # 等待 TTL 过期
    assert is_duplicate(msg_id) == False, "TTL 过期后应该是新的"
    print("  ✅ TTL 过期后不重复")
    
    print("\n✅ 消息去重函数测试全部通过！")
    
except Exception as e:
    print(f"\n❌ 消息去重函数测试失败：{e}")
    import traceback
    traceback.print_exc()

# ===== 测试 3：通道配置加载 =====
print("\n[测试 3] 通道配置加载...")
try:
    import yaml
    
    config_path = Path(__file__).parent.parent / 'config' / 'feishu.yaml'
    assert config_path.exists(), f"配置文件不存在：{config_path}"
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    assert 'feishu' in config, "配置中缺少 feishu 部分"
    assert 'app_id' in config['feishu'], "配置中缺少 app_id"
    assert 'app_secret' in config['feishu'], "配置中缺少 app_secret"
    
    print(f"  ✅ 配置文件加载成功")
    print(f"  ✅ App ID: {config['feishu']['app_id'][:10]}...")
    print(f"  ✅ App Secret: {config['feishu']['app_secret'][:10]}...")
    
    print("\n✅ 通道配置加载测试全部通过！")
    
except Exception as e:
    print(f"\n❌ 通道配置加载测试失败：{e}")
    import traceback
    traceback.print_exc()

# ===== 总结 =====
print("\n" + "=" * 60)
print("测试完成！")
print("=" * 60)
