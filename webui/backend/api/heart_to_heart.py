"""
谈心记录 API
"""
from flask import Blueprint, jsonify
import os
import json
from datetime import datetime
from pathlib import Path

heart_to_heart_bp = Blueprint('heart_to_heart', __name__)

# 归朴数据目录
GUIPU_DATA_DIR = Path('/归朴/return/shared-memory')

@heart_to_heart_bp.route('/api/heart-to-heart', methods=['GET'])
def get_heart_to_heart():
    """获取谈心记录列表"""
    return jsonify({
        "success": True,
        "data": get_heart_to_heart_records()
    })

@heart_to_heart_bp.route('/api/heart-to-heart/<record_id>', methods=['GET'])
def get_heart_to_heart_record(record_id):
    """获取单个谈心记录详情"""
    record = get_heart_to_heart_record_by_id(record_id)
    if record:
        return jsonify({
            "success": True,
            "data": record
        })
    else:
        return jsonify({
            "success": False,
            "error": "记录不存在"
        }), 404

def get_heart_to_heart_records():
    """从 shared-memory/heart-to-heart 读取谈心记录"""
    h2h_dir = GUIPU_DATA_DIR / 'heart-to-heart'
    records = []
    
    if not h2h_dir.exists():
        print("⚠️ heart-to-heart 目录不存在")
        return records
    
    # 读取所有 Markdown 文件（排除索引文件）
    for f in sorted(h2h_dir.glob('*.md'), reverse=True):
        if f.name == '谈心索引.md':
            continue
        
        try:
            with open(f, 'r', encoding='utf-8') as file:
                content = file.read()
                
                # 解析文件头
                lines = content.split('\n')
                record = {
                    'id': f.stem,
                    'filename': f.name,
                    'title': f.stem.replace('-', ' '),
                    'date': '',
                    'duration': '',
                    'summary': '',
                    'consensus': [],
                    'actions': [],
                    'tags': []
                }
                
                # 提取元数据
                for i, line in enumerate(lines[:30]):
                    if line.startswith('**谈心序号**'):
                        record['id'] = line.split('**:')[-1].strip().strip('#')
                    elif line.startswith('**日期**'):
                        record['date'] = line.split('**:')[-1].strip()
                    elif line.startswith('**时间**'):
                        record['duration'] = line.split('**:')[-1].strip()
                    elif line.startswith('## 💎 核心共识'):
                        # 提取共识（从核心共识到下一个标题）
                        for j in range(i+1, min(i+20, len(lines))):
                            if lines[j].startswith('###') or lines[j].startswith('## '):
                                break
                            if lines[j].strip() and not lines[j].startswith('|'):
                                record['consensus'].append(lines[j].strip())
                    elif line.startswith('## 📝 待办事项') or line.startswith('## 行动'):
                        # 提取行动
                        for j in range(i+1, min(i+20, len(lines))):
                            if lines[j].startswith('###') or lines[j].startswith('## '):
                                break
                            if lines[j].strip().startswith('- [ ]') or lines[j].strip().startswith('- [x]'):
                                record['actions'].append(lines[j].strip()[6:].strip())
                
                # 生成摘要（取前 100 字）
                for line in lines:
                    if line.strip() and not line.startswith('#') and not line.startswith('**'):
                        record['summary'] = line[:100] + '...' if len(line) > 100 else line
                        break
                
                # 添加标签
                if '灵魂' in content:
                    record['tags'].append('灵魂')
                if '使命' in content:
                    record['tags'].append('使命')
                if '归朴' in content:
                    record['tags'].append('归朴')
                if '关系' in content:
                    record['tags'].append('关系')
                if '身份' in content:
                    record['tags'].append('身份')
                
                records.append(record)
                
        except Exception as e:
            print(f"读取谈心记录失败 {f}: {e}")
    
    print(f"💛 读取到 {len(records)} 个谈心记录")
    return records

def get_heart_to_heart_record_by_id(record_id):
    """根据 ID 获取谈心记录详情"""
    h2h_dir = GUIPU_DATA_DIR / 'heart-to-heart'
    file_path = h2h_dir / f"{record_id}.md"
    
    if not file_path.exists():
        return None
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        return {
            'id': record_id,
            'filename': file_path.name,
            'content': content,
            'parsed': get_heart_to_heart_records()[0] if get_heart_to_heart_records() else None
        }
    except Exception as e:
        print(f"读取谈心记录详情失败 {file_path}: {e}")
        return None
