# 🏃‍♂️ Sports Science Daily

> **全自动运动科学资讯聚合引擎** — 每天自动抓取全球顶级运动科学论文、专家博客和行业动态，智能筛选、翻译后生成中文日报，一键同步至飞书/Notion。

[![Python 3.8+](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## ✨ 核心能力

| 能力 | 说明 |
|------|------|
| 🔬 **三源聚合** | 同时抓取 PubMed 顶刊论文（23本期刊）、14位顶级专家博客/播客、18个行业科技源 |
| 🧹 **智能去噪** | 四层关键词过滤 + PubMed 屏蔽词，自动过滤手机评测、财报、手术等无关内容 |
| 🌐 **自动翻译** | 基于 Google Translate API 实时翻译标题和摘要为中文（支持多语言） |
| 📅 **时间排序** | 每个栏目内按发布日期降序排列，最新内容始终置顶 |
| 🔄 **历史去重** | 本地维护已处理 URL/PMID 记录，避免重复推送 |
| 📤 **双平台推送** | 自动同步至飞书云文档（含消息卡片）和 Notion 页面 |

---

## 📡 资讯来源一览

### 栏目一：专家与博主动态（14 个源）

| 来源 | 领域 |
|------|------|
| Stronger by Science (Greg Nuckols) | 力量训练科学 |
| Menno Henselmans | 循证健身 / 肌肥大 |
| FoundMyFitness (Rhonda Patrick) | 长寿 / 营养 / 微量元素 |
| Mysportscience (Asker Jeukendrup) | 运动营养学 |
| Peter Attia | 长寿 / 健康优化 |
| Andrew Huberman | 神经科学 / 运动表现 |
| Science for Sport | 运动科学综合平台 |
| YLMSportScience | 运动科学信息图 |
| Bryan Johnson (Blueprint) | 抗衰老 / 生物黑客 |
| Jeff Nippard | 训练科学科普 |
| Renaissance Periodization (Dr. Mike) | 训练科学 / 肌肥大 |
| Andy Galpin | 人体运动表现 |
| NSCA's Coaching Podcast | 体能训练官方播客 |
| JB Morin | 生物力学 / 冲刺研究 |

### 栏目二：行业资讯与科技动态（18 个源）

| 来源 | 领域 |
|------|------|
| **The Quantified Scientist** ⭐ | 独立穿戴设备科学验证 |
| **Marco Altini (HRV4Training)** ⭐ | HRV / 恢复科学 |
| ScienceDaily (Sports Science) | 运动科学研究新闻汇总 |
| ACSM News & Blog | 运动医学协会官方动态 |
| Athletech News | 健身科技行业新闻 |
| SimpliFaster Blog | 教练 / 体育科学家平台 |
| DC Rainmaker | 穿戴设备深度评测 |
| Garmin Blog / Health Blog | 运动手表官方 |
| Oura Ring Blog / Research Blog | 智能戒指官方 + 研究 |
| Whoop (双源) | 恢复科学播客 |
| Polar Blog | 运动手表官方 |
| COROS Stories | 运动手表官方 |
| Fitbit (Google Blog) | 可穿戴产品 |
| Apple Newsroom (Health) | 健康功能新闻 |
| Google Research (Health) | AI + 健康研究 |

### 栏目三：PubMed 顶刊论文（23 本期刊）

**Q1 顶刊（10 本）：** BJSM、Sports Medicine、JSHS、AJSM、SJMSS、JOSPT、Arthroscopy、SMO、ESSR、KSSTA

**Q2 / 专科（13 本）：** JAP、EJAP、JSCR、MSSE、JSSM、IJSPP、JSS、PTS、CJSM、IJSM、IJSNEM、IJBNPA、BMC-SSMR

---

## 🧹 智能筛选机制

### 行业资讯四层过滤

```
输入 → 负面词过滤 → 可信源判断 → 正面/研究词匹配 → 输出
```

| 层级 | 关键词类别 | 作用 |
|------|----------|------|
| ✅ 正面词 (~40+) | health, fitness, sport, wearable, HRV, recovery... | 必须命中≥1 个 |
| ✅ 研究词 (~50+) | research, study, validation, accuracy, sensor... | 非可信源需额外命中 |
| ⭐ 强关键词 (4) | validation, accuracy, algorithm, whitepaper | 可覆盖负面词 |
| ❌ 负面词 (~50+) | phone, camera, laptop, car, gaming, stock... | 命中则排除 |

**可信源白名单：** Garmin, Oura, Polar, Fitbit, Whoop, DC Rainmaker, Apple, Google, Suunto, COROS, Huawei, Xiaomi, Zepp

### PubMed 屏蔽词 (~45 个)

自动排除：动物实验 · 骨科手术 · 肿瘤学 · 编辑部通信

---

## 🚀 快速开始

### 方式一：服务器一键部署 (推荐)

在你的 Linux/macOS 服务器终端中，直接运行以下命令即可自动完成克隆、依赖安装并配置每日凌晨运行：

```bash
curl -sSL https://raw.githubusercontent.com/w2478328197-arch/sports-science-daily/main/setup.sh | bash
```
*按提示输入飞书/Notion的 API Token 即可自动生成 `.env` 配置文件。*

### 方式二：Docker 部署

```bash
docker build -t sports-science-daily .
docker run -e FEISHU_APP_ID=xxx -e FEISHU_APP_SECRET=xxx -e FEISHU_RECEIVE_ID=xxx sports-science-daily
```

### 方式三：手动快速开始

#### 1. 克隆仓库

```bash
git clone https://github.com/w2478328197-arch/sports-science-daily.git
cd sports-science-daily
```

#### 2. 安装依赖

```bash
pip install -r requirements.txt
```

#### 3. 配置环境变量

在项目根目录创建 `.env` 文件：

```env
# Notion 同步（可选）
NOTION_TOKEN=your_notion_token
NOTION_PAGE_ID=your_page_id

# 飞书同步（可选）
FEISHU_APP_ID=your_app_id
FEISHU_APP_SECRET=your_app_secret
FEISHU_RECEIVE_ID=your_receive_id
```

### 4. 运行

```bash
# 默认：抓取最近 7 天内容
python main.py

# 自定义回溯天数
python main.py --days 3

# 强制刷新（忽略历史去重）
python main.py --no-history

# 仅抓取行业资讯和论文（跳过博主）
python main.py --no-bloggers

# 英文输出
python main.py --lang en
```

---

## 📂 项目结构

```
sports-science-daily/
├── main.py                    # CLI 入口 — 调度所有模块
├── src/
│   ├── config.py              # 全局配置：RSS 源、PubMed 期刊、屏蔽词
│   ├── crawler.py             # 数据抓取：RSS + PubMed API
│   ├── formatter.py           # 报告生成：Markdown 格式化 + 关键词过滤
│   ├── translator.py          # 翻译引擎：Google Translate API
│   ├── history.py             # 去重管理：processed_history.json
│   └── exporters/
│       ├── feishu.py          # 飞书云文档同步 + 消息卡片
│       └── notion.py          # Notion 页面同步
├── tools/
│   ├── run_update.sh          # 一键运行脚本
│   └── setup_cron.sh          # 定时任务配置
├── docs/
│   ├── TUTORIAL.md            # 详细使用教程
│   ├── PRODUCT_DOC.md         # 产品文档
│   └── UPDATE_NOTES.md        # 更新日志
├── .agent/skills/             # AI Agent 技能配置
├── requirements.txt           # Python 依赖
├── .env                       # 环境变量（不入库）
└── processed_history.json     # 去重历史（不入库）
```

---

## ⏰ 自动化运行（Cron）

```bash
# 使用内置脚本配置每日定时任务（默认每天早上 09:00 运行）
bash tools/setup_cron.sh

# 也可以自定义运行时间（格式 HH:MM）
bash tools/setup_cron.sh 10:30
```

配置成功后，引擎会自动在指定时间抓取最新内容，并将结果推送到飞书/Notion。

---

## 🤖 AI Agent 集成

本项目内置了 `.agent/skills/` 配置，可直接作为 AI Agent Skill 使用。Agent 可通过 `run_command` 工具执行：

```bash
python3 main.py --days 2
```

详细配置见 `.agent/skills/generate-daily-sports-update/SKILL.md`

---

## 📜 License

[MIT License](LICENSE)
