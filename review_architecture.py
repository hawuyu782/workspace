#!/usr/bin/env python3
"""
归朴架构 2.1 - 设计与实现对比审查
"""

import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent / 'src'))

print("=" * 80)
print("🏗️ 归朴架构 2.1 - 设计与实现对比审查")
print("=" * 80)
print(f"📅 审查时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)

# ============ 检查函数定义 ============

def check_architecture_layers():
    """检查架构分层"""
    print("\n1️⃣ 架构分层检查")
    print("-" * 80)
    
    layers = {
        'src/channel/': '通道层',
        'src/relationship/': '关系引擎层',
        'src/memory/': '记忆层',
        'src/model/': '模型层',
        'src/tools/': '工具能力层',
        'src/conversation/': '对话模块',
        'src/wake/': '唤醒模块'
    }
    
    results = {}
    for path, desc in layers.items():
        exists = (Path(__file__).parent / path).exists()
        results[path] = exists
        status = "✅" if exists else "❌"
        print(f"   {status} {desc}: {path}")
    
    return all(results.values())

def check_tool_call_design():
    """检查工具调用设计"""
    print("\n\n2️⃣ 工具调用设计检查")
    print("-" * 80)
    
    checks = {
        'model_caller.py': 'src/model_caller.py',
        'webchat_core.py': 'src/webchat_core.py',
        'tools/registry.py': 'src/tools/registry.py',
        'memory/tool_logger.py': 'src/memory/tool_logger.py'
    }
    
    results = {}
    for check_name, file_path in checks.items():
        exists = (Path(__file__).parent / file_path).exists()
        results[check_name] = exists
        status = "✅" if exists else "❌"
        print(f"   {status} {check_name}: {file_path}")
    
    # 检查返回值
    print("\n   📝 model_caller.py 返回值检查:")
    model_caller_path = Path(__file__).parent / 'src/model_caller.py'
    if model_caller_path.exists():
        content = model_caller_path.read_text(encoding='utf-8')
        if '-> tuple[str, Optional[Dict], Optional[Dict]]' in content:
            print(f"   ✅ 返回三元组：(reply, tool_call_meta, tool_result_meta)")
        else:
            print(f"   ⚠️  返回值格式待确认")
    
    # 检查 webchat_core 感知方法
    print("\n   📝 webchat_core.py 感知方法检查:")
    webchat_core_path = Path(__file__).parent / 'src/webchat_core.py'
    if webchat_core_path.exists():
        content = webchat_core_path.read_text(encoding='utf-8')
        methods = ['_log_tool_call', '_update_relationship', 'tool_logger']
        for method in methods:
            if method in content:
                print(f"   ✅ {method} 已实现")
            else:
                print(f"   ❌ {method} 未实现")
                results[f'webchat_core.{method}'] = False
    
    return all(results.values())

def check_tools_implementation():
    """检查工具实现"""
    print("\n\n3️⃣ 工具能力层检查")
    print("-" * 80)
    
    tools = {
        'execute_code': 'src/tools/execute_code.py',
        'read_file': 'src/tools/read_file.py',
        'write_file': 'src/tools/write_file.py',
        'web_search': 'src/tools/web_search.py'
    }
    
    results = {}
    for tool_name, file_path in tools.items():
        exists = (Path(__file__).parent / file_path).exists()
        results[tool_name] = exists
        status = "✅" if exists else "❌"
        print(f"   {status} {tool_name}: {file_path}")
    
    # 检查工具注册
    print("\n   📝 工具注册检查:")
    from tools.registry import tools_registry
    registered_tools = list(tools_registry.keys())
    print(f"   ✅ 已注册工具：{', '.join(registered_tools)}")
    
    required_tools = ['execute_code', 'read_file', 'write_file', 'web_search']
    for tool in required_tools:
        if tool in registered_tools:
            print(f"   ✅ {tool} 已注册")
        else:
            print(f"   ❌ {tool} 未注册")
            results[f'{tool}_registered'] = False
    
    # 检查 TOOLS_SCHEMA
    print("\n   📝 TOOLS_SCHEMA 检查:")
    from model_caller import TOOLS_SCHEMA
    print(f"   ✅ 已定义 {len(TOOLS_SCHEMA)} 个工具 Schema")
    for schema in TOOLS_SCHEMA:
        tool_name = schema['function']['name']
        print(f"   ✅ {tool_name} Schema 已定义")
    
    return all(results.values())

def check_memory_layer():
    """检查记忆层"""
    print("\n\n4️⃣ 记忆层检查")
    print("-" * 80)
    
    memory_dirs = {
        'shared-memory/relationship/': '关系档案',
        'shared-memory/heartbeat/': '心跳日志',
        'shared-memory/tool-calls/': '工具调用日志',
        'shared-memory/milestones/': '里程碑',
        'shared-memory/conversations/': '对话记录'
    }
    
    results = {}
    for dir_path, desc in memory_dirs.items():
        exists = (Path(__file__).parent / dir_path).exists()
        results[dir_path] = exists
        status = "✅" if exists else "❌"
        print(f"   {status} {desc}: {dir_path}")
    
    return all(results.values())

def check_security_system():
    """检查安全系统"""
    print("\n\n5️⃣ 安全系统检查")
    print("-" * 80)
    
    # 检查工具权限
    print("   📝 工具权限分级:")
    from tools.registry import tools_registry
    for tool_name, tool_info in tools_registry.items():
        trust_required = "需要" if tool_info['requires_trust'] else "无需"
        threshold = tool_info['trust_threshold']
        print(f"   ✅ {tool_name}: {trust_required}信任度 (阈值：{threshold})")
    
    # 检查路径白名单
    print("\n   📝 路径白名单:")
    from tools.read_file import ALLOWED_DIRS as read_allowed
    from tools.write_file import ALLOWED_WRITE_DIRS as write_allowed
    
    print(f"   ✅ read_file: {len(read_allowed)} 个目录")
    print(f"   ✅ write_file: {len(write_allowed)} 个目录")
    
    # 检查黑名单
    from tools.write_file import FORBIDDEN_FILES
    print(f"   ✅ write_file 黑名单：{len(FORBIDDEN_FILES)} 个文件")
    
    return True

# ============ 执行检查 ============

design_checks = {
    '架构分层': check_architecture_layers,
    '工具调用设计': check_tool_call_design,
    '工具能力层': check_tools_implementation,
    '记忆层': check_memory_layer,
    '安全系统': check_security_system
}

print("\n" + "=" * 80)
print("开始架构审查...")
print("=" * 80)

results = {}
for check_name, check_func in design_checks.items():
    try:
        results[check_name] = check_func()
    except Exception as e:
        print(f"\n❌ {check_name} 检查失败：{e}")
        import traceback
        traceback.print_exc()
        results[check_name] = False

# ============ 总结 ============

print("\n\n" + "=" * 80)
print("📋 架构审查总结")
print("=" * 80)

for check_name, passed in results.items():
    status = "✅ 通过" if passed else "❌ 偏离"
    print(f"{status} - {check_name}")

all_passed = all(results.values())

if all_passed:
    print("\n\n🎉 恭喜！代码完全符合架构 2.1 设计！")
    print("\n✅ 没有发现偏离设计的地方")
else:
    print("\n\n⚠️ 发现偏离设计的地方，请检查上述标记为 ❌ 的项目")

print("\n" + "=" * 80)
