#!/bin/bash
# ============================================================
# Sports Science Daily — One-Click Setup
# Usage: curl -sSL https://raw.githubusercontent.com/w2478328197-arch/sports-science-daily/main/setup.sh | bash
# ============================================================

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo ""
echo "🏃‍♂️ Sports Science Daily — 一键部署"
echo "============================================"
echo ""

# 1. Clone
INSTALL_DIR="${INSTALL_DIR:-$HOME/sports-science-daily}"

if [ -d "$INSTALL_DIR" ]; then
    echo -e "${YELLOW}⚠️  目录已存在: $INSTALL_DIR${NC}"
    echo "   正在拉取最新代码..."
    cd "$INSTALL_DIR"
    git pull origin main
else
    echo "📥 克隆仓库到 $INSTALL_DIR ..."
    git clone https://github.com/w2478328197-arch/sports-science-daily.git "$INSTALL_DIR"
    cd "$INSTALL_DIR"
fi

# 2. Python venv
echo ""
echo "🐍 创建 Python 虚拟环境..."
python3 -m venv .venv
source .venv/bin/activate

# 3. Dependencies
echo "📦 安装依赖..."
pip install -r requirements.txt -q

# 4. .env configuration
if [ ! -f .env ]; then
    echo ""
    echo -e "${YELLOW}⚙️  配置环境变量${NC}"
    echo "   请输入以下信息（直接回车可跳过，稍后手动编辑 .env）"
    echo ""

    read -p "   飞书 App ID (FEISHU_APP_ID): " FEISHU_APP_ID
    read -p "   飞书 App Secret (FEISHU_APP_SECRET): " FEISHU_APP_SECRET
    read -p "   飞书接收者 ID (FEISHU_RECEIVE_ID): " FEISHU_RECEIVE_ID
    read -p "   Notion Token (可选): " NOTION_TOKEN
    read -p "   Notion Page ID (可选): " NOTION_PAGE_ID

    cat > .env << EOF
# 飞书推送配置
FEISHU_APP_ID=${FEISHU_APP_ID}
FEISHU_APP_SECRET=${FEISHU_APP_SECRET}
FEISHU_RECEIVE_ID=${FEISHU_RECEIVE_ID}

# Notion 同步配置（可选）
NOTION_TOKEN=${NOTION_TOKEN}
NOTION_PAGE_ID=${NOTION_PAGE_ID}
EOF
    echo -e "${GREEN}✅ .env 文件已创建${NC}"
else
    echo -e "${GREEN}✅ .env 文件已存在，跳过配置${NC}"
fi

# 5. Test run
echo ""
echo "🧪 验证安装（dry-run）..."
python3 -c "from src.config import RSS_FEEDS, PUBMED_JOURNALS; print(f'✅ 已加载 {len(RSS_FEEDS[\"bloggers\"])} 个博主源 + {len(RSS_FEEDS[\"industry\"])} 个行业源 + {len(PUBMED_JOURNALS)} 本 PubMed 期刊')"

# 6. Optional: setup cron
echo ""
read -p "🕐 是否设置每天 08:00 自动运行？(y/N): " SETUP_CRON
if [[ "$SETUP_CRON" =~ ^[Yy]$ ]]; then
    CRON_CMD="0 8 * * * cd $INSTALL_DIR && $INSTALL_DIR/.venv/bin/python3 main.py --days 2 >> $INSTALL_DIR/cron.log 2>&1"
    (crontab -l 2>/dev/null | grep -v "sports-science-daily"; echo "$CRON_CMD") | crontab -
    echo -e "${GREEN}✅ Cron 定时任务已设置${NC}"
fi

echo ""
echo "============================================"
echo -e "${GREEN}🎉 部署完成！${NC}"
echo ""
echo "  项目目录: $INSTALL_DIR"
echo ""
echo "  手动运行:"
echo "    cd $INSTALL_DIR"
echo "    source .venv/bin/activate"
echo "    python3 main.py --days 3"
echo ""
echo "  修改配置:"
echo "    vim $INSTALL_DIR/.env"
echo "    vim $INSTALL_DIR/src/config.py"
echo ""
echo "============================================"
