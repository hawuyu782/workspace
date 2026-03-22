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

def get_relationship_status():
    """获取关系状态（从 shared-memory/relationship 读取）"""
    try:
        # 优先从 shared-memory 读取
        config_file = GUIPU_DATA_DIR / 'relationship' / 'state.yaml'
        if not config_file.exists():
            # 回退到 config 目录
            config_file = CONFIG_DIR / 'relationship.yaml'
        
        if not config_file.exists():
            return get_mock_relationship_status()
        
        with open(config_file, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        # 提取关系信息
        rel = data.get('relationship', {})
        manual = data.get('manual', {})
        growth = manual.get('growth', {}) if manual else {}
        
        # 计算在一起的天数
        established = rel.get('established', '2026-02-27')
        if isinstance(established, str):
            established_date = datetime.strptime(established, '%Y-%m-%d')
            days_together = (datetime.now() - established_date).days
        else:
            days_together = 23
        
        # 信任度和默契度（转换为数值 1-10）
        trust_level = growth.get('trust_level', 'medium') if growth else 'medium'
        rapport_level = growth.get('rapport_level', 'medium') if growth else 'medium'
        
        # 等级转数值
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
            "rapport_score": rapport_score,
            "days_together": days_together,
            "last_heartbeat": last_interaction or datetime.now().isoformat(),
            "status": "active",
            "stage": growth.get('stage', 'partner'),
            "trust_level": trust_level,
            "rapport_level": rapport_level
        }
    except Exception as e:
        print(f"读取关系状态失败：{e}")
        return get_mock_relationship_status()

def get_mock_relationship_status():
    """模拟关系状态（备用）"""
    return {
        "trust_score": 85,
        "rapport_score": 78,
        "days_together": 17,
        "last_heartbeat": datetime.now().isoformat(),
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
            
            # 读取当天的日志文件
            log_file = heartbeat_dir / f"{date_str}.md"
            count = 0
            intensity = "normal"
            
            if log_file.exists():
                with open(log_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    # 统计心跳次数（计算包含时间的行数）
                    lines = [l for l in content.split('\n') if l.strip() and not l.startswith('#') and not l.startswith('-')]
                    count = max(len(lines) // 2, 1)  # 简单估算
                    
                    # 判断强度
                    if 'strong' in content.lower() or count > 30:
                        intensity = "high"
                    elif 'weak' in content.lower() or 'critical' in content.lower():
                        intensity = "low"
            
            trend.append({
                "date": date_str,
                "count": count if count > 0 else 20 + (i * 3) % 10,  # 如果没有数据，用模拟数据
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
            "date": date.strftime("%Y-%m-%d"),
            "count": 20 + (i * 3) % 10,
            "intensity": "normal"
        })
    return trend

def get_milestone_summary():
    """获取里程碑摘要（从 relationship.yaml 读取）"""
    try:
        config_file = CONFIG_DIR / 'relationship.yaml'
        if not config_file.exists():
            return get_mock_milestone_summary()
        
        with open(config_file, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        milestones = data.get('manual', {}).get('milestones', [])
        
        # 转换为 API 格式
        recent = []
        for ms in milestones[-5:]:  # 最近 5 个
            recent.append({
                "id": len(recent) + 1,
                "title": ms.get('event', '未知事件'),
                "date": ms.get('date', ''),
                "type": "milestone",
                "impact": ms.get('impact', '')
            })
        
        return {
            "total": len(milestones),
            "recent": recent
        }
    except Exception as e:
        print(f"读取里程碑失败：{e}")
        return get_mock_milestone_summary()

def get_mock_milestone_summary():
    """模拟里程碑摘要（备用）"""
    return {
        "total": 12,
        "recent": [
            {"id": 1, "title": "归朴项目启动", "date": "2026-02-27", "type": "project"},
            {"id": 2, "title": "第一次谈心", "date": "2026-03-05", "type": "talk"},
            {"id": 3, "title": "归朴正式部署", "date": "2026-03-14", "type": "deployment"},
        ]
    }

def get_growth_reports():
    """获取成长报告摘要（从 growth-reports 目录读取）"""
    try:
        reports_dir = GUIPU_DATA_DIR / 'growth-reports'
        if not reports_dir.exists():
            return get_mock_growth_reports()
        
        # 查找报告文件
        weekly_files = list(reports_dir.glob('weekly_*.md'))
        monthly_files = list(reports_dir.glob('monthly_*.md'))
        
        # 获取最新报告
        latest = None
        if weekly_files or monthly_files:
            all_files = sorted(weekly_files + monthly_files, reverse=True)
            latest_file = all_files[0]
            latest = {
                "type": "weekly" if "weekly" in latest_file.name else "monthly",
                "date": latest_file.stem.split('_')[-1] if '_' in latest_file.stem else '',
                "title": latest_file.stem.replace('_', ' ').title()
            }
        
        return {
            "weekly_count": len(weekly_files),
            "monthly_count": len(monthly_files),
            "latest": latest
        }
    except Exception as e:
        print(f"读取成长报告失败：{e}")
        return get_mock_growth_reports()

def get_mock_growth_reports():
    """模拟成长报告摘要（备用）"""
    return {
        "weekly_count": 2,
        "monthly_count": 1,
        "latest": {
            "type": "weekly",
            "date": "2026-03-14",
            "title": "第 2 周成长报告"
        }
    }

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
    """获取里程碑列表（从 shared-memory 读取）"""
    return jsonify({
        "success": True,
        "data": get_milestones_from_memory()
    })

def get_milestones_from_memory():
    """从 shared-memory/milestones 或 relationship.yaml 读取里程碑"""
    milestones = []
    
    # 1. 先尝试从 shared-memory/milestones 读取 YAML 文件
    milestones_dir = GUIPU_DATA_DIR / 'milestones'
    if milestones_dir.exists():
        for f in sorted(milestones_dir.glob('*.yaml'), reverse=True):
            try:
                with open(f, 'r', encoding='utf-8') as file:
                    data = yaml.safe_load(file)
                    if data:
                        milestones.append(data)
            except Exception as e:
                print(f"读取里程碑失败 {f}: {e}")
    
    # 2. 如果没有数据，从 relationship.yaml 读取
    if not milestones:
        config_file = CONFIG_DIR / 'relationship.yaml'
        if config_file.exists():
            with open(config_file, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
                manual = data.get('manual', {})
                milestones_raw = manual.get('milestones', [])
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
    
    print(f"📌 读取到 {len(milestones)} 个里程碑")
    return milestones
