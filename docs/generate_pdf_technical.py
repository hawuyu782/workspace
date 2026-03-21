#!/usr/bin/env python3
"""生成归朴技术方案文档 PDF"""

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm

try:
    pdfmetrics.registerFont(TTFont('SimSun', '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'))
    font_name = 'SimSun'
except:
    font_name = 'Helvetica'

def create_pdf(filename):
    doc = SimpleDocTemplate(filename, pagesize=A4,
                           rightMargin=2*cm, leftMargin=2*cm,
                           topMargin=2*cm, bottomMargin=2*cm)
    
    elements = []
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=22, textColor=colors.HexColor('#1a1a1a'), spaceAfter=30, alignment=1)
    subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'], fontSize=10, textColor=colors.HexColor('#666666'), spaceAfter=20)
    h1_style = ParagraphStyle('H1', parent=styles['Heading2'], fontSize=16, textColor=colors.HexColor('#0066ff'), spaceAfter=12, spaceBefore=20)
    normal_style = ParagraphStyle('Normal', parent=styles['Normal'], fontSize=11, textColor=colors.HexColor('#333333'), spaceAfter=8)
    code_style = ParagraphStyle('Code', parent=styles['Normal'], fontSize=9, textColor=colors.HexColor('#333333'), fontName='Courier', spaceAfter=10, leftIndent=10)
    
    # 标题
    elements.append(Paragraph("归朴 (Return) - 技术实现方案 2.1", title_style))
    elements.append(Paragraph("版本：2.1 - 工具调用融合版 | 日期：2026-03-16", subtitle_style))
    elements.append(Paragraph("参与者：小云 💛、小爪 🦞 | 状态：✅ 技术方案设计完成", subtitle_style))
    elements.append(Spacer(1, 0.5*cm))
    
    # 目录
    elements.append(Paragraph("📋 目录", h1_style))
    elements.append(Paragraph("1. 整体架构", normal_style))
    elements.append(Paragraph("2. 核心模块实现", normal_style))
    elements.append(Paragraph("3. 工具调用实现", normal_style))
    elements.append(Paragraph("4. 数据流设计", normal_style))
    elements.append(Paragraph("5. 接口定义", normal_style))
    elements.append(Paragraph("6. 测试计划", normal_style))
    elements.append(Paragraph("7. 部署方案", normal_style))
    
    # 整体架构
    elements.append(Paragraph("一、整体架构", h1_style))
    elements.append(Paragraph("<b>架构分层</b>：UI 层 → 通道层 → 关系引擎层（含心跳核心） → 记忆层 → 模型层 → 工具能力层", normal_style))
    elements.append(Spacer(1, 0.3*cm))
    
    elements.append(Paragraph("<b>核心设计原则</b>：", normal_style))
    data = [['原则', '说明'],
            ['模型层执行', '工具调用是模型原生 Function Calling'],
            ['核心层感知', '关系引擎层接收元数据，用于记录、分析'],
            ['元数据传递', '模型层返回 tool_call_meta + tool_result_meta'],
            ['工具注册化', '所有工具在 registry.py 统一注册']]
    table = Table(data, colWidths=[4*cm, 10*cm])
    table.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f5f5f5')),
                               ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                               ('FONTNAME', (0, 0), (-1, -1), font_name),
                               ('FONTSIZE', (0, 0), (-1, -1), 10),
                               ('TOPPADDING', (0, 0), (-1, -1), 8),
                               ('BOTTOMPADDING', (0, 0), (-1, -1), 8)]))
    elements.append(table)
    
    # 核心模块实现
    elements.append(Paragraph("二、核心模块实现", h1_style))
    
    elements.append(Paragraph("1. WebChat 核心（webchat_core.py）", normal_style))
    elements.append(Paragraph("<b>位置</b>: src/webchat_core.py", normal_style))
    elements.append(Paragraph("<b>职责</b>: 关系引擎层流程协调", normal_style))
    elements.append(Paragraph("<b>核心流程</b>:", normal_style))
    code_text = """def process_message(self, message, context):
    # 1. 触发心跳
    self.heartbeat.beat(force=False)
    
    # 2. 第一次调用模型
    reply, tool_call_meta, _ = call_minimax_with_tools(...)
    
    # 3. 如果需要工具，执行并再次调用
    if tool_call_meta:
        tool_result = execute_tool(tool_call_meta)
        reply = call_minimax_with_tools(..., tool_result, tool_call_meta)
        self._log_tool_call(...)
        self._update_relationship(tool_result)
    
    # 4. 记录对话
    self.conversation.add_message(message, reply)
    return {"reply": reply, "tool_call": tool_call_meta}"""
    elements.append(Paragraph(code_text.replace('\n', '<br/>'), code_style))
    
    elements.append(Paragraph("2. 模型调用（model/caller.py）", normal_style))
    elements.append(Paragraph("<b>位置</b>: src/model/caller.py", normal_style))
    elements.append(Paragraph("<b>职责</b>: MiniMax Function Calling 调用", normal_style))
    
    elements.append(Paragraph("3. 工具注册中心（tools/registry.py）", normal_style))
    elements.append(Paragraph("<b>职责</b>: 工具注册、Schema 生成、工具执行", normal_style))
    
    elements.append(Paragraph("4. 工具调用日志（memory/tool_logger.py）", normal_style))
    elements.append(Paragraph("<b>职责</b>: 记录工具调用到共同记忆", normal_style))
    
    # 工具调用实现
    elements.append(Paragraph("三、工具调用实现", h1_style))
    elements.append(Paragraph("<b>代码执行工具</b>（tools/execute_code.py）", normal_style))
    elements.append(Paragraph("执行 Python 代码或 Shell 命令，返回结果字典：", normal_style))
    elements.append(Paragraph("{'success': bool, 'output': str, 'error': str, 'execution_time': float, 'type': 'python'|'shell'}", code_style))
    
    # 数据流设计
    elements.append(Paragraph("四、数据流设计", h1_style))
    flow_text = """用户消息 → 通道层 → 关系引擎层（触发心跳）→ 模型层（Function Calling）
                                              ↓
                                        工具能力层（执行）
                                              ↓
关系引擎层（感知元数据→记录→更新关系）← 模型层（返回元数据）
                                              ↓
                                          回复用户"""
    elements.append(Paragraph(flow_text.replace('\n', '<br/>'), normal_style))
    
    # 接口定义
    elements.append(Paragraph("五、接口定义", h1_style))
    elements.append(Paragraph("<b>WebChat 核心接口</b>：", normal_style))
    elements.append(Paragraph("输入：{'message': str, 'context': List[Dict]}", code_style))
    elements.append(Paragraph("输出：{'reply': str, 'tool_call': Dict|None}", code_style))
    
    # 测试计划
    elements.append(Paragraph("六、测试计划", h1_style))
    data = [['测试场景', '流程', '预期结果'],
            ['自然对话', '用户："你好" → 回复', '无工具调用，回复自然'],
            ['工具调用', '用户："执行：echo Hello" → 回复', '工具执行成功，回复基于结果'],
            ['工具失败', '用户："执行：invalid_cmd" → 回复', '工具失败，回复说明情况'],
            ['连续对话', '多轮对话 + 工具调用', '上下文正确，工具调用准确']]
    table2 = Table(data, colWidths=[3*cm, 5*cm, 6*cm])
    table2.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f5f5f5')),
                                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                                ('FONTNAME', (0, 0), (-1, -1), font_name),
                                ('FONTSIZE', (0, 0), (-1, -1), 10),
                                ('TOPPADDING', (0, 0), (-1, -1), 8),
                                ('BOTTOMPADDING', (0, 0), (-1, -1), 8)]))
    elements.append(table2)
    
    # 部署方案
    elements.append(Paragraph("七、部署方案", h1_style))
    elements.append(Paragraph("<b>开发环境（小爪服务器）</b>：", normal_style))
    elements.append(Paragraph("位置：/home/shangguanyun/.openclaw/workspace/return-dev/", code_style))
    elements.append(Paragraph("启动：python3 src/main.py", code_style))
    elements.append(Spacer(1, 0.3*cm))
    elements.append(Paragraph("<b>生产环境（飞爪服务器）</b>：", normal_style))
    elements.append(Paragraph("位置：/归朴/return/", code_style))
    elements.append(Paragraph("部署：git clone + pip install -r requirements.txt", code_style))
    elements.append(Paragraph("启动：sudo systemctl start guipu", code_style))
    
    # 页脚
    elements.append(Spacer(1, 2*cm))
    elements.append(Paragraph("记录者：小爪 🦞", subtitle_style))
    elements.append(Paragraph("时间：2026-03-16 12:44", subtitle_style))
    elements.append(Paragraph("状态：✅ 技术方案设计完成", subtitle_style))
    
    doc.build(elements)
    print(f"PDF 已生成：{filename}")

if __name__ == '__main__':
    create_pdf('/home/shangguanyun/.openclaw/workspace/return-dev/docs/归朴技术方案 2.1.pdf')
