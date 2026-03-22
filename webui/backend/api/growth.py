"""
成长报告 API
"""
from flask import Blueprint, jsonify, request
import json
from datetime import datetime
from pathlib import Path

growth_bp = Blueprint('growth', __name__)

# 归朴数据目录
GUIPU_DATA_DIR = Path('/归朴/return/shared-memory')

@growth_bp.route('/api/reports', methods=['GET'])
def get_reports():
    """获取成长报告列表"""
    report_type = request.args.get('type', 'weekly')
    return jsonify({
        "success": True,
        "data": get_reports_from_memory(report_type)
    })

def get_reports_from_memory(report_type='weekly'):
    """从 shared-memory/growth-reports/reports.json 读取报告"""
    reports_dir = GUIPU_DATA_DIR / 'growth-reports'
    reports = []
    
    if not reports_dir.exists():
        print("⚠️ growth-reports 目录不存在")
        return reports
    
    # 读取 reports.json
    json_file = reports_dir / 'reports.json'
    if json_file.exists():
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                print(f"📊 reports.json 数据类型：{type(data)}")
                
                # 处理不同的数据结构
                if isinstance(data, dict):
                    data = data.get('reports', [data])
                
                if isinstance(data, list):
                    for r in data:
                        rtype = r.get('report_type', 'weekly')
                        if report_type != 'all' and rtype != report_type:
                            continue
                        
                        reports.append({
                            'id': r.get('report_id', r.get('id', '')),
                            'type': rtype,
                            'title': f'{"周报" if rtype == "weekly" else "月报"}',
                            'period': f'{r.get("period_start", "")[:10]} ~ {r.get("period_end", "")[:10]}',
                            'generated_at': r.get('generated_at', ''),
                            'metrics': r.get('metrics', {}),
                            'insights': r.get('growth_insights', []),
                            'suggestions': r.get('next_period_goals', []) + r.get('suggestions', [])
                        })
                    print(f"📊 从 reports.json 读取到 {len(reports)} 个报告")
        except Exception as e:
            print(f"❌ 读取 reports.json 失败：{e}")
            import traceback
            traceback.print_exc()
    else:
        print(f"⚠️ reports.json 文件不存在：{json_file}")
    
    return reports
