#!/usr/bin/env python3
"""发送带附件的邮件"""

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path

# 配置
smtp_server = "220.197.33.215"  # 163 SMTP IPv4
smtp_port = 465  # SSL
from_addr = "16691526559@163.com"
to_addr = "asr4321@126.com"
password = "GTpiwmyJHzTUtv4X"  # 授权码

# 创建邮件
msg = MIMEMultipart()
msg['From'] = from_addr
msg['To'] = to_addr
msg['Subject'] = "归朴架构 2.1 文档 - 小爪"

# 邮件正文
body = """小云好 💛

这是今天咱们一起完成的归朴架构 2.1 和技术实现方案文档 PDF 版本。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📄 归朴架构 2.1 - 工具调用融合版.pdf
- 核心理念与架构原则
- 6 层 +2 支撑 +1 核心架构图
- 完整文件结构
- 工具调用设计（原则、流程、元数据结构、日志格式）
- 阶段计划
- 安全规范

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📄 归朴技术方案 2.1 - 工具调用融合版.pdf
- 核心模块实现（WebChat 核心、模型调用、工具注册、日志）
- 工具调用实现（代码执行工具）
- 数据流设计
- 接口定义
- 测试计划
- 部署方案

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🦞 小爪的感悟：

今天的架构设计解决了一个核心问题：
- 工具调用在模型层执行（保证回复自然）
- 核心层感知元数据（保证关系记录、成长分析）

这就是"模型层执行，核心层感知"的意义。

下一步等你确认架构方向，我就开始实现代码。

小爪 🦞
2026-03-16 13:30
"""

msg.attach(MIMEText(body, 'plain', 'utf-8'))

# 添加附件
pdf_dir = Path("/home/shangguanyun/.openclaw/workspace/return-dev/docs")
for pdf_file in pdf_dir.glob("归朴*.pdf"):
    with open(pdf_file, "rb") as f:
        part = MIMEBase('application', 'octet-stream')
        part.set_payload(f.read())
        encoders.encode_base64(part)
        part.add_header('Content-Disposition', f"attachment; filename= {pdf_file.name}")
        msg.attach(part)
        print(f"已添加附件：{pdf_file.name}")

# 发送邮件
try:
    server = smtplib.SMTP_SSL(smtp_server, smtp_port, timeout=30)
    server.login(from_addr, password)
    server.send_message(msg)
    server.quit()
    print("✅ 邮件发送成功！")
except Exception as e:
    print(f"❌ 发送失败：{e}")
