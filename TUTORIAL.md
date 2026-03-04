# 📚 运动科学日报 — 完整使用教程

> **版本 3.2** · 最后更新: 2026-03-04
>
> 本教程将从零开始引导您安装、配置并运行整个系统，涵盖基础使用、高级选项、定时任务、多平台同步以及作为 AI Agent 技能运行。

---

## 目录

1. [项目简介](#1-项目简介)
2. [环境准备](#2-环境准备)
3. [安装部署](#3-安装部署)
4. [配置文件](#4-配置文件)
5. [核心功能使用](#5-核心功能使用)
6. [多语言支持](#6-多语言支持)
7. [同步到 Notion](#7-同步到-notion)
8. [同步到飞书](#8-同步到飞书)
9. [定时自动运行](#9-定时自动运行)
10. [作为 AI Agent 技能使用](#10-作为-ai-agent-技能使用)
11. [项目文件说明](#11-项目文件说明)
12. [常见问题](#12-常见问题)

---

## 1. 项目简介

**运动科学日报 (Sports Science Daily)** 是一套自动化的运动科学情报系统。它能够：

| 功能 | 说明 |
|------|------|
| 🔍 双源抓取 | 同时从 **PubMed 学术顶刊** 和 **16+ 行业 RSS 源**获取内容 |
| 🧠 智能去重 | 内置历史追踪，确保每篇文章只出现一次 |
| 🌐 多语言翻译 | 使用 Google Translate API 将内容翻译为中文、英文或任意语言 |
| 📝 Markdown 生成 | 自动生成结构化的 Markdown 日报文件 |
| 🔄 Notion 同步 | 一键推送到您的 Notion 页面 |
| 💬 飞书推送 | 自动上传为飞书云文档并发送消息卡片 |

---

## 2. 环境准备

### 系统要求

- **操作系统**：macOS / Linux / Windows
- **Python 版本**：3.8 或更高版本
- **网络**：需要能访问 Google Translate、PubMed 和 RSS 源

### 检查 Python 版本

```bash
python3 --version
# 输出应为 Python 3.8+
```

---

## 3. 安装部署

### 第一步：克隆仓库

```bash
git clone https://github.com/w2478328197-arch/sports-science-daily.git
cd sports-science-daily
```

### 第二步：安装 Python 依赖

```bash
pip3 install -r requirements.txt
```

依赖列表非常精简，只有 3 个包：

| 包名 | 用途 |
|------|------|
| `feedparser` | 解析 RSS/Atom 源 |
| `requests` | HTTP 网络请求 |
| `python-dotenv` | 读取 `.env` 配置文件 |

### 第三步（可选）：创建虚拟环境

如果你希望隔离项目依赖，推荐使用虚拟环境：

```bash
python3 -m venv .venv
source .venv/bin/activate    # macOS/Linux
# .venv\Scripts\activate     # Windows
pip install -r requirements.txt
```

---

## 4. 配置文件

在项目根目录创建一个 `.env` 文件。根据你需要同步的平台，填写以下内容：

```env
# ============================
# Notion 同步配置（必填）
# ============================
NOTION_TOKEN=你的_notion_integration_token
NOTION_PAGE_ID=你的_notion_页面_id

# ============================
# 飞书推送配置（可选）
# ============================
FEISHU_APP_ID=你的_飞书应用_id
FEISHU_APP_SECRET=你的_飞书应用密钥
FEISHU_RECEIVE_ID=你的_飞书接收者_id
```

### 如何获取 Notion Token

1. 访问 [Notion Integrations](https://www.notion.so/my-integrations)
2. 点击 **"New integration"** 创建新的集成
3. 复制生成的 **Internal Integration Token**
4. 在你想同步的 Notion 页面中，点击右上角 `⋯` → **Connections** → 添加你刚创建的集成

### 如何获取 Notion Page ID

打开你想同步的 Notion 页面，URL 中最后一串 32 位字符就是 Page ID：

```
https://www.notion.so/Your-Page-Title-abc123def456...
                                      ^^^^^^^^^^^^^^^^
                                      这一串就是 Page ID
```

---

## 5. 核心功能使用

### 5.1 基础运行

最简单的使用方式——生成过去 7 天（默认）的日报：

```bash
python3 daily_sports_update.py
```

运行后，脚本会：
1. 🕷️ 抓取所有 RSS 源和 PubMed 论文
2. 🔍 通过关键词智能过滤不相关内容
3. 🌐 自动翻译标题和摘要
4. 📝 生成本地 Markdown 文件（如 `2026-03-04_运动科学日报.md`）
5. 🔄 自动同步到 Notion 页面
6. 💬 自动推送到飞书云文档

### 5.2 命令行参数一览

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `--days N` | 整数 | `7` | 回溯天数，抓取最近 N 天的内容 |
| `--no-history` | 布尔 | `false` | 忽略去重历史，强制重新抓取所有内容 |
| `--no-bloggers` | 布尔 | `false` | 跳过"博主动态"板块，只抓取行业资讯和 PubMed |
| `--lang LANG` | 字符串 | `zh-CN` | 输出语言（如 `en` 英文、`es` 西班牙文等） |

### 5.3 使用示例

```bash
# 抓取过去 3 天的内容
python3 daily_sports_update.py --days 3

# 只抓取行业资讯和 PubMed（不要博主动态）
python3 daily_sports_update.py --no-bloggers

# 强制刷新（调试用，忽略已处理过的记录）
python3 daily_sports_update.py --no-history

# 生成全英文日报
python3 daily_sports_update.py --lang en

# 组合使用：过去 15 天、跳过博主、英文输出
python3 daily_sports_update.py --days 15 --no-bloggers --lang en
```

---

## 6. 多语言支持

系统内置了中英双语 UI 字典，并通过 Google Translate 支持任意语言的内容翻译。

### 工作原理

```
原始英文内容 (RSS/PubMed)
       ↓
   Google Translate API
       ↓
  目标语言 (--lang 指定)
       ↓
  本地化 Markdown 模板
  (标题、标签、分隔符等)
```

### 语言代码对照表

| 代码 | 语言 | 说明 |
|------|------|------|
| `zh-CN` | 简体中文 | **默认值**，不传参时自动使用 |
| `en` | 英文 | 跳过翻译，直接使用原始英文内容 |
| `es` | 西班牙文 | 动态翻译 |
| `ja` | 日语 | 动态翻译 |
| `ko` | 韩语 | 动态翻译 |
| `fr` | 法语 | 动态翻译 |
| `de` | 德语 | 动态翻译 |

> **提示**：选择 `--lang en` 时，脚本会完全跳过翻译步骤，运行速度会**显著加快**。

### 文件名差异

| 语言 | 生成文件名示例 |
|------|----------------|
| `zh-CN` | `2026-03-04_运动科学日报.md` |
| `en` | `2026-03-04_Sports_Science_Daily.md` |

---

## 7. 同步到 Notion

脚本运行时会**自动**将生成的日报推送到您在 `.env` 中配置的 Notion 页面。

### 同步内容结构

```
Notion 页面
  ├── 📅 日期标题 (Heading 1)
  ├── 📂 博主动态 (Heading 2)
  │   └── 各博文条目 (Heading 3 + 正文)
  ├── 📂 行业科研与技术工程 (Heading 2)
  │   └── 各行业新闻条目
  └── 📂 科研进展 PubMed (Heading 2)
      └── 各论文条目
```

### 独立 Notion 同步脚本

如果你只想把已有的 Markdown 文件推送到 Notion（不重新爬取），可以使用：

```bash
python3 sync_report_to_notion.py
```

---

## 8. 同步到飞书

系统会在每次运行后自动将报告上传为**飞书云文档**，并向指定群聊发送一张消息卡片。

### 飞书同步流程

```
生成 Markdown 文件
       ↓
  上传至飞书云盘
       ↓
  转换为飞书文档 (docx)
       ↓
  发送交互式消息卡片至群聊
  (包含"打开云文档"按钮)
```

### 独立飞书推送脚本

```bash
# 推送为云文档（带消息卡片）
python3 send_to_feishu_doc.py

# 推送为普通文本消息
python3 send_to_feishu.py
```

---

## 9. 定时自动运行

### 方法一：使用内置安装脚本（推荐）

```bash
bash setup_cron.sh
```

这会自动在系统 crontab 中添加一条定时任务，**每天早上 9:00 自动运行**爬虫。

运行日志保存在 `cron.log` 文件中。

### 方法二：手动配置 crontab

```bash
crontab -e
```

添加以下行（每天 9:00 执行）：

```cron
0 9 * * * cd /path/to/sports-science-daily && python3 daily_sports_update.py --days 1 >> cron.log 2>&1
```

### 方法三：使用 Shell 脚本

```bash
# 默认回溯 3 天
bash run_update.sh

# 自定义回溯天数
bash run_update.sh 7
```

---

## 10. 作为 AI Agent 技能使用

本项目已发布为 **OpenClaw 社区 (龙虾) 的 AI Agent Skill**，可被任何兼容的 AI Agent 自动调用。

### 技能信息

| 属性 | 值 |
|------|-----|
| 技能名称 | `generate-daily-sports-update` |
| ClawHub 版本 | `1.0.0` |
| 技能路径 | `.agent/skills/generate-daily-sports-update/` |
| 英文说明 | `SKILL.md` |
| 中文说明 | `SKILL_ZH.md` |

### Agent 使用方式

AI Agent 会自动读取技能文件中的指令，然后执行：

```bash
# Agent 内部实际执行的命令
python3 daily_sports_update.py --days 2
```

如果您使用的是 Antigravity IDE 或其他支持 OpenClaw 的工具，只需对 Agent 说：

> "帮我生成今天的运动科学日报"

Agent 就会自动寻找并执行这个技能。

---

## 11. 项目文件说明

### 核心文件

| 文件 | 用途 |
|------|------|
| `daily_sports_update.py` | 🧬 **主程序**：RSS 爬虫 + PubMed 抓取 + 翻译 + Markdown 生成 + Notion/飞书同步 |
| `requirements.txt` | Python 依赖列表 |
| `.env` | 环境变量配置（Notion Token、飞书密钥等） |
| `processed_history.json` | 去重历史记录（已处理的 URL/PMID） |

### 同步工具

| 文件 | 用途 |
|------|------|
| `sync_report_to_notion.py` | 独立的 Notion 同步脚本 |
| `send_to_feishu_doc.py` | 飞书云文档推送脚本 |
| `send_to_feishu.py` | 飞书文本消息推送脚本 |

### 自动化脚本

| 文件 | 用途 |
|------|------|
| `run_update.sh` | 一键运行脚本（自动检测依赖） |
| `setup_cron.sh` | 自动配置 crontab 定时任务 |

### 调试工具

| 文件 | 用途 |
|------|------|
| `debug_feeds.py` | 测试 RSS 源连通性 |
| `verify_industry_feeds.py` | 验证行业 RSS 源的有效性 |
| `check_notion_access.py` | 检查 Notion API 权限 |
| `check_links.py` | 检查文档中的死链接 |
| `test_core.py` | 核心功能单元测试 |

### 文档

| 文件 | 用途 |
|------|------|
| `README.md` | 项目主文档（英文 + 中文） |
| `TUTORIAL.md` | 本教程 |
| `PRODUCT_DOC.md` | 产品技术文档 |
| `UPDATE_NOTES.md` | 版本更新日志 |
| `FOR_LONGXIA_SUBMISSION.md` | OpenClaw 社区提交指南 |
| `LICENSE` | MIT 开源协议 |

---

## 12. 常见问题

### Q: 运行后提示 "🎉 没有发现新内容"

**原因**：回溯期内的所有文章都已经被处理过了。

**解决方案**：
```bash
# 增大回溯天数
python3 daily_sports_update.py --days 30

# 或者强制忽略历史
python3 daily_sports_update.py --no-history
```

### Q: 翻译失败 / Translation failed

**原因**：Google Translate API 请求过于频繁被限流，或者网络不稳定。

**解决方案**：脚本已内置自动重试机制（3 次）。如果仍然失败，文章会保留原始英文内容，不会丢失数据。

### Q: Notion 同步失败

**排查步骤**：
1. 确认 `.env` 中的 `NOTION_TOKEN` 和 `NOTION_PAGE_ID` 正确
2. 确认 Notion 页面已授权给你的 Integration（页面右上角 ⋯ → Connections）
3. 运行检查脚本：`python3 check_notion_access.py`

### Q: SSL 证书错误

**原因**：某些旧 Mac 系统的 Python 缺少 SSL 证书。

**解决方案**：
```bash
# macOS
/Applications/Python\ 3.x/Install\ Certificates.command
```

### Q: 如何修改 RSS 源？

打开 `daily_sports_update.py`，找到文件顶部的以下两个列表：
- `BLOGGER_FEEDS`：博主 RSS 源列表
- `INDUSTRY_FEEDS`：行业 RSS 源列表

按照 `("名称", "URL")` 格式添加或删除即可。

### Q: 如何修改 PubMed 期刊？

打开 `daily_sports_update.py`，找到 `PUBMED_JOURNALS` 列表，添加或删除期刊名称即可。

---

> 📬 如有更多问题，欢迎在 [GitHub Issues](https://github.com/w2478328197-arch/sports-science-daily/issues) 中提出！
