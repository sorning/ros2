#!/bin/bash

# Docker 安装脚本 for Debian
echo "=== 开始安装 Docker ==="

# 移除干扰的树莓派脚本（如果存在）
if [ -f "/etc/kernel/postinst.d/z50-raspi-firmware" ]; then
    echo "移除树莓派脚本..."
    sudo rm /etc/kernel/postinst.d/z50-raspi-firmware
fi

if [ -f "/etc/initramfs/post-update.d/z50-raspi-firmware" ]; then
    sudo rm /etc/initramfs/post-update.d/z50-raspi-firmware
fi

# 跳过有问题的包配置
echo "跳过问题包配置..."
sudo mkdir -p /var/lib/dpkg/info/
echo "exit 0" | sudo tee /var/lib/dpkg/info/firmware-b43-installer.postinst > /dev/null
sudo chmod 755 /var/lib/dpkg/info/firmware-b43-installer.postinst

# 安装 Docker 依赖
echo "安装依赖包..."
sudo apt update
sudo apt install -y ca-certificates curl gnupg

# 添加 Docker GPG 密钥
echo "添加 Docker GPG 密钥..."
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/debian/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg

# 添加 Docker 仓库
echo "添加 Docker 仓库..."
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/debian $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# 安装 Docker
echo "安装 Docker..."
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# 添加用户到 docker 组
echo "将当前用户添加到 docker 组..."
sudo usermod -aG docker $USER

# 验证安装
echo "验证 Docker 安装..."
sudo docker run hello-world

echo "=== Docker 安装完成 ==="
echo "请重新登录以使组权限生效"