# #!/bin/bash

# # Docker缓存清理脚本
# echo "🐳 开始清理Docker缓存..."

# # 设置颜色输出
# RED='\033[0;31m'
# GREEN='\033[0;32m'
# YELLOW='\033[1;33m'
# BLUE='\033[0;34m'
# NC='\033[0m' # No Color

# # 显示当前Docker资源使用情况
# echo -e "${BLUE}📊 当前Docker资源使用情况:${NC}"
# docker system df

# echo -e "${YELLOW}⏳ 开始清理过程...${NC}"

# # 1. 停止所有运行中的容器
# echo -e "${BLUE}1. 停止运行中的容器...${NC}"
# if [ "$(docker ps -q)" ]; then
#     docker stop $(docker ps -q)
#     echo -e "${GREEN}✅ 已停止所有运行中的容器${NC}"
# else
#     echo -e "${YELLOW}⚠️  没有运行中的容器${NC}"
# fi

# # 2. 删除所有容器
# echo -e "${BLUE}2. 删除所有容器...${NC}"
# if [ "$(docker ps -aq)" ]; then
#     docker rm $(docker ps -aq)
#     echo -e "${GREEN}✅ 已删除所有容器${NC}"
# else
#     echo -e "${YELLOW}⚠️  没有可删除的容器${NC}"
# fi

# # 3. 删除所有未被使用的镜像
# echo -e "${BLUE}3. 删除未被使用的镜像...${NC}"
# if [ "$(docker images -q)" ]; then
#     docker rmi $(docker images -q) 2>/dev/null || echo -e "${YELLOW}⚠️  部分镜像可能因依赖关系无法删除${NC}"
#     echo -e "${GREEN}✅ 已尝试删除所有镜像${NC}"
# else
#     echo -e "${YELLOW}⚠️  没有可删除的镜像${NC}"
# fi

# # 4. 清理构建缓存
# echo -e "${BLUE}4. 清理构建缓存...${NC}"
# docker builder prune -f
# echo -e "${GREEN}✅ 已清理构建缓存${NC}"

# # 5. 清理所有未使用的资源（镜像、容器、网络、构建缓存）
# echo -e "${BLUE}5. 深度清理所有未使用的资源...${NC}"
# docker system prune -a -f
# echo -e "${GREEN}✅ 已深度清理所有未使用的资源${NC}"

# # 6. 清理卷（谨慎操作，会删除所有未使用的卷）
# echo -e "${YELLOW}6. 是否清理未使用的卷? (y/N)${NC}"
# read -r answer
# if [ "$answer" = "y" ] || [ "$answer" = "Y" ]; then
#     docker volume prune -f
#     echo -e "${GREEN}✅ 已清理未使用的卷${NC}"
# else
#     echo -e "${YELLOW}⚠️  跳过卷清理${NC}"
# fi

# # 7. 清理网络
# echo -e "${BLUE}7. 清理未使用的网络...${NC}"
# docker network prune -f
# echo -e "${GREEN}✅ 已清理未使用的网络${NC}"

# # 显示清理后的资源使用情况
# echo -e "${BLUE}📊 清理后的Docker资源使用情况:${NC}"
# docker system df

# echo -e "${GREEN}🎉 Docker缓存清理完成！${NC}"




#!/bin/bash

# Docker缓存清理脚本 - 增强版
echo "🐳 开始清理Docker缓存..."

# 设置颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# 显示当前Docker资源使用情况
echo -e "${BLUE}📊 当前Docker资源使用情况:${NC}"
docker system df

echo -e "${YELLOW}⏳ 开始清理过程...${NC}"

# 1. 询问是否停止运行中的容器
echo -e "${YELLOW}1. 是否停止所有运行中的容器? (y/N)${NC}"
read -r stop_containers
if [ "$stop_containers" = "y" ] || [ "$stop_containers" = "Y" ]; then
    if [ "$(docker ps -q)" ]; then
        docker stop $(docker ps -q)
        echo -e "${GREEN}✅ 已停止所有运行中的容器${NC}"
    else
        echo -e "${YELLOW}⚠️  没有运行中的容器${NC}"
    fi
else
    echo -e "${YELLOW}⚠️  跳过停止容器${NC}"
fi

# 2. 删除所有已停止的容器
echo -e "${BLUE}2. 删除所有已停止的容器...${NC}"
if [ "$(docker ps -aq)" ]; then
    docker rm $(docker ps -aq) 2>/dev/null || echo -e "${YELLOW}⚠️  部分容器可能无法删除${NC}"
    echo -e "${GREEN}✅ 已删除所有已停止的容器${NC}"
else
    echo -e "${YELLOW}⚠️  没有可删除的容器${NC}"
fi

# 3. 询问是否清理未使用的镜像
echo -e "${YELLOW}3. 是否清理未使用的镜像? (y/N)${NC}"
read -r clean_images
if [ "$clean_images" = "y" ] || [ "$clean_images" = "Y" ]; then
    echo -e "${CYAN}📋 当前镜像列表:${NC}"
    docker images --format "table {{.ID}}\t{{.Repository}}\t{{.Tag}}\t{{.Size}}"
    
    echo -e "${YELLOW}💡 建议先手动选择要删除的镜像，还是删除所有未使用的镜像? (m=手动/a=自动)${NC}"
    read -r image_choice
    
    if [ "$image_choice" = "a" ] || [ "$image_choice" = "A" ]; then
        # 自动删除所有未使用的镜像
        docker image prune -a -f
        echo -e "${GREEN}✅ 已清理所有未使用的镜像${NC}"
    else
        # 手动选择要删除的镜像
        echo -e "${YELLOW}请输入要删除的镜像ID（多个用空格分隔）:${NC}"
        read -r image_ids
        if [ -n "$image_ids" ]; then
            docker rmi $image_ids 2>/dev/null || echo -e "${YELLOW}⚠️  部分镜像可能因依赖关系无法删除${NC}"
            echo -e "${GREEN}✅ 已尝试删除指定镜像${NC}"
        else
            echo -e "${YELLOW}⚠️  未输入镜像ID，跳过镜像删除${NC}"
        fi
    fi
else
    echo -e "${YELLOW}⚠️  跳过镜像清理${NC}"
fi

# 4. 清理构建缓存
echo -e "${BLUE}4. 清理构建缓存...${NC}"
docker builder prune -f
echo -e "${GREEN}✅ 已清理构建缓存${NC}"

# 5. 清理所有未使用的资源（网络、构建缓存等）
echo -e "${BLUE}5. 清理所有未使用的资源...${NC}"
docker system prune -f
echo -e "${GREEN}✅ 已清理所有未使用的资源${NC}"

# 6. 清理卷（谨慎操作）
echo -e "${YELLOW}6. 是否清理未使用的卷? (y/N)${NC}"
read -r clean_volumes
if [ "$clean_volumes" = "y" ] || [ "$clean_volumes" = "Y" ]; then
    docker volume prune -f
    echo -e "${GREEN}✅ 已清理未使用的卷${NC}"
else
    echo -e "${YELLOW}⚠️  跳过卷清理${NC}"
fi

# 7. 清理网络
echo -e "${BLUE}7. 清理未使用的网络...${NC}"
docker network prune -f
echo -e "${GREEN}✅ 已清理未使用的网络${NC}"

# 显示清理后的资源使用情况
echo -e "${BLUE}📊 清理后的Docker资源使用情况:${NC}"
docker system df

echo -e "${GREEN}🎉 Docker缓存清理完成！${NC}"