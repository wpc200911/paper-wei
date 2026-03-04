import feedparser
import datetime
import os
import ssl
import re
import urllib.request
import urllib.parse
import json
import argparse
import time
import xml.etree.ElementTree as ET
from datetime import timezone

def load_env_file(filepath):
    """Load .env file manually without external dependencies"""
    env_vars = {}
    if os.path.exists(filepath):
        with open(filepath, 'r') as f:
            for line in f:
                if line.strip() and not line.startswith('#'):
                    key_val = line.strip().split('=', 1)
                    if len(key_val) == 2:
                        env_vars[key_val[0].strip()] = key_val[1].strip().strip('"').strip("'")
    return env_vars

# Load .env variables
env_vars = load_env_file(os.path.join(os.path.dirname(__file__), '.env'))

# Notion 配置 (优先使用环境变量，其次使用 .env 文件)
NOTION_TOKEN = os.environ.get("NOTION_TOKEN", env_vars.get("NOTION_TOKEN", ""))
NOTION_PAGE_ID = os.environ.get("NOTION_PAGE_ID", env_vars.get("NOTION_PAGE_ID", ""))

# 脚本配置
ITEMS_PER_FEED = 20         # 增加到 20 以防止像 Huawei Central 这样高频更新的源丢失数据
TRANSLATION_LIMIT = 2000   # 摘要翻译字数限制 (增加以容纳完整摘要)
RETMAX_PUBMED = 50         # PubMed 每次检索数量 (Increased from 15 to 50 for broader coverage)

# 配置 SSL (解决某些环境下的证书问题)
# ⚠️ WARNING: 全局禁用 SSL 验证存在安全风险 (中间人攻击)。
# 仅在开发环境或特定 RSS 源证书有问题时使用，生产环境建议移除。
if hasattr(ssl, '_create_unverified_context'):
    ssl._create_default_https_context = ssl._create_unverified_context

# --- 1. 精选科研/专家源 (Whitelist Only) ---
# 严格筛选，按照用户的三大板块重组

# 板块 1: 我喜欢的博主的动向 (合并了原有的科研博客和专家频道)
# 板块 1: 我喜欢的博主的动向 (合并了原有的科研博客和专家频道)
# 板块 1: 我喜欢的博主的动向 (合并了原有的科研博客和专家频道)
BLOGGER_FEEDS = [
    ("Stronger by Science (Nuckols)", "https://www.strongerbyscience.com/feed/"),
    ("Mysportscience (Jeukendrup)", "https://www.mysportscience.com/blog-feed.xml"),
    ("Peter Attia (Longevity)", "https://peterattiadrive.libsyn.com/rss"),
    ("Andrew Huberman (Podcast)", "https://feeds.megaphone.fm/hubermanlab"),
    ("Science for Sport", "https://www.scienceforsport.com/feed/"), 
    ("YLMSportScience", "https://ylmsportscience.com/feed/"),
    ("Bryan Johnson (Blueprint)", "https://www.youtube.com/feeds/videos.xml?channel_id=UCnRVL1-HJnXWB_Xi2dAoTcg"),
    ("Jeff Nippard (Science Explained)", "https://www.youtube.com/feeds/videos.xml?channel_id=UCjTp-nBKswYLumqmVeBPwYw"),
    ("Renaissance Periodization (Dr. Mike)", "https://www.youtube.com/feeds/videos.xml?channel_id=UCfQgsKhHjSyRLOp9mnffqVg"),
    ("Andy Galpin (Human Performance)", "https://www.youtube.com/feeds/videos.xml?channel_id=UCe3R2e3zYxWwIhMKV36Qhkw"),
    ("JB Morin (Biomechanics)", "https://jb-morin.net/feed/"),
]

# 板块 2: 智能可穿戴动向 (Fitbit/Whoop/Garmin/Apple/Oura)
INDUSTRY_FEEDS = [
    ("Fitbit (Google Blog)", "https://blog.google/products/fitbit/rss/"),
    ("Whoop (Buzzsprout)", "https://feeds.buzzsprout.com/712316.rss"),
    ("Whoop Podcast (Recovery Science)", "https://feeds.buzzsprout.com/230442.rss"),
    ("Suunto Journal", "https://www.suunto.com/en-gb/journal/rss/"),
    ("COROS Stories", "https://coros.com/stories/feed/"),
    ("Huawei Central", "https://www.huaweicentral.com/feed/"),
    ("Xiaomi Time", "https://xiaomitime.com/feed/"),
    ("Apple Newsroom (Health)", "https://www.apple.com/newsroom/rss-feed.rss"),
    ("Garmin Blog", "https://www.garmin.com/en-US/blog/feed/"),
    ("Garmin Health Blog", "https://www.garmin.com/en-US/blog/tag/garmin-health/feed/"),
    ("Oura Ring Blog", "https://ouraring.com/blog/feed/"),
    ("Oura Research Blog", "https://ouraring.com/blog/oura-in-research/feed/"),
    ("Polar Blog", "https://www.polar.com/blog/feed/"),
    ("Zepp Health (Huami)", "https://feed.businesswire.com/rss/home/?rss=G1QFDERJXkJeGVtYXw=="),
    ("DC Rainmaker (Wearable Tech)", "https://www.dcrainmaker.com/feed"),
    ("Google Research (Health & Bioscience)", "https://research.google/blog/rss/")
    # Note: Garmin Technology (Stress), Garmin Research Library, and Huawei Wearables Research 
    # are landing pages without native RSS feeds. They are best monitored via manual summary or 
    # a browser-based scraping tool like bird/browser-use.
]

