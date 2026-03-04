import argparse
import datetime
import ssl

from src.config import NOTION_TOKEN, NOTION_PAGE_ID, env_vars
from src.translator import get_loc
from src.history import load_history, save_history
from src.crawler import fetch_rss_feeds, fetch_pubmed_abstracts
from src.formatter import generate_markdown
from src.exporters.feishu import sync_to_feishu
# from src.exporters.notion import sync_to_notion, parse_markdown_to_notion_blocks

# ⚠️ WARNING: 全局禁用 SSL 验证存在安全风险 (中间人攻击)。
# 仅在开发环境或特定 RSS 源证书有问题时使用，生产环境建议移除。
if hasattr(ssl, '_create_unverified_context'):
    ssl._create_default_https_context = ssl._create_unverified_context

def main():
    parser = argparse.ArgumentParser(description="Sports Science Daily Crawler")
    parser.add_argument("--days", type=int, default=7, help="Lookback days for new content (default: 7)")
    parser.add_argument("--no-history", action="store_true", help="Disable history checking (fetching all items)")
    parser.add_argument("--no-bloggers", action="store_true", help="Skip blogger feeds section")
    parser.add_argument("--lang", type=str, default="zh-CN", help="Target language for output (e.g., zh-CN, en, es)")
    args = parser.parse_args()
    
    loc = get_loc(args.lang)
    
    print(f"🚀 启动运动科学爬虫 V4.0 Modular (Language: {args.lang}) - Lookback: {args.days} days")
    
    history_set = load_history()
    print(f"📚 已加载 {len(history_set)} 条历史记录")
    
    rss_data, rss_new_links = fetch_rss_feeds(args.days, history_set, args.no_history, target_lang=args.lang)
    if args.no_bloggers:
        rss_data.pop('bloggers', None)
        
    pubmed_data, pubmed_new_links = fetch_pubmed_abstracts(args.days, history_set, args.no_history, target_lang=args.lang)
    
    total_new = len(rss_new_links) + len(pubmed_new_links)
    if total_new == 0:
        print(loc["cli_no_new_content"])
        return

    md_content = generate_markdown(rss_data, pubmed_data, target_lang=args.lang)
    
    # Save local file
    filename = f"{datetime.datetime.now().strftime('%Y-%m-%d')}{loc['filename_suffix']}"
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(md_content)
    print(f"{loc['cli_saved']}{filename}")
    
    # Exporters
    sync_to_feishu(md_content, filename, target_lang=args.lang, env_vars=env_vars)
    
    # If the user wants to enable automatic Notion sync on every run, uncomment below:
    # blocks = parse_markdown_to_notion_blocks(md_content)
    # sync_to_notion(blocks, NOTION_TOKEN, NOTION_PAGE_ID)
    
    # Update History
    if not args.no_history:
        history_set.update(rss_new_links)
        history_set.update(pubmed_new_links)
        save_history(history_set)
        print(loc["cli_history_update"].format(new=total_new, total=len(history_set)))

if __name__ == "__main__":
    main()
