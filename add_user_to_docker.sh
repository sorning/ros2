#!/bin/bash

# ==============================================
#       将当前用户添加到 Docker 用户组
# ==============================================

echo "=============================================="
echo "   将当前用户添加到 Docker 用户组"
echo "=============================================="

# 获取当前用户名
CURRENT_USER=$(whoami)
echo "当前用户: $CURRENT_USER"

# 检查是否已经在 docker 组中
if groups $CURRENT_USER | grep -q '\bdocker\b'; then
    echo "✅ 用户 $CURRENT_USER 已经在 docker 组中"
    echo "组列表: $(groups $CURRENT_USER)"
    exit 0
fi

# 检查 Docker 是否已安装
if ! command -v docker &> /dev/null; then
    echo "❌ Docker 未安装，请先安装 Docker"
    exit 1
fi

# 检查 Docker 服务是否运行
if ! sudo systemctl is-active docker &> /dev/null; then
    echo "⚠️  Docker 服务未运行，正在启动..."
    sudo systemctl start docker
    sudo systemctl enable docker
fi

# 添加用户到 docker 组
echo "🔧 正在将用户 $CURRENT_USER 添加到 docker 组..."
sudo usermod -aG docker $CURRENT_USER

if [ $? -eq 0 ]; then
    echo "✅ 用户添加成功！"
else
    echo "❌ 添加用户到 docker 组失败"
    exit 1
fi

# 提示用户需要重新登录
echo ""
echo "=============================================="
echo "⚠️  需要重新登录才能使更改生效"
echo "请选择以下方式之一："
echo "1. 注销后重新登录"
echo "2. 重启电脑"
echo "3. 执行: newgrp docker (临时生效)"
echo ""
echo "重新登录后，请运行: groups"
echo "检查输出中是否包含 'docker'"
echo "=============================================="

# 提供临时解决方案
read -p "是否立即执行 newgrp docker 临时生效？(y/n): " choice
if [ "$choice" = "y" ] || [ "$choice" = "Y" ]; then
    echo "执行 newgrp docker..."
    newgrp docker
    echo "临时组变更已生效"
    echo "当前组: $(groups)"
fi