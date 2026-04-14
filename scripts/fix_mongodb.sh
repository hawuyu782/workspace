#!/bin/bash
# MongoDB修复脚本
# 修复MongoDB服务启动失败问题

echo "=== MongoDB修复脚本 ==="
echo "开始时间: $(date)"

# 1. 检查MongoDB配置文件
echo "1. 检查MongoDB配置文件..."
if [ -f /etc/mongod.conf ]; then
    echo "配置文件存在: /etc/mongod.conf"
    ls -la /etc/mongod.conf
else
    echo "警告: MongoDB配置文件不存在"
fi

# 2. 检查数据目录权限
echo "2. 检查数据目录权限..."
if [ -d /var/lib/mongo ]; then
    echo "数据目录: /var/lib/mongo"
    ls -la /var/lib/mongo/
else
    echo "警告: 数据目录不存在"
fi

# 3. 检查日志目录权限
echo "3. 检查日志目录权限..."
if [ -d /var/log/mongodb ]; then
    echo "日志目录: /var/log/mongodb"
    ls -la /var/log/mongodb/
else
    echo "警告: 日志目录不存在"
fi

# 4. 尝试启动MongoDB（非sudo方式）
echo "4. 尝试启动MongoDB..."
echo "注意: 由于权限限制，这里只显示启动命令"
echo "如果需要启动，请手动执行: sudo systemctl start mongod"
echo "检查状态: sudo systemctl status mongod"
echo "查看日志: sudo journalctl -u mongod -n 20"

# 5. 检查端口占用
echo "5. 检查27017端口占用..."
netstat -tlnp | grep 27017 || echo "27017端口未监听"

# 6. 检查MongoDB进程
echo "6. 检查MongoDB进程..."
ps aux | grep mongod | grep -v grep || echo "MongoDB进程未运行"

echo "=== 修复建议 ==="
echo "1. 如果MongoDB不是必需服务，可以暂时不修复"
echo "2. 如果需要修复，请检查:"
echo "   - 配置文件权限: sudo chown mongod:mongod /etc/mongod.conf"
echo "   - 数据目录权限: sudo chown -R mongod:mongod /var/lib/mongo"
echo "   - 日志目录权限: sudo chown -R mongod:mongod /var/log/mongodb"
echo "3. 启动服务: sudo systemctl start mongod"
echo "4. 设置开机自启: sudo systemctl enable mongod"

echo "脚本执行完成: $(date)"