#!/bin/bash
# 归朴心跳服务部署脚本

echo "🦞 开始部署归朴心跳服务..."

# 1. 确保日志目录存在
mkdir -p /归朴/return/logs

# 2. 确保 shared-memory 目录存在
mkdir -p /归朴/return/shared-memory/heartbeat
mkdir -p /归朴/return/shared-memory/milestones
mkdir -p /归朴/return/shared-memory/relationship

# 3. 测试心跳脚本
echo "📝 测试心跳脚本..."
python3 /归朴/return/scripts/heartbeat_task.py

if [ $? -eq 0 ]; then
    echo "✅ 心跳脚本测试成功"
else
    echo "❌ 心跳脚本测试失败"
    exit 1
fi

# 4. 配置 cron 定时任务
echo "⏰ 配置 cron 定时任务..."
crontab /归朴/return/scripts/guipu-crontab.txt

if [ $? -eq 0 ]; then
    echo "✅ cron 定时任务配置成功"
else
    echo "❌ cron 定时任务配置失败"
    exit 1
fi

# 5. 验证 cron 任务
echo "📋 当前 cron 任务列表:"
crontab -l

echo ""
echo "🎉 心跳服务部署完成！"
echo "💓 心跳将每小时跳动一次"
echo "📝 日志位置：/归朴/return/logs/heartbeat.log"
echo "📊 心跳日志：/归朴/return/shared-memory/heartbeat/YYYY-MM-DD.md"