RSS_FEEDS = {
    "bloggers": BLOGGER_FEEDS,
    "industry": INDUSTRY_FEEDS
}

# PubMed 顶刊列表 (已替换为中科院 1区/2区 体育学/运动科学类核心期刊)
PUBMED_JOURNALS = [
    # 中科院 1 区 (Q1) / 运动医学 (综合性，非手术)
    "British Journal of Sports Medicine",
    "Sports Medicine",
    "Journal of Sport and Health Science", # 上海体院神刊
    "The American Journal of Sports Medicine",
    "Scandinavian Journal of Medicine & Science in Sports",
    "Journal of Orthopaedic & Sports Physical Therapy",
    "Arthroscopy: The Journal of Arthroscopic & Related Surgery",
    "Sports Medicine - Open",
    "Exercise and Sport Sciences Reviews",
    "Knee Surgery, Sports Traumatology, Arthroscopy",
    
    # 中科院 2 区 (Q2) 及其他优秀期刊 / 运动生理学
    "Journal of Applied Physiology",
    "European Journal of Applied Physiology",
    "Journal of Strength and Conditioning Research",
    "Medicine and Science in Sports and Exercise",
    "Journal of Science and Medicine in Sport",
    "International Journal of Sports Physiology and Performance",
    "Journal of Sports Sciences",
    "Physical Therapy in Sport",
    "Clinical Journal of Sport Medicine",
    "International Journal of Sports Medicine",
    "Pediatric Exercise Science",
    "International Journal of Sport Nutrition and Exercise Metabolism",
    "International Journal of Behavioral Nutrition and Physical Activity",
    "BMC Sports Science, Medicine and Rehabilitation"
]

# --- 辅助函数 ---

def translate_text(text, target_lang='zh-CN', retries=3):
    """Google Translate Web API with simple retry logic"""
    if not text or target_lang == 'en': return text # Skip translation if target is English
    
    # 预处理：保持段落结构，但去除多余空白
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
                # 拼接翻译结果
                return "".join([x[0] for x in data[0] if x[0]])
        except Exception as e:
            if attempt == retries - 1:
                print(f"    ⚠️ Translation failed after {retries} attempts: {e}")
                return text # Fallback to original
            time.sleep(1)
            
    return text

def is_recent(entry_date_struct, days):
    """Check if date is within lookback period"""
    if not entry_date_struct: return False
    now = datetime.datetime.now(timezone.utc)
    try:
        # entry_date_struct usually is time.struct_time
        # convert to aware datetime
        pub_date = datetime.datetime(*entry_date_struct[:6], tzinfo=timezone.utc)
        delta = now - pub_date
        return delta.days < days
    except:
        return False # Fail safe

# 历史记录文件
HISTORY_FILE = os.path.join(os.path.dirname(__file__), 'processed_history.json')

def load_history():
    """Load processed links from history file"""
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                return set(json.load(f))
        except Exception as e:
            print(f"    ⚠️ Warning: Could not load history: {e}")
            return set()
    return set()

def save_history(history_set):
    """Save processed links to history file"""
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            json.dump(list(history_set), f, indent=2)
    except Exception as e:
        print(f"    ⚠️ Warning: Could not save history: {e}")

# --- 核心抓取 ---

