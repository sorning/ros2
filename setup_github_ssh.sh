#!/bin/bash
set -e

# ===== 配置参数 =====
EMAIL="your_email@example.com"   # 换成你 GitHub 的邮箱
KEY_NAME="markdebian"
KEY_PATH="$HOME/.ssh/$KEY_NAME"
PUB_KEY_PATH="$KEY_PATH.pub"
SSH_CONFIG="$HOME/.ssh/config"
KNOWN_HOSTS="$HOME/.ssh/known_hosts"

echo "==== GitHub SSH 配置脚本 ===="

# 1. 生成 SSH key
if [ -f "$KEY_PATH" ]; then
    echo "[INFO] 已存在 SSH key: $KEY_PATH"
else
    echo "[INFO] 生成新的 SSH key..."
    ssh-keygen -t ed25519 -C "$EMAIL" -f "$KEY_PATH" -N ""
    echo "[OK] SSH key 已生成: $KEY_PATH"
fi

# 2. 启动 ssh-agent 并添加 key
echo "[INFO] 启动 ssh-agent..."
eval "$(ssh-agent -s)" > /dev/null
ssh-add "$KEY_PATH"
echo "[OK] 已添加 SSH key 到 ssh-agent"

# 3. 配置 SSH config
if ! grep -q "Host github.com" "$SSH_CONFIG" 2>/dev/null; then
    echo "[INFO] 写入 ~/.ssh/config ..."
    cat >> "$SSH_CONFIG" <<EOF

Host github.com
    HostName github.com
    User git
    IdentityFile $KEY_PATH
EOF
    echo "[OK] 已写入 ~/.ssh/config"
else
    echo "[INFO] ~/.ssh/config 已存在 GitHub 配置"
fi

# 4. 确保 known_hosts 里有 GitHub
echo "[INFO] 添加 github.com 到 known_hosts ..."
mkdir -p ~/.ssh
ssh-keyscan -t ed25519 github.com >> "$KNOWN_HOSTS" 2>/dev/null
sort -u "$KNOWN_HOSTS" -o "$KNOWN_HOSTS"
echo "[OK] 已写入 github.com 指纹到 $KNOWN_HOSTS"

# 5. 提示上传公钥
echo "==== 请将以下公钥复制到 GitHub ===="
echo
cat "$PUB_KEY_PATH"
echo
echo "操作路径： GitHub → Settings → SSH and GPG keys → New SSH key"
echo

# 6. 测试连接
echo "[INFO] 正在测试 SSH 连接 GitHub..."
ssh -T git@github.com || true
