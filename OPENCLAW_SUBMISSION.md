# 🚀 OpenClaw 社区提交说明 & 系统更新概要

> **文档目的**: 本说明旨在解释如何将 `generate-daily-sports-update` 技能提交至 OpenClaw 社区，并汇总了本次代码库的重大更新。

---

## 1. OpenClaw 技能更新说明

我们已将原有的 `generate_daily_update` 技能按照 OpenClaw 社区最新的 **ClawHub 规范** 进行了重构。

### 主要修改项 (Modifications):
- **命名规范化**: 技能名称从 `Generate Daily Sports Update` 更改为 `generate-daily-sports-update`（符合小写+连字符标准）。
- **元数据增强**: 
    - 增加了 `metadata.user-invocable: true`，允许用户直接使用斜杠命令调用。
    - 增加了 `openclaw.homepage` 指向本 GitHub 仓库，增加可追溯性。
- **依赖声明**: 
    - 明确标明 `requires.bins: ["python3"]` 运行环境。
    - 明确标明 `requires.env` 环境变量要求（`NOTION_TOKEN`, `NOTION_PAGE_ID`），方便用户配置。
- **安全性与隐私**: 新增了 **Security & Privacy Note**，列出了脚本会访问的外部端点（PubMed, Notion, Google Translate 以及各 RSS 源），符合社区对于透明度的要求。
- **指令重构**: 使用更加标准化的 Markdown 结构描述了如何使用 `run_command` 工具执行爬虫。

---

## 2. 核心代码库更新 (System Updates)

为了支持更强大的信息抓取，我们对 `daily_sports_update.py` 进行了以下同步与合并：

### 📡 数据源扩充 (Data Sources):
- **行业/厂商源**: 整合并去重了本地与远端的所有 RSS 源，目前总计 **16 个** 顶级源，新增了:
    - *DC Rainmaker*: 深度可穿戴技术评测。
    - *Google Research (Health)*: 谷歌健康 AI 最新成果。
    - *Whoop Podcast / Oura Ring Blog*: 精选睡眠与恢复科学。
    - *Garmin Blog / Apple Newsroom*: 官方技术发布。
- **PubMed 顶刊**: 引入了 **中科院 1区/2区 (Q1/Q2)** 的分类标准，使抓取结果更具学术权威性。

### 🛠️ 逻辑优化:
- **冲突解决**: 修复了由于多端同时添加 RSS 源导致的 Git 合并冲突，确保了代码的健壮性。
- **环境适配**: 优化了 `.env` 加载逻辑，增加了 SSL 验证异常处理（解决部分 macOS 环境下证书报错问题）。

---

## 3. 发布指南 (Publishing to ClawHub)

如果您需要再次更新或发布技能，请遵循以下流程：

1. **安装工具**: `npm i -g clawhub --prefix ~/.npm-global`
2. **登陆授权**: 终端执行 `clawhub login`（仅需一次）。
3. **发布命令**:
   ```bash
   export PATH=~/.npm-global/bin:$PATH
   clawhub publish ".agent/skills/generate-daily-sports-update" --version 1.0.0
   ```

---

**整理人**: Antigravity (AI 助理)  
**日期**: 2026-03-04
