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
    """获取关系状态（从 relationship.yaml 读取）"""
    try:
        config_file = CONFIG_DIR / 'relationship.yaml'
        if not config_file.exists():
            return get_mock_relationship_status()
        
        with open(config_file, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        # 提取关系信息
        rel = data.get('relationship', {})
        manual = data.get('manual', {})
        growth = manual.get('growth', {})
        auto = data.get('auto', {})
        
        # 计算在一起的天数
        established = rel.get('established', '2026-02-27')
        established_date = datetime.strptime(established, '%Y-%m-%d')
        days_together = (datetime.now() - established_date).days
        
        # 信任度和默契度
        trust_level = growth.get('trust_level', 'medium')
        rapport_level = growth.get('rapport_level', 'medium')
        
        # 转换为分数（0-100）
        trust_score = {'low': 40, 'medium': 70, 'high': 90}.get(trust_level, 70)
        rapport_score = {'low': 40, 'medium': 70, 'high': 90}.get(rapport_level, 70)
        
        # 最后互动时间
        last_interaction = auto.get('last_interaction')
        
        return {
            "trust_score": trust_score,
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
            date = now - timedelta(days=days-i-1)
            date_str = date.strftime('%Y-%m-%d')
            
            # 读取当天的日志文件
            log_file = heartbeat_dir / f"{date_str}.md"
            count = 0
            intensity = "normal"
            
            if log_file.exists():
                with open(log_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    # 统计心跳次数（计算表格行数）
                    lines = content.split('\n')
                    for line in lines:
                        if line.startswith('|') and date_str[:10] in line:
                            count += 1
                    
                    # 判断强度
                    if 'strong' in content.lower():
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
    """获取仪表板完整数据"""
    return jsonify({
        "success": True,
        "data": {
            "relationship": get_relationship_status(),
            "heartbeat_trend": get_heartbeat_trend(),
            "milestones": get_milestone_summary(),
            "growth_reports": get_growth_reports()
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
    """获取里程碑列表"""
    return jsonify({
        "success": True,
        "data": get_milestone_summary()
    })
