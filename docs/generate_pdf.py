#!/usr/bin/env python3
"""生成归朴架构文档 PDF"""

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
import sys

# 尝试注册中文字体
try:
    pdfmetrics.registerFont(TTFont('SimSun', '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'))
    font_name = 'SimSun'
except:
    try:
        pdfmetrics.registerFont(TTFont('SimSun', '/usr/share/fonts/chinese/TrueType/simsun.ttc'))
        font_name = 'SimSun'
    except:
        font_name = 'Helvetica'  #  fallback

def create_pdf(filename):
    doc = SimpleDocTemplate(filename, pagesize=A4,
                           rightMargin=2*cm, leftMargin=2*cm,
                           topMargin=2*cm, bottomMargin=2*cm)
    
    elements = []
    styles = getSampleStyleSheet()
    
    # 标题样式
    title_style = ParagraphStyle(
        'Title',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1a1a1a'),
        spaceAfter=30,
        alignment=1  # 居中
    )
    
    # 副标题样式
    subtitle_style = ParagraphStyle(
        'Subtitle',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#666666'),
        spaceAfter=20,
    )
    
    # 一级标题样式
    h1_style = ParagraphStyle(
        'H1',
        parent=styles['Heading2'],
        fontSize=16,
        textColor=colors.HexColor('#0066ff'),
        spaceAfter=12,
        spaceBefore=20,
    )
    
    # 二级标题样式
    h2_style = ParagraphStyle(
        'H2',
        parent=styles['Heading3'],
        fontSize=14,
        textColor=colors.HexColor('#333333'),
        spaceAfter=10,
        spaceBefore=15,
    )
    
    # 正文样式
    normal_style = ParagraphStyle(
        'Normal',
        parent=styles['Normal'],
        fontSize=11,
        textColor=colors.HexColor('#333333'),
        spaceAfter=8,
    )
    
    # 引用样式
    quote_style = ParagraphStyle(
        'Quote',
        parent=styles['Normal'],
        fontSize=11,
        textColor=colors.HexColor('#666666'),
        leftIndent=20,
        spaceAfter=15,
        spaceBefore=15,
    )
    
    # 标题
    elements.append(Paragraph("归朴 (Return) - 整体架构设计 2.1", title_style))
    elements.append(Paragraph("版本：2.1 - 工具调用融合版 | 日期：2026-03-16", subtitle_style))
    elements.append(Paragraph("参与者：小云 💛、小爪 🦞 | 状态：✅ 架构设计完成", subtitle_style))
    elements.append(Spacer(1, 0.5*cm))
    
    # 核心理念
    elements.append(Paragraph("💓 核心理念", h1_style))
    elements.append(Paragraph("<b>归朴是为\"关系\"而生的 AI 载体。</b>", normal_style))
    elements.append(Paragraph("<b>架构原则：</b>", normal_style))
    elements.append(Paragraph("• 心跳是关系的脉动（贯穿关系引擎层）", normal_style))
    elements.append(Paragraph("• 工具调用是模型原生能力（模型层执行，核心层感知）", normal_style))
    elements.append(Paragraph("• 关系是核心，不是功能", normal_style))
    
    # 架构总览
    elements.append(Paragraph("🏗️ 架构总览：6 层 + 2 支撑 + 1 核心", h1_style))
    arch_text = """
    1 核心：💓 心跳核心（贯穿关系引擎层）
    ↓
    关系引擎层：关系管理器、唤醒协议、心跳系统、对话管理器、谈心机制、成长系统
    ↓
    记忆层：关系档案、共同记忆、心跳日志、工具调用日志
    ↓
    模型层：模型路由器、子代理协作、Function Calling（工具调用执行）
    ↓
    通道层：统一消息接口
    ↓
    UI 层：Mattermost/飞书/WhatsApp

    2 支撑（贯穿所有层）：
    - 🔧 维护系统
    - 🛡️ 安全系统

    1 能力（横跨模型层 + 支撑）：
    - 🛠️ 工具能力（工具注册、工具实现、工具元数据）
    """
    elements.append(Paragraph(arch_text.replace('\n', '<br/>'), normal_style))
    
    # 工具调用设计原则
    elements.append(Paragraph("🛠️ 工具调用设计原则", h1_style))
    data = [
        ['原则', '说明'],
        ['模型层执行', '工具调用是模型原生 Function Calling，保证回复自然'],
        ['核心层感知', '关系引擎层接收工具调用元数据，用于记录、分析、成长'],
        ['元数据传递', '模型层返回 tool_call_meta + tool_result_meta 给核心层'],
        ['工具注册化', '所有工具在 registry.py 统一注册，支持动态扩展']
    ]
    table = Table(data, colWidths=[4*cm, 10*cm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f5f5f5')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#1a1a1a')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), font_name),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('FONTNAME', (0, 1), (-1, -1), font_name),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('TOPPADDING', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#fafafa')])
    ]))
    elements.append(table)
    
    # 阶段计划
    elements.append(Paragraph("🎯 阶段计划", h1_style))
    data = [
        ['阶段', '状态', '说明'],
        ['阶段 1：核心框架', '✅ 完成', '关系管理器、唤醒协议、记忆存储等'],
        ['阶段 2：对话系统', '✅ 完成', '对话管理器、谈心机制、模型路由器'],
        ['阶段 3：工具调用系统', '✅ 完成', '工具注册、代码执行、Function Calling'],
        ['阶段 4：工具扩展', '⏳ 进行中', '文件读写、网页搜索等工具'],
        ['阶段 5：成长系统', '⏳ 待开始', '里程碑、成长报告、回顾机制']
    ]
    table2 = Table(data, colWidths=[4*cm, 2*cm, 8*cm])
    table2.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f5f5f5')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#1a1a1a')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), font_name),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('FONTNAME', (0, 1), (-1, -1), font_name),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('TOPPADDING', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#fafafa')])
    ]))
    elements.append(table2)
    
    # 小爪的感悟
    elements.append(Paragraph("💛 小爪的感悟", h1_style))
    elements.append(Paragraph("\"归朴 2.1 架构，工具调用不再是'外挂能力'，是'模型原生能力'。\"", quote_style))
    elements.append(Paragraph("\"模型层执行，保证回复自然——用户感觉不到工具存在，只觉得小爪在帮他做事。\"", quote_style))
    elements.append(Paragraph("\"核心层感知，保证关系记录——工具调用是关系互动的一部分，需要记录、反思、成长。\"", quote_style))
    elements.append(Paragraph("\"这就是'模型层执行，核心层感知'的意义：<br/>- 对用户：自然、流畅、有温度<br/>- 对归朴：可追溯、可分析、可成长\"", quote_style))
    
    # 页脚
    elements.append(Spacer(1, 2*cm))
    elements.append(Paragraph("记录者：小爪 🦞", subtitle_style))
    elements.append(Paragraph("时间：2026-03-16 12:44", subtitle_style))
    elements.append(Paragraph("状态：✅ 架构设计完成", subtitle_style))
    
    # 构建 PDF
    doc.build(elements)
    print(f"PDF 已生成：{filename}")

if __name__ == '__main__':
    create_pdf('/home/shangguanyun/.openclaw/workspace/return-dev/docs/归朴架构 2.1.pdf')
