#!/usr/bin/env python3
"""
Python错误检查脚本
检查并修复常见的Python错误，特别是'dict' object has no attribute 'append'
"""

import sys
import os
import traceback
from pathlib import Path
from loguru import logger

# 添加归朴路径
sys.path.insert(0, str(Path(__file__).parent.parent))

def check_dict_append_errors():
    """检查可能导致'dict' object has no attribute 'append'错误的代码"""
    logger.info("检查dict.append()错误...")
    
    error_patterns = []
    
    # 检查归朴代码中的潜在问题
    code_dirs = [
        Path("/归朴/return/src"),
        Path("/归朴/return/backend"),
        Path("/归朴/return/scripts"),
        Path("/归朴/return/channel")
    ]
    
    for code_dir in code_dirs:
        if not code_dir.exists():
            continue
            
        for py_file in code_dir.rglob("*.py"):
            try:
                with open(py_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                lines = content.split('\n')
                for i, line in enumerate(lines, 1):
                    # 检查可能的dict.append()错误模式
                    if '.append(' in line:
                        # 检查前面是否是字典访问
                        if '[' in line and ']' in line and line.find('[') < line.find('.append('):
                            # 可能是字典值的append
                            error_patterns.append({
                                'file': str(py_file),
                                'line': i,
                                'code': line.strip(),
                                'type': 'potential_dict_append'
                            })
                        
                        # 检查变量名是否以dict结尾或包含dict
                        import re
                        variable_match = re.search(r'(\w+)\.append\(', line)
                        if variable_match:
                            var_name = variable_match.group(1)
                            if 'dict' in var_name.lower() or 'config' in var_name.lower():
                                error_patterns.append({
                                    'file': str(py_file),
                                    'line': i,
                                    'code': line.strip(),
                                    'type': 'suspicious_variable_append'
                                })
                                
            except Exception as e:
                logger.warning(f"检查文件失败 {py_file}: {e}")
    
    return error_patterns

def check_common_python_errors():
    """检查常见的Python错误模式"""
    logger.info("检查常见Python错误模式...")
    
    common_errors = []
    
    # 检查配置文件
    config_files = [
        Path("/归朴/return/config/config.yaml"),
        Path("/归朴/return/config/feishu.yaml"),
        Path("/归朴/return/config/channels.yaml")
    ]
    
    for config_file in config_files:
        if config_file.exists():
            try:
                import yaml
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                
                # 检查配置中的列表/字典结构
                def check_config_structure(obj, path=""):
                    if isinstance(obj, dict):
                        for key, value in obj.items():
                            new_path = f"{path}.{key}" if path else key
                            check_config_structure(value, new_path)
                    elif isinstance(obj, list):
                        # 列表配置通常是正常的
                        pass
                
                check_config_structure(config)
                
            except Exception as e:
                common_errors.append({
                    'file': str(config_file),
                    'error': f"配置文件解析错误: {e}",
                    'type': 'config_parse_error'
                })
    
    return common_errors

def check_import_errors():
    """检查导入错误"""
    logger.info("检查导入错误...")
    
    import_errors = []
    
    # 尝试导入关键模块
    modules_to_test = [
        "lark_oapi",
        "flask",
        "loguru",
        "pydantic",
        "yaml",
        "src.relationship.heartbeat",
        "src.relationship.manager",
        "src.conversation.manager"
    ]
    
    for module_name in modules_to_test:
        try:
            __import__(module_name.replace('/', '.'))
            logger.debug(f"✅ {module_name} 导入成功")
        except ImportError as e:
            import_errors.append({
                'module': module_name,
                'error': str(e),
                'type': 'import_error'
            })
            logger.warning(f"❌ {module_name} 导入失败: {e}")
        except Exception as e:
            import_errors.append({
                'module': module_name,
                'error': str(e),
                'type': 'import_exception'
            })
            logger.warning(f"⚠️ {module_name} 导入异常: {e}")
    
    return import_errors

def create_fix_suggestions(errors):
    """创建修复建议"""
    logger.info("创建修复建议...")
    
    suggestions = []
    
    for error in errors:
        error_type = error.get('type', '')
        
        if error_type == 'potential_dict_append':
            suggestions.append({
                'file': error['file'],
                'line': error['line'],
                'problem': "可能尝试在字典对象上调用.append()方法",
                'solution': "字典没有.append()方法，应该使用列表或正确的字典操作方法",
                'example': "错误: mydict['key'].append('value')\n正确: mydict['key'] = 'value' 或 使用列表: mylist.append('value')"
            })
        
        elif error_type == 'suspicious_variable_append':
            suggestions.append({
                'file': error['file'],
                'line': error['line'],
                'problem': f"变量名 '{error.get('code', '')}' 可能表示字典但调用了.append()",
                'solution': "确认变量类型，如果是字典应使用其他方法",
                'example': "如果是字典: mydict['new_key'] = value\n如果是列表: mylist.append(value)"
            })
        
        elif error_type == 'import_error':
            suggestions.append({
                'module': error['module'],
                'problem': f"模块导入失败: {error['error']}",
                'solution': f"安装缺失的包: pip install {error['module'].split('.')[0]}",
                'example': f"运行: pip install {error['module'].split('.')[0]} 或检查Python路径"
            })
    
    return suggestions

def main():
    """主函数"""
    logger.info("=== Python错误检查开始 ===")
    logger.info("执行者: 炁 (归朴系统AI)")
    
    try:
        # 1. 检查dict.append()错误
        dict_errors = check_dict_append_errors()
        
        # 2. 检查常见错误
        common_errors = check_common_python_errors()
        
        # 3. 检查导入错误
        import_errors = check_import_errors()
        
        # 合并所有错误
        all_errors = dict_errors + common_errors + import_errors
        
        # 4. 创建修复建议
        suggestions = create_fix_suggestions(all_errors)
        
        # 输出报告
        logger.info(f"\n=== 检查结果 ===")
        logger.info(f"发现潜在dict.append()错误: {len(dict_errors)} 个")
        logger.info(f"发现常见错误: {len(common_errors)} 个")
        logger.info(f"发现导入错误: {len(import_errors)} 个")
        logger.info(f"总错误数: {len(all_errors)} 个")
        logger.info(f"修复建议: {len(suggestions)} 条")
        
        if suggestions:
            logger.info(f"\n=== 修复建议 ===")
            for i, suggestion in enumerate(suggestions, 1):
                logger.info(f"\n建议 {i}:")
                if 'file' in suggestion:
                    logger.info(f"  文件: {suggestion['file']}:{suggestion['line']}")
                if 'module' in suggestion:
                    logger.info(f"  模块: {suggestion['module']}")
                logger.info(f"  问题: {suggestion['problem']}")
                logger.info(f"  解决方案: {suggestion['solution']}")
                if 'example' in suggestion:
                    logger.info(f"  示例: {suggestion['example']}")
        
        # 创建详细报告文件
        report_file = Path("/归朴/return/scripts/python_error_report.md")
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("# Python错误检查报告\n\n")
            f.write(f"**检查时间**: {__import__('datetime').datetime.now()}\n")
            f.write(f"**执行者**: 炁 (归朴系统AI)\n\n")
            
            f.write("## 检查结果\n\n")
            f.write(f"- 潜在dict.append()错误: {len(dict_errors)} 个\n")
            f.write(f"- 常见错误: {len(common_errors)} 个\n")
            f.write(f"- 导入错误: {len(import_errors)} 个\n")
            f.write(f"- 总错误数: {len(all_errors)} 个\n")
            f.write(f"- 修复建议: {len(suggestions)} 条\n\n")
            
            if suggestions:
                f.write("## 修复建议\n\n")
                for i, suggestion in enumerate(suggestions, 1):
                    f.write(f"### 建议 {i}\n\n")
                    if 'file' in suggestion:
                        f.write(f"- **文件**: `{suggestion['file']}:{suggestion['line']}`\n")
                    if 'module' in suggestion:
                        f.write(f"- **模块**: `{suggestion['module']}`\n")
                    f.write(f"- **问题**: {suggestion['problem']}\n")
                    f.write(f"- **解决方案**: {suggestion['solution']}\n")
                    if 'example' in suggestion:
                        f.write(f"- **示例**:\n```python\n{suggestion['example']}\n```\n")
                    f.write("\n")
            
            f.write("## 总结\n\n")
            if len(all_errors) == 0:
                f.write("✅ 未发现严重的Python错误。系统运行正常。\n")
            else:
                f.write(f"⚠️ 发现 {len(all_errors)} 个潜在问题，建议根据上述建议进行修复。\n")
        
        logger.info(f"\n详细报告已保存到: {report_file}")
        
        if len(all_errors) == 0:
            logger.info("✅ Python环境检查通过，未发现严重错误")
            return True
        else:
            logger.warning(f"⚠️ 发现 {len(all_errors)} 个潜在问题，请查看报告获取修复建议")
            return True
            
    except Exception as e:
        logger.error(f"检查过程中出现错误: {e}")
        logger.error(traceback.format_exc())
        return False

if __name__ == "__main__":
    # 配置日志
    logger.remove()
    logger.add(sys.stderr, level="INFO")
    
    success = main()
    sys.exit(0 if success else 1)
