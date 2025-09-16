#!/bin/bash

# Git 自动安装和配置脚本
# 适用于 Debian/Ubuntu 系统

set -e  # 遇到错误立即退出

echo "🚀 开始安装和配置 Git..."

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查是否以 root 运行
check_root() {
    if [[ $EUID -eq 0 ]]; then
        log_warning "不建议以 root 用户运行此脚本"
        read -p "是否继续? (y/N): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
}

# 安装 Git
install_git() {
    log_info "更新软件包列表..."
    sudo apt update

    log_info "安装 Git..."
    if sudo apt install -y git; then
        log_success "Git 安装成功"
    else
        log_error "Git 安装失败"
        exit 1
    fi

    # 可选：安装 Git 图形界面工具
    log_info "安装 Git 图形界面工具..."
    sudo apt install -y git-gui gitk tig
}

# 配置 Git
configure_git() {
    local username
    local email
    local editor

    log_info "开始配置 Git..."

    # 获取用户信息
    echo
    log_info "请输入 Git 配置信息（直接回车使用默认值）"

    read -p "请输入用户名 (默认: $(whoami)): " username
    username=${username:-$(whoami)}

    read -p "请输入邮箱地址 (默认: $(whoami)@$(hostname)): " email
    email=${email:-$(whoami)@$(hostname)}

    read -p "请输入默认编辑器 (默认: nano): " editor
    editor=${editor:-nano}

    # 设置 Git 配置
    git config --global user.name "$username"
    git config --global user.email "$email"
    git config --global core.editor "$editor"

    # 设置其他推荐配置
    git config --global init.defaultBranch main
    git config --global pull.rebase false
    git config --global color.ui auto
    git config --global core.autocrlf input
    git config --global push.default simple
    git config --global alias.co checkout
    git config --global alias.br branch
    git config --global alias.ci commit
    git config --global alias.st status
    git config --global alias.unstage 'reset HEAD --'
    git config --global alias.last 'log -1 HEAD'

    log_success "Git 配置完成"
}

# 安装 Git LFS（可选）
install_git_lfs() {
    read -p "是否安装 Git LFS (大文件支持)? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        log_info "安装 Git LFS..."
        
        # 尝试从包管理器安装
        if sudo apt install -y git-lfs 2>/dev/null; then
            git lfs install
            log_success "Git LFS 安装成功"
        else
            log_warning "无法通过 apt 安装 Git LFS，尝试其他方法..."
            
            # 从官方源安装
            curl -s https://packagecloud.io/install/repositories/github/git-lfs/script.deb.sh | sudo bash
            if sudo apt install -y git-lfs; then
                git lfs install
                log_success "Git LFS 安装成功"
            else
                log_error "Git LFS 安装失败"
            fi
        fi
    fi
}

# 生成 SSH 密钥（可选）
generate_ssh_key() {
    read -p "是否生成 SSH 密钥? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        log_info "生成 SSH 密钥..."
        
        read -p "请输入密钥类型 (默认: ed25519): " key_type
        key_type=${key_type:-ed25519}
        
        read -p "请输入密钥保存路径 (默认: ~/.ssh/id_$key_type): " key_path
        key_path=${key_path:-~/.ssh/id_$key_type}
        
        read -p "请输入密钥注释 (默认: $(whoami)@$(hostname)): " key_comment
        key_comment=${key_comment:-$(whoami)@$(hostname)}
        
        ssh-keygen -t "$key_type" -f "$key_path" -C "$key_comment"
        
        log_success "SSH 密钥生成完成"
        echo -e "${GREEN}公钥内容:${NC}"
        cat "${key_path}.pub"
        echo
        log_info "请将公钥添加到您的 Git 托管服务（GitHub、GitLab 等）"
    fi
}

# 验证安装
verify_installation() {
    log_info "验证安装..."
    
    echo -e "${GREEN}Git 版本:${NC}"
    git --version
    
    echo -e "\n${GREEN}Git 配置:${NC}"
    git config --global --list
    
    echo -e "\n${GREEN}Git 状态:${NC}"
    if command -v git &> /dev/null; then
        log_success "Git 安装和配置成功完成！"
    else
        log_error "Git 安装失败"
        exit 1
    fi
}

# 显示使用说明
show_usage() {
    echo -e "${GREEN}Git 安装和配置脚本${NC}"
    echo "用法: $0 [选项]"
    echo
    echo "选项:"
    echo "  -a, --auto    自动模式（使用默认配置）"
    echo "  -h, --help    显示帮助信息"
    echo
    echo "功能包括:"
    echo "  - 安装 Git"
    echo "  - 配置用户信息"
    echo "  - 安装 Git LFS（可选）"
    echo "  - 生成 SSH 密钥（可选）"
    echo "  - 设置常用别名"
}

# 主函数
main() {
    # 解析参数
    if [[ "$1" == "-h" || "$1" == "--help" ]]; then
        show_usage
        exit 0
    fi

    AUTO_MODE=false
    if [[ "$1" == "-a" || "$1" == "--auto" ]]; then
        AUTO_MODE=true
    fi

    echo -e "${GREEN}=================================${NC}"
    echo -e "${GREEN}    Git 自动安装和配置脚本       ${NC}"
    echo -e "${GREEN}=================================${NC}"
    echo

    # 检查系统
    if ! command -v apt &> /dev/null; then
        log_error "此脚本仅适用于 Debian/Ubuntu 系统"
        exit 1
    fi

    check_root

    # 安装 Git
    if ! command -v git &> /dev/null; then
        install_git
    else
        log_info "Git 已安装，版本: $(git --version)"
    fi

    # 配置 Git
    configure_git

    # 可选功能
    if [[ "$AUTO_MODE" == false ]]; then
        install_git_lfs
        generate_ssh_key
    fi

    # 验证
    verify_installation

    echo
    echo -e "${GREEN}✅ 所有操作已完成！${NC}"
    echo -e "${YELLOW}下一步建议:${NC}"
    echo "1. 测试 Git: git --version"
    echo "2. 查看配置: git config --list"
    echo "3. 创建测试仓库: mkdir test && cd test && git init"
    echo "4. 如果生成了 SSH 密钥，请添加到您的 Git 服务"
}

# 运行主函数
main "$@"