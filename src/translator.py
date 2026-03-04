import re
import time
import urllib.request
import urllib.parse
import json

from src.config import TRANSLATION_LIMIT

LOCALIZATION = {
    "zh-CN": {
        "title_prefix": "🧬 运动科学日报 (Research Grade) -",
        "subtitle": "> 这里只关注最硬核的科学：PubMed 顶刊解析与专家深度博客。",
        "section1": "## 1. 我喜欢的博主的动向",
        "section2": "## 2. 行业科研与技术工程 (Industry Research & Engineering)",
        "section3": "## 3. 科研进展 (PubMed 顶刊)",
        "no_update_today": "*(今日暂无更新)*",
        "no_papers_today": "*(今日暂无新发表论文)*",
        "source_label": "**来源:**",
        "journal_label": "**期刊:**",
        "original_link": "[原文链接]",
        "filename_suffix": "_运动科学日报.md",
        "cli_no_new_content": "🎉 没有发现新内容 (所有项目均已在之前的运行中处理过)。",
        "cli_saved": "💾 本地文件已保存: ",
        "cli_history_update": "🔖 更新历史记录: 新增 {new} 条项目，总计 {total} 条。",
        "feishu_card_title": "🚀 运动科学日报已生成：",
        "feishu_card_button": "打开云文档阅读全览"
    },
    "en": {
        "title_prefix": "🧬 Sports Science Daily (Research Grade) -",
        "subtitle": "> Focusing only on hardcore science: PubMed publications & expert deep dives.",
        "section1": "## 1. Favorite Bloggers' Updates",
        "section2": "## 2. Industry Research & Engineering",
        "section3": "## 3. Scientific Progress (PubMed)",
        "no_update_today": "*(No updates today)*",
        "no_papers_today": "*(No new papers today)*",
        "source_label": "**Source:**",
        "journal_label": "**Journal:**",
        "original_link": "[Original Link]",
        "filename_suffix": "_Sports_Science_Daily.md",
        "cli_no_new_content": "🎉 No new content found (all items were processed in previous runs).",
        "cli_saved": "💾 Local file saved: ",
        "cli_history_update": "🔖 Updated history: Added {new} items, total {total} items.",
        "feishu_card_title": "🚀 Sports Science Daily Generated: ",
        "feishu_card_button": "Open cloud document to read"
    }
}

def get_loc(lang):
    """Retrieve localization strings for the target language."""
    return LOCALIZATION.get(lang, LOCALIZATION["en"])

def translate_text(text, target_lang='zh-CN', retries=3):
    """Google Translate Web API with simple retry logic"""
    if not text or target_lang == 'en': return text
    
    # Preprocess
    text = re.sub(r'\s+', ' ', text).strip()
    if len(text) > TRANSLATION_LIMIT: text = text[:TRANSLATION_LIMIT] + "..."
    
    url = "https://translate.googleapis.com/translate_a/single"
    params = {"client": "gtx", "sl": "auto", "tl": target_lang, "dt": "t", "q": text}
    full_url = f"{url}?{urllib.parse.urlencode(params)}"
    
    for attempt in range(retries):
        try:
            req = urllib.request.Request(full_url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=10) as response:
                data = json.loads(response.read().decode('utf-8'))
                return "".join([x[0] for x in data[0] if x[0]])
        except Exception as e:
            if attempt == retries - 1:
                print(f"    ⚠️ Translation failed after {retries} attempts: {e}")
                return text
            time.sleep(1)
            
    return text
