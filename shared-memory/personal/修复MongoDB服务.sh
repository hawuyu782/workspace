#!/bin/bash
# MongoDB服务修复脚本
# 创建时间: 2026-04-14
# 创建者: 炁 (归朴AI)

echo "=== MongoDB服务修复脚本 ==="
echo "开始时间: $(date)"

# 1. 检查当前状态
echo -e "\n1. 检查MongoDB服务状态..."
systemctl status mongod --no-pager

# 2. 修复日志文件权限
echo -e "\n2. 修复日志文件权限..."
sudo chown -R mongod:mongod /var/log/mongodb/
echo "权限修复完成"

# 3. 检查数据目录
echo -e "\n3. 检查数据目录..."
if [ ! -d "/var/lib/mongo" ]; then
    echo "数据目录不存在，创建中..."
    sudo mkdir -p /var/lib/mongo
    sudo chown -R mongod:mongod /var/lib/mongo
else
    echo "数据目录已存在: /var/lib/mongo"
    ls -la /var/lib/mongo/
fi

# 4. 尝试启动服务
echo -e "\n4. 尝试启动MongoDB服务..."
sudo systemctl start mongod
sleep 3

# 5. 检查启动结果
echo -e "\n5. 检查启动结果..."
systemctl status mongod --no-pager

# 6. 查看日志
echo -e "\n6. 查看最新日志..."
journalctl -u mongod -n 10 --no-pager

# 7. 如果启动失败，尝试手动启动
if ! systemctl is-active --quiet mongod; then
    echo -e "\n7. 服务启动失败，尝试手动启动..."
    echo "手动启动命令: sudo -u mongod mongod --config /etc/mongod.conf --fork"
    echo "注意：需要手动执行此命令"
fi

echo -e "\n=== 修复完成 ==="
echo "结束时间: $(date)"
echo "请检查上面的输出，确认MongoDB服务状态。"