def fetch_rss_feeds(days, history_set, disable_history=False, target_lang='zh-CN'):
    print("📡 正在抓取精选专家源 (RSS)...")
    content = {}
    new_links = set()
    
    for category, feeds in RSS_FEEDS.items():
        print(f"  📂 {category}")
        items = []
        for name, url in feeds:
            try:
                # Robust Fetching with User-Agent
                req = urllib.request.Request(url, headers={
                    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Accept': 'application/rss+xml, application/xml, text/xml, */*'
                })
                try:
                    with urllib.request.urlopen(req, timeout=15) as response:
                        xml_content = response.read()
                        feed = feedparser.parse(xml_content)
                except Exception as net_err:
                    print(f"    ⚠️ Network/Auth Error for {name}: {net_err} - Trying direct parse...")
                    feed = feedparser.parse(url) # Fallback

                if feed.bozo and feed.bozo_exception:
                    # Ignore common encoding errors if entries exist
                    if len(feed.entries) == 0:
                        print(f"    ⚠️ Feed Parse Error (BOZO) for {name}: {feed.bozo_exception}")
                        continue
                
                count = 0
                for entry in feed.entries:
                    if count >= ITEMS_PER_FEED: break
                    
                    try:
                        # Date Check
                        date_struct = getattr(entry, 'published_parsed', None) or getattr(entry, 'updated_parsed', None)
                        if not is_recent(date_struct, days): continue
                        
                        # Safe Link Parsing (Fix for Huberman/others)
                        link = getattr(entry, 'link', '')
                        if not link and hasattr(entry, 'links'):
                            for l in entry.links:
                                if l.get('rel') == 'alternate':
                                    link = l.get('href')
                                    break
                        
                        if not link:
                            # print(f"    ⚠️ Skipping entry with no link: {getattr(entry, 'title', 'No Title')[:30]}")
                            continue
                        
                        # Deduplication Check
                        if not disable_history and link in history_set:
                            # print(f"    ℹ️ Skipping (Already processed): {entry.title[:30]}...")
                            continue
                        
                        title = getattr(entry, 'title', 'No Title')
                        
                        summary = ""
                        if hasattr(entry, 'summary'): summary = entry.summary
                        elif hasattr(entry, 'description'): summary = entry.description
                        elif hasattr(entry, 'media_description'): summary = entry.media_description
                        
                        # 优先处理 YouTube 视频描述
                        if hasattr(entry, 'media_group'):
                            media_desc = entry.media_group.get('media_description', '')
                            if media_desc:
                                summary = media_desc
                        
                        # Clean HTML for translation
                        clean_summary = re.sub(r'<[^>]+>', ' ', summary)
                        clean_summary = " ".join(clean_summary.split())[:500] 
                        
                        print(f"    Processing: {title[:30]}...")
                        title_zh = translate_text(title, target_lang=target_lang)
                        summary_zh = translate_text(clean_summary, target_lang=target_lang)
                        
                        items.append({
                            'title': title_zh,
                            'orig_title': title,
                            'link': link,
                            'summary': summary_zh,
                            'orig_summary': summary, # Store original for filtering
                            'source': name
                        })
                        new_links.add(link)
                        count += 1
                        
                    except Exception as e:
                        print(f"    ⚠️ Error processing entry from {name}: {e}")
                        continue
            except Exception as e:
                print(f"    ⚠️ Error fetching {name}: {e}")
        
        if items: content[category] = items
        
    return content, new_links

def fetch_pubmed_abstracts(days, history_set, disable_history=False, target_lang='zh-CN'):
    print(f"📚 正在深度抓取 PubMed 顶刊论文 (Last {days} days)...")
    
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    
    # --- PubMed Blocklist (Exclude Surgery/Animals/Clinical Orthopedics) ---
    PUBMED_BLOCKLIST = [
        # 动物实验
        "rat", "rats", "mouse", "mice", "murine", "animal", "porcine", "cadaver", "cadaveric", "vitro",
        # 外科手术
        "surgery", "surgical", "reconstruction", "arthroscopy", "arthroplasty", "graft", "implant", "prosthesis",
        "bankart", "remplissage", "labral", "labrum", "meniscus", "meniscal",
        "ligament", "acl", "pcl", "mcl", "lcl", "ucl", "anterior cruciate", "posterior cruciate",
        "rotator cuff", "tendon repair", "suture", "anchor", "fixation",
        "cartilage repair", "cartilage restoration", "osteotomy", "osteochondral",
        "fracture", "dislocation", "instability",
        # 肿瘤
        "cancer", "chemotherapy", "tumor", "metastasis", "oncology",
        # 临床骨科
        "revision", "reoperation", "complication rate", "patient-reported outcome",
        "letter to the editor", "response", "reply", "erratum", "corrigendum"
    ]
    pubmed_block_pattern = re.compile(
        r'\b(' + '|'.join(map(re.escape, PUBMED_BLOCKLIST)) + r')\b',
        re.IGNORECASE
    )
    
    # 1. Search
    journal_query = " OR ".join([f'"{j}"[Journal]' for j in PUBMED_JOURNALS])
    # Add date filter
    query = f'({journal_query}) AND ("last {days} days"[dp])'
    
    search_url = f"{base_url}/esearch.fcgi?db=pubmed&term={urllib.parse.quote(query)}&retmode=json&retmax={RETMAX_PUBMED}"
    
    new_links = set()
    
    try:
        req = urllib.request.Request(search_url)
        with urllib.request.urlopen(req) as r:
            data = json.loads(r.read().decode('utf-8'))
            id_list = data.get('esearchresult', {}).get('idlist', [])
            
        if not id_list:
            print("    ℹ️ 没有发现新论文")
            return [], new_links
        
        # Filter IDs based on history (link construction: https://pubmed.ncbi.nlm.nih.gov/{pmid}/)
        unique_id_list = []
        for pmid in id_list:
            link = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
            if not disable_history and link in history_set:
                continue
            unique_id_list.append(pmid)
            
        if not unique_id_list:
             print("    ℹ️ 所有新论文均已处理过。")
             return [], new_links

        print(f"    🔍 发现 {len(unique_id_list)} 篇新论文 (总数 {len(id_list)})，正在解析摘要...")
        
        # 2. Fetch Details (XML)
        ids = ",".join(unique_id_list)
        fetch_url = f"{base_url}/efetch.fcgi?db=pubmed&id={ids}&retmode=xml"
        
        req = urllib.request.Request(fetch_url)
        papers = []
        with urllib.request.urlopen(req) as r:
            tree = ET.fromstring(r.read())
            
            for article in tree.findall(".//PubmedArticle"):
                try:
                    # Basic Info
                    title = article.findtext(".//ArticleTitle") or "No Title"
                    journal = article.findtext(".//Journal/Title") or "Unknown Journal"
                    pmid = article.findtext(".//PMID")
                    if not pmid: continue
                    link = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
                    
                    # Abstract Parsing (Structured)
                    abstract_parts = []
                    abstract_texts = article.findall(".//AbstractText")
                    
                    if abstract_texts:
                        for elem in abstract_texts:
                            label = elem.get('Label') # e.g., BACKGROUND, METHODS, RESULTS
                            text = elem.text
                            if not text: continue
                            
                            if label:
                                abstract_parts.append(f"**{label.title()}**: {text}")
                            else:
                                abstract_parts.append(text)
                        full_abstract = "\n\n".join(abstract_parts)
                    else:
                        full_abstract = "No abstract available."
                    
                    
                    # --- Blocklist Check ---
                    text_to_check = (title + " " + full_abstract).lower()
                    if pubmed_block_pattern.search(text_to_check):
                        print(f"    🚫 Blocked (Topic): {title[:50]}...")
                        # Add to history to prevent re-fetching
                        new_links.add(link) 
                        continue
                        
                    # Translation
                    print(f"    📄 Translating: {title[:30]}...")
                    title_zh = translate_text(title, target_lang=target_lang)
                    # Translate abstract paragraph by paragraph to maintain structure
                    abstract_zh_parts = []
                    for part in abstract_parts:
                        if part.startswith("**"):
                            # Handle labeled parts: "**Methods**: content"
                            split_idx = part.find(": ")
                            if split_idx != -1:
                                label_part = part[:split_idx+2]
                                content_part = part[split_idx+2:]
                                abstract_zh_parts.append(f"{label_part}{translate_text(content_part, target_lang=target_lang)}")
                            else:
                                abstract_zh_parts.append(translate_text(part, target_lang=target_lang))
                        else:
                            abstract_zh_parts.append(translate_text(part, target_lang=target_lang))
                    
                    abstract_zh = "\n\n".join(abstract_zh_parts) if abstract_zh_parts else translate_text(full_abstract, target_lang=target_lang)
                    
                    papers.append({
                        'title': title_zh,
                        'orig_title': title,
                        'source': journal,
                        'link': link,
                        'summary': abstract_zh
                    })
                    new_links.add(link)
                    
                except Exception as e:
                    print(f"    ⚠️ Error parsing paper: {e}")
                    continue
                    
        return papers, new_links
        
    except Exception as e:
        print(f"    ⚠️ PubMed Search Error: {e}")
        return [], new_links

# --- Markdown & Notion ---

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
    # Fallback to English if not found, unless it's explicitly zh-CN
    return LOCALIZATION.get(lang, LOCALIZATION["en"])

def generate_markdown(rss_data, pubmed_data, target_lang='zh-CN'):
    loc = get_loc(target_lang)
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    md_lines = []
    
    md_lines.append(f"# {loc['title_prefix']} {today}")
    md_lines.append(f"{loc['subtitle']}")
    md_lines.append("")
    
    # 1. 我喜欢的博主的动向
    md_lines.append(loc['section1'])
    md_lines.append("")
    
    blogger_items = rss_data.get("bloggers", [])
    if blogger_items:
        for item in blogger_items:
            md_lines.append(f"### {item['title']}")
            md_lines.append(f"{loc['source_label']} {item['source']} | {loc['original_link']}({item['link']})")
            md_lines.append("")
            md_lines.append(f"> {item['summary']}")
            md_lines.append("")
            md_lines.append("---")
            md_lines.append("")
    else:
        md_lines.append(loc['no_update_today'])
        md_lines.append("")

    # 2. 行业动向
    md_lines.append(loc['section2'])
    md_lines.append("")
    
    industry_items = rss_data.get("industry", [])
    
    # 关键词过滤 (仅保留运动健康相关)
    # 关键词过滤 (仅保留运动健康相关)
    POSITIVE_KEYWORDS = [
        "health", "fitness", "sport", "run", "running", "swim", "cycle", "cycling", "ride", 
        "train", "training", "exercise", "workout", "sleep", "recovery", "rest",
        "heart", "hrv", "pulse", "oxygen", "blood", "glucose", "monitor", "vital", "stress",
        "watch", "smartwatch", "band", "ring", "wearable", "tracker", 
        "coach", "athlete", "marathon", "triathlon",
        "muscle", "cardio", "aerobic", "anaerobic", "vo2", "calorie", "step", "activity",
        "motion", "movement", "wellness", "physio", "biometric", "body",
        "metabolic", "metabolism", "altitude", "acclimation", "heat", "cold"
    ]
    
    # 必须包含的科研/硬核关键词 (User Request: Focus on Research & Technical Blogs)
    RESEARCH_KEYWORDS = [
        "research", "study", "science", "scientist", "clinical", "publication", "paper", "journal",
        "algorithm", "validation", "whitepaper", "engineering", "technology", "tech", "lab", 
        "measure", "accuracy", "biomarker", "sensor", "data", "analysis", "insight", "review",
        "deep dive", "explained", "how it works", "behind the scenes", "validity", "reliability",
        "testing", "beta", "update", "feature", "metric", "physiology",
        "ai", "artificial intelligence", "machine learning", "neural network", "deep learning", "model",
        # 可穿戴设备研究专用词
        "strain", "readiness", "load", "trend", "score", "stage", "zone", "baseline",
        "track", "detect", "predict", "alert", "notification", "insight", "optimize",
        "sleep architecture", "circadian", "rem", "deep sleep", "light sleep",
        "resting heart rate", "respiratory rate", "spo2", "temperature", "skin temp"
    ]
    
    # 受信任的厂商官方博客 (对这些源放宽过滤要求)
    TRUSTED_SOURCES = [
        "garmin", "oura", "polar", "fitbit", "whoop", "dc rainmaker",
        "google", "apple", "suunto", "coros", "huawei", "xiaomi", "zepp"
    ]
    
    NEGATIVE_KEYWORDS = [
        "shareholder", "dividend", "financial results", "quarterly", "revenue", "profit",
        "phone", "phones", "smartphone", "smartphones", "mobile", "mobiles", "5g", "snapdragon",
        "camera", "cameras", "lens", "lenses", "laptop", "laptops", "notebook", "notebooks", "tablet",
        "tv", "tvs", "television", "televisions", "projector",
        "car", "cars", "automotive", "auto", "vehicle", "vehicles", "ev", "autonomous",
        "headphone", "headphones", "earbud", "earbuds", "speaker", "soundbar",
        "movie", "movies", "cinema", "film", "films", "motion picture",
        "video game", "gaming", "console", "consoles", "playstation", "xbox", "nintendo",
        "music", "album", "song", "songs", "artist", "artists", "award", "awards",
        "investment", "stock", "stocks", "discount", "bundle", "clearance", "sale", "sales",
        "aviation", "cockpit", "flight", "pilot",  # Garmin Aviation
        "marathon training", "training plan", "join our", "program", # Generic Training Plans
        "leaks", "rumor", "render", "concept" # Tech blogs rumors
    ]
    
    # Pre-compile regex for negative keywords (Word Boundary check)
    negative_pattern = re.compile(
        r'\b(' + '|'.join(map(re.escape, NEGATIVE_KEYWORDS)) + r')\b',
        re.IGNORECASE
    )
    
    filtered_industry_items = []
    
    for item in industry_items:
        # CRITICAL FIX: Use original English text for filtering
        text_to_check = (item.get('orig_title', '') + " " + item.get('orig_summary', '')).lower()
        if not text_to_check.strip():
             text_to_check = (item['title'] + " " + item['summary']).lower() # Fallback
        
        # 获取源名称用于白名单检查
        source_name = item.get('source', '').lower()
        is_trusted_source = any(ts in source_name for ts in TRUSTED_SOURCES)
        
        # 1. 必须包含至少一个普通关键词 (Topic)
        has_positive = any(pk in text_to_check for pk in POSITIVE_KEYWORDS)
        
        # 2. 必须包含至少一个科研/硬核关键词 (Depth)
        has_research = any(rk in text_to_check for rk in RESEARCH_KEYWORDS)

        # 3. 不能包含任何负面关键词
        has_negative = bool(negative_pattern.search(text_to_check))
        
        # 豁免逻辑：对受信任源放宽深度要求
        STRONG_KEYWORDS = ["validation", "accuracy", "algorithm", "whitepaper"]
        has_strong = any(sk in text_to_check for sk in STRONG_KEYWORDS)
        
        if has_negative and not has_strong:
            is_relevant = False
        else:
            # 核心逻辑升级:
            # - 受信任源: 只要有 Topic 关键词即可 (放宽 Depth 要求)
            # - 其他源: 必须同时有 Topic + Depth
            if is_trusted_source:
                is_relevant = has_positive  # 受信任源放宽: 只需 Topic
            else:
                is_relevant = has_positive and (has_research or has_strong)
            
        if is_relevant:
            filtered_industry_items.append(item)
        else:
            print(f"    ❌ Rejected: {item.get('orig_title', item['title'])[:30]}... (Pos:{has_positive}, Res:{has_research}, Str:{has_strong}, Trusted:{is_trusted_source})")
    
    if filtered_industry_items:
        for item in filtered_industry_items:
            # title 和 summary 已在 fetch_rss_feeds() 中翻译过，无需再次调用
            title = item['title']
            summary = item['summary']
            
            md_lines.append(f"### {title}")
            md_lines.append(f"{loc['source_label']} {item['source']} | {loc['original_link']}({item['link']})")
            md_lines.append("")
            md_lines.append(f"> {summary}")
            md_lines.append("")
            md_lines.append("---")
            md_lines.append("")
    else:
        md_lines.append(loc['no_update_today'])
        md_lines.append("")

    # 3. 科研进展
    md_lines.append(loc['section3'])
    md_lines.append("")
    
    if pubmed_data:
        for paper in pubmed_data:
            md_lines.append(f"### {paper['title']}")
            md_lines.append(f"{loc['journal_label']} *{paper['source']}* | {loc['original_link']}({paper['link']})")
            md_lines.append("")
            md_lines.append(paper['summary'])
            md_lines.append("")
            md_lines.append("---")
            md_lines.append("")
    else:
        md_lines.append(loc['no_papers_today'])
        md_lines.append("")
            
    return "\n".join(md_lines)

def parse_markdown_to_notion_blocks(markdown_text):
    """
    Improved Markdown parser for Notion blocks.
    Handles headers, bold, links, and paragraphs.
    """
    blocks = []
    lines = markdown_text.split('\n')
    
    current_paragraph = []
    
    for line in lines:
        line = line.rstrip() # keep leading spaces if needed, but remove trailing
        
        # If empty line, flush paragraph
        if not line:
            if current_paragraph:
                text_content = "\n".join(current_paragraph)
                blocks.append({
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {"rich_text": parse_rich_text(text_content)}
                })
                current_paragraph = []
            continue
            
        # Check for Headers or Divider
        if line.startswith("# ") or line.startswith("## ") or line.startswith("### ") or line.startswith("---"):
            # Flush previous paragraph first
            if current_paragraph:
                text_content = "\n".join(current_paragraph)
                blocks.append({
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {"rich_text": parse_rich_text(text_content)}
                })
                current_paragraph = []
                
            if line.startswith("# "):
                pass # Main title skipped
            elif line.startswith("## "):
                blocks.append({"object": "block", "type": "heading_2", "heading_2": {"rich_text": parse_rich_text(line[3:])}})
            elif line.startswith("### "):
                blocks.append({"object": "block", "type": "heading_3", "heading_3": {"rich_text": parse_rich_text(line[4:])}})
            elif line.startswith("---"):
                blocks.append({"object": "block", "type": "divider", "divider": {}})
        
        elif line.startswith("> "):
            # Blockquote
             if current_paragraph:
                text_content = "\n".join(current_paragraph)
                blocks.append({"object": "block", "type": "paragraph", "paragraph": {"rich_text": parse_rich_text(text_content)}})
                current_paragraph = []
             blocks.append({"object": "block", "type": "quote", "quote": {"rich_text": parse_rich_text(line[2:])}})
        
        else:
            # Accumulate paragraph lines
            current_paragraph.append(line)
            
    # Flush remaining
    if current_paragraph:
        text_content = "\n".join(current_paragraph)
        blocks.append({
            "object": "block",
            "type": "paragraph",
            "paragraph": {"rich_text": parse_rich_text(text_content)}
        })

    return blocks

def parse_rich_text(text):
    """
    Parses **bold** and [link](url).
    """
    parts = []
    # Regex for [text](url)
    link_pattern = re.compile(r'\[([^\]]+)\]\((http[^\)]+)\)')
    # Regex for **bold**
    bold_pattern = re.compile(r'\*\*([^\*]+)\*\*')
    
    # We will split by links first, then process bold inside non-link parts
    last_idx = 0
    for match in link_pattern.finditer(text):
        pre_text = text[last_idx:match.start()]
        if pre_text:
            parts.extend(process_bold(pre_text, bold_pattern))
            
        link_text = match.group(1)
        link_url = match.group(2)
        parts.append({
            "type": "text",
            "text": {"content": link_text, "link": {"url": link_url}}
        })
        last_idx = match.end()
        
    if last_idx < len(text):
        parts.extend(process_bold(text[last_idx:], bold_pattern))
        
    return parts

def process_bold(text, pattern):
    results = []
    last_idx = 0
    for match in pattern.finditer(text):
        pre = text[last_idx:match.start()]
        if pre: results.append({"type": "text", "text": {"content": pre}})
        
        bold_content = match.group(1)
        results.append({
            "type": "text",
            "text": {"content": bold_content},
            "annotations": {"bold": True}
        })
        last_idx = match.end()
        
    if last_idx < len(text):
        results.append({"type": "text", "text": {"content": text[last_idx:]}})
    return results

def sync_to_notion(blocks, token, page_id):
    if not token or not page_id:
        print("ℹ️ Notion Token 或 Page ID 未设置，跳过上传。")
        print("   (请设置环境变量 NOTION_TOKEN 和 NOTION_PAGE_ID 在 setup_cron.sh 中)")
        return

    print("🔄 同步到 Notion...")
    
    def notion_request(endpoint, data, method="POST"):
        url = f"https://api.notion.com/v1/{endpoint}"
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Notion-Version": "2022-06-28"
        }
        try:
            req = urllib.request.Request(url, data=json.dumps(data).encode('utf-8'), headers=headers, method=method)
            with urllib.request.urlopen(req) as response:
                return json.loads(response.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            print(f"   ❌ Notion API Error: {e.code} - {e.read().decode('utf-8')}")
            return None

    # 1. Create Page
    today_title = f"🧬 运动科学日报 (Research Grade) - {datetime.datetime.now().strftime('%Y-%m-%d')}"
    resp = notion_request("pages", {
        "parent": {"page_id": page_id},
        "properties": {"title": {"title": [{"text": {"content": today_title}}]}}
    })
    
    if not resp: return
    new_page_id = resp['id']
    
    # 2. Upload in batches
    batch_size = 90
    for i in range(0, len(blocks), batch_size):
        batch = blocks[i:i+batch_size]
        notion_request(f"blocks/{new_page_id}/children", {"children": batch}, method="PATCH")
        print(f"   已上传 {len(batch)} 个区块...")
        
    print(f"✨ 同步完成！页面: https://notion.so/{new_page_id.replace('-', '')}")

def sync_to_feishu(md_content, filename, target_lang='zh-CN'):
    loc = get_loc(target_lang)
    print("🔄 同步到 飞书 (Feishu) 云文档...")
    APP_ID = "cli_a92ba73924f8dbb5"
    APP_SECRET = "Z8fbarryanAbfmPDDXJYojzF0DjbawnE"
    CHAT_ID = "oc_06cd84bed42a7680e086c67e2971018f"
    
    # 1. Auth Token
    token_url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
    data = json.dumps({"app_id": APP_ID, "app_secret": APP_SECRET}).encode('utf-8')
    req = urllib.request.Request(token_url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as response:
            token = json.loads(response.read().decode('utf-8')).get("tenant_access_token")
    except Exception as e:
        print(f"❌ Feishu Token Error: {e}")
        return

    headers = {
        "Authorization": f"Bearer {token}",
    }

    # 2. Get Root Folder Token (or use a predefined one)
    try:
        root_res = urllib.request.urlopen(urllib.request.Request("https://open.feishu.cn/open-apis/drive/explorer/v2/root_folder/meta", headers=headers))
        folder_token = json.loads(root_res.read().decode('utf-8'))['data']['token']
    except Exception as e:
        print(f"❌ Feishu Root Folder Error: {e}")
        return

    # 3. Upload Markdown File
    file_bytes = md_content.encode('utf-8')
    boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
    
    # Construct multipart form data
    body = (
        f"--{boundary}\r\n"
        f"Content-Disposition: form-data; name=\"file_name\"\r\n\r\n"
        f"{filename}\r\n"
        f"--{boundary}\r\n"
        f"Content-Disposition: form-data; name=\"parent_type\"\r\n\r\n"
        f"explorer\r\n"
        f"--{boundary}\r\n"
        f"Content-Disposition: form-data; name=\"parent_node\"\r\n\r\n"
        f"{folder_token}\r\n"
        f"--{boundary}\r\n"
        f"Content-Disposition: form-data; name=\"size\"\r\n\r\n"
        f"{len(file_bytes)}\r\n"
        f"--{boundary}\r\n"
        f"Content-Disposition: form-data; name=\"file\"; filename=\"{filename}\"\r\n"
        f"Content-Type: text/plain\r\n\r\n"
    ).encode('utf-8') + file_bytes + f"\r\n--{boundary}--\r\n".encode('utf-8')

    upload_req = urllib.request.Request("https://open.feishu.cn/open-apis/drive/v1/files/upload_all", data=body)
    upload_req.add_header('Authorization', f'Bearer {token}')
    upload_req.add_header('Content-Type', f'multipart/form-data; boundary={boundary}')
    
    try:
        with urllib.request.urlopen(upload_req) as response:
            upload_data = json.loads(response.read().decode('utf-8'))
            file_token = upload_data['data']['file_token']
    except Exception as e:
        print(f"❌ Feishu Upload Error: {e}")
        return

    # 4. Import Task to Docx
    import_data = json.dumps({
        "file_extension": "md",
        "file_token": file_token,
        "type": "docx",
        "point": {
            "mount_type": 1,
            "mount_key": folder_token
        }
    }).encode('utf-8')
    import_req = urllib.request.Request("https://open.feishu.cn/open-apis/drive/v1/import_tasks", data=import_data)
    import_req.add_header('Authorization', f'Bearer {token}')
    import_req.add_header('Content-Type', 'application/json')
    
    try:
        with urllib.request.urlopen(import_req) as response:
            ticket = json.loads(response.read().decode('utf-8'))['data']['ticket']
    except Exception as e:
        print(f"❌ Feishu Import Create Error: {e}")
        return

    # 5. Wait for Import Completion
    import_url = ""
    for _ in range(15):
        import_res_req = urllib.request.Request(f"https://open.feishu.cn/open-apis/drive/v1/import_tasks/{ticket}", headers=headers)
        try:
            with urllib.request.urlopen(import_res_req) as response:
                res_data = json.loads(response.read().decode('utf-8'))
                job_status = res_data.get('data', {}).get('result', {}).get('job_status')
                if job_status == 0:
                    import_url = res_data['data']['result']['url']
                    break
                elif job_status != 1 and job_status != 2: # 1, 2 are running statuses
                     print(f"❌ Feishu Import Failed: {res_data}")
                     return
        except Exception as e:
            print(f"❌ Feishu Import Status Error: {e}")
        time.sleep(2)
        
    if not import_url:
        print("❌ Feishu Import Timeout")
        return

    # 6. Send Card to Chat
    send_url = "https://open.feishu.cn/open-apis/im/v1/messages?receive_id_type=chat_id"
    card = {
        "config": {"wide_screen_mode": True},
        "header": {
            "title": {"tag": "plain_text", "content": f"{loc['feishu_card_title']}{filename}"},
            "template": "blue"
        },
        "elements": [
            {
                "tag": "action",
                "actions": [{
                    "tag": "button",
                    "text": {"tag": "plain_text", "content": loc['feishu_card_button']},
                    "url": import_url,
                    "type": "primary"
                }]
            }
        ]
    }
    msg_data = json.dumps({"receive_id": CHAT_ID, "msg_type": "interactive", "content": json.dumps(card)}).encode('utf-8')
    req_msg = urllib.request.Request(send_url, data=msg_data)
    req_msg.add_header('Authorization', f'Bearer {token}')
    req_msg.add_header('Content-Type', 'application/json')
    try: 
        urllib.request.urlopen(req_msg)
        print(f"✨ 飞书云文档同步完成！文档链接: {import_url}")
    except Exception as e: 
        print(f"❌ Feishu Send Message Error: {e}")

# --- 主程序 ---

def main():
    parser = argparse.ArgumentParser(description="Sports Science Daily Crawler")
    parser.add_argument("--days", type=int, default=7, help="Lookback days for new content (default: 7)")
    parser.add_argument("--no-history", action="store_true", help="Disable history checking (fetching all items)")
    parser.add_argument("--no-bloggers", action="store_true", help="Skip blogger feeds section")
    parser.add_argument("--lang", type=str, default="zh-CN", help="Target language for output (e.g., zh-CN, en, es)")
    args = parser.parse_args()
    
    loc = get_loc(args.lang)
    
    print(f"🚀 启动运动科学爬虫 V3.2 (Language: {args.lang}) - Lookback: {args.days} days")
    
    history_set = load_history()
    print(f"📚 已加载 {len(history_set)} 条历史记录")
    
    rss_data, rss_new_links = fetch_rss_feeds(args.days, history_set, args.no_history, target_lang=args.lang)
    if args.no_bloggers:
        rss_data.pop('bloggers', None)
    pubmed_data, pubmed_new_links = fetch_pubmed_abstracts(args.days, history_set, args.no_history, target_lang=args.lang)
    
    # 检查是否有新内容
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
    
    # Feishu Sync
    sync_to_feishu(md_content, filename, target_lang=args.lang)
    
    # Update History
    if not args.no_history:
        history_set.update(rss_new_links)
        history_set.update(pubmed_new_links)
        save_history(history_set)
        print(loc["cli_history_update"].format(new=total_new, total=len(history_set)))

if __name__ == "__main__":
    main()
