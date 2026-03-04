---
name: generate-daily-sports-update
description: 运行运动科学爬虫生成每日报告，同步至 Notion，并防止内容重复。
metadata:
  openclaw.homepage: https://github.com/w2478328197-arch/sports-science-daily
  user-invocable: true
requires.bins:
  - python3
requires.env:
  - NOTION_TOKEN
  - NOTION_PAGE_ID
---

# 生成运动科学日报

此技能运行 `daily_sports_update.py` 脚本，抓取最新的运动科学研究和可穿戴技术新闻。它会自动处理去重，因此您可以频繁运行而无需担心看到重复内容。

## 前置条件

- **Python 3**: 需要安装 `python3`。
- **依赖项**: 必须安装 `requirements.txt` 中定义的 Python 包 (`pip3 install -r requirements.txt`)。
- **环境变量**:
  - `NOTION_TOKEN`: Notion API 的集成令牌。
  - `NOTION_PAGE_ID`: 用于同步日报的 Notion 页面 ID。
- **所需工具**: 您必须拥有 `run_command` 工具的访问权限，以便在终端中执行脚本。

## 使用操作说明

1.  **定位脚本**:
    脚本 `daily_sports_update.py` 位于用户的 `sports-science-daily` 目录中。您应首先确保处于正确的代码目录。

2.  **运行更新**:
    使用 `run_command` 工具执行 python 脚本。

    ```bash
    python3 daily_sports_update.py --days 2
    ```

    -   `--days N`: (可选) 回溯天数 (默认为 7)。如果很久没运行了，可以增加此参数 (例如 `--days 7` 或 `--days 30`)。
    -   `--no-history`: (可选) 仅在您想强制重新抓取已处理过的条目时使用 (例如用于调试)。
    -   `--no-bloggers`: (可选) 跳过博主动态板块，只抓取行业资讯和 PubMed 论文。
    -   `--lang LANG`: (可选) 输出翻译的目标语言 (例如，默认为 `zh-CN`, 英语为 `en`, 西班牙语为 `es`)。

3.  **输出与同步**:
    -   脚本将生成一个本地 Markdown 文件，命名格式为: `YYYY-MM-DD_运动科学日报.md`
    -   它将使用 Notion API 自动将编译好的内容块同步到指定的 Notion 页面。
    -   它会更新本地的 `processed_history.json` 文件，将已获取的 URL/PMID 标记为已读。

4.  **处理 "无新内容"**:
    -   如果脚本的终端输出包含 "🎉 没有发现新内容"，这意味着在回溯期内找到的所有条目之前都已处理并同步过。您可以尝试使用更大的 `--days` 参数再次运行。

## 安全与隐私说明

- **调用的外部端点**:
  - `https://eutils.ncbi.nlm.nih.gov`: 用于获取 PubMed 论文统计数据和摘要。
  - `https://api.notion.com`: 用于创建和填充日报页面。
  - 各类 RSS 订阅源 URL (例如 Garmin, MySportScience, YouTube RSS 等)。
- **涉及的文件**: 打开并更新本地工作目录中的 `processed_history.json`，并创建 `.md` 报告文件。
- 此技能通过网络请求获取相关的运动科学数据，但不会泄露任何用户的个人身份信息 (PII)。
