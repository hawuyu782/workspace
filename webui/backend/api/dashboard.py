"""
仪表板 API - 读取真实的归朴数据
"""
from flask import Blueprint, jsonify, request
import os
import json
import yaml
from datetime import datetime, timedelta
from pathlib import Path

dashboard_bp = Blueprint('dashboard', __name__)

# 归朴数据目录
GUIPU_DATA_DIR = Path('/归朴/return/shared-memory')
CONFIG_DIR = Path('/归朴/return/config')

@dashboard_bp.route('/api/dashboard', methods=['GET'])
def get_dashboard():
    """获取仪表板数据（简化版：只返回关系状态和心跳趋势）"""
    return jsonify({
        "success": True,
        "data": {
            "relationship": get_relationship_status(),
            "heartbeat_trend": get_heartbeat_trend()
        }
    })

@dashboard_bp.route('/api/relationship', methods=['GET'])
def get_relationship():
    """获取关系状态"""
    return jsonify({
        "success": True,
        "data": get_relationship_status()
    })

@dashboard_bp.route('/api/heartbeat/trend', methods=['GET'])
def get_heartbeat():
    """获取心跳趋势"""
    days = int(request.args.get('days', 7))
    return jsonify({
        "success": True,
        "data": get_heartbeat_trend(days)
    })

@dashboard_bp.route('/api/milestones', methods=['GET'])
def get_milestones():
    """获取里程碑列表（从 relationship.yaml 读取）"""
    return jsonify({
        "success": True,
        "data": get_milestones_from_memory()
    })

def get_relationship_status():
    """获取关系状态（从 relationship.yaml 读取）"""
    try:
        config_file = CONFIG_DIR / 'relationship.yaml'
        if not config_file.exists():
            return get_mock_relationship_status()
        
        with open(config_file, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        rel = data.get('relationship', {})
        manual = data.get('manual', {})
        growth = manual.get('growth', {}) if manual else {}
        
        established = rel.get('established', '2026-02-27')
        if isinstance(established, str):
            established_date = datetime.strptime(established, '%Y-%m-%d')
            days_together = (datetime.now() - established_date).days
        else:
            days_together = 23
        
        trust_level = growth.get('trust_level', 'medium') if growth else 'medium'
        rapport_level = growth.get('rapport_level', 'medium') if growth else 'medium'
        
        level_to_score = {'low': 4, 'medium': 6, 'high': 8}
        trust_score = level_to_score.get(trust_level, 6)
        rapport_score = level_to_score.get(rapport_level, 6)
        
        return {
            "trust_level": trust_level,
            "trust_score": trust_score,
            "rapport_level": rapport_level,
            "rapport_score": rapport_score,
            "days_together": days_together,
            "stage": growth.get('stage', 'partner') if growth else 'partner'
        }
    except Exception as e:
        print(f"读取关系状态失败：{e}")
        return get_mock_relationship_status()

def get_mock_relationship_status():
    """模拟关系状态（备用）"""
    return {
        "trust_score": 8,
        "rapport_score": 8,
        "days_together": 23,
        "status": "active"
    }

def get_heartbeat_trend(days=7):
    """获取心跳趋势（从 heartbeat 日志读取）"""
    try:
        heartbeat_dir = GUIPU_DATA_DIR / 'heartbeat'
        if not heartbeat_dir.exists():
            return get_mock_heartbeat_trend(days)
        
        trend = []
        now = datetime.now()
        
        for i in range(days):
            date = now - timedelta(days=i)
            date_str = date.strftime('%Y-%m-%d')
            
            log_file = heartbeat_dir / f"{date_str}.md"
            count = 0
            intensity = "normal"
            
            if log_file.exists():
                with open(log_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    lines = [l for l in content.split('\n') if l.strip() and not l.startswith('#') and not l.startswith('-')]
                    count = max(len(lines) // 2, 1)
                    
                    if 'strong' in content.lower() or count > 30:
                        intensity = "high"
                    elif count < 10:
                        intensity = "low"
            
            trend.append({
                "date": date_str,
                "count": count,
                "intensity": intensity
            })
        
        return trend
    except Exception as e:
        print(f"读取心跳趋势失败：{e}")
        return get_mock_heartbeat_trend(days)

def get_mock_heartbeat_trend(days=7):
    """模拟心跳趋势（备用）"""
    trend = []
    now = datetime.now()
    for i in range(days):
        date = now - timedelta(days=days-i-1)
        trend.append({
            "date": date.strftime('%Y-%m-%d'),
            "count": 15 + (i * 3) % 10,
            "intensity": "normal"
        })
    return trend

def get_milestones_from_memory():
    """从 relationship.yaml 读取里程碑"""
    milestones = []
    
    config_file = CONFIG_DIR / 'relationship.yaml'
    if config_file.exists():
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
                manual = data.get('manual', {})
                milestones_raw = manual.get('milestones', [])
                
                print(f"📌 从 relationship.yaml 读取到 {len(milestones_raw)} 个原始里程碑")
                
                for ms in milestones_raw:
                    milestones.append({
                        'id': ms.get('event', 'milestone'),
                        'title': ms.get('event', '里程碑'),
                        'date': ms.get('date', ''),
                        'type': 'project',
                        'description': ms.get('impact', ''),
                        'cause': '',
                        'process': '',
                        'result': ms.get('impact', '')
                    })
        except Exception as e:
            print(f"读取 relationship.yaml 失败：{e}")
    
    print(f"📌 最终返回 {len(milestones)} 个里程碑")
    return milestones
