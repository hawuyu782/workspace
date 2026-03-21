"""
成长报告 API - 读取真实的归朴数据
"""
from flask import Blueprint, jsonify
import os
import json
from datetime import datetime, timedelta

growth_bp = Blueprint('growth', __name__)

# 归朴数据目录
GUIPU_DATA_DIR = os.getenv('GUIPU_DATA_DIR', '/归朴/return/shared-memory')

def read_growth_reports():
    """读取真实的成长报告数据"""
    reports_dir = os.path.join(GUIPU_DATA_DIR, 'growth-reports')
    reports = []
    
    # 读取 reports.json
    reports_json_path = os.path.join(reports_dir, 'reports.json')
    if os.path.exists(reports_json_path):
        try:
            with open(reports_json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                reports = data.get('reports', [])
        except Exception as e:
            print(f"读取 reports.json 失败：{e}")
    
    # 读取所有周报文件
    weekly_files = []
    for filename in os.listdir(reports_dir):
        if filename.startswith('weekly_') and filename.endswith('.md'):
            weekly_files.append(filename)
    
    return {
        'reports': reports,
        'weekly_files': sorted(weekly_files, reverse=True)
    }

def read_heartbeat_data(days=7):
    """读取心跳数据（模拟，因为 heartbeat 目录为空）"""
    # TODO: 等 heartbeat 系统产生数据后对接真实文件
    now = datetime.now()
    trend = []
    for i in range(days):
        date = now - timedelta(days=days-i-1)
        trend.append({
            'date': date.strftime('%Y-%m-%d'),
            'count': 20 + (i * 3) % 10,
            'intensity': 'normal'
        })
    return trend

def read_milestones():
    """读取里程碑数据（从成长报告中提取）"""
    milestones_dir = os.path.join(GUIPU_DATA_DIR, 'milestones')
    milestones = []
    
    # 读取里程碑文件
    if os.path.exists(milestones_dir):
        for filename in os.listdir(milestones_dir):
            if filename.endswith('.md'):
                filepath = os.path.join(milestones_dir, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                        # 解析 Markdown 文件
                        milestones.append({
                            'filename': filename,
                            'content': content
                        })
                except Exception as e:
                    print(f"读取里程碑文件失败：{e}")
    
    # 从成长报告中提取里程碑
    reports_data = read_growth_reports()
    for report in reports_data.get('reports', []):
        for ms in report.get('milestones', []):
            milestones.append(ms)
    
    return milestones

@growth_bp.route('/api/growth/reports', methods=['GET'])
def get_growth_reports():
    """获取成长报告列表"""
    try:
        data = read_growth_reports()
        return jsonify({
            'success': True,
            'data': data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@growth_bp.route('/api/growth/heartbeat', methods=['GET'])
def get_heartbeat():
    """获取心跳数据"""
    days = int(request.args.get('days', 7))
    try:
        data = read_heartbeat_data(days)
        return jsonify({
            'success': True,
            'data': data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@growth_bp.route('/api/growth/milestones', methods=['GET'])
def get_milestones():
    """获取里程碑列表"""
    try:
        data = read_milestones()
        return jsonify({
            'success': True,
            'data': data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
