import datetime
import re
from src.translator import get_loc

def _sort_newest_first(items):
    """Sort items by date field, newest first. Items without dates go to the end."""
    return sorted(items, key=lambda x: x.get('date', ''), reverse=True)

def generate_markdown(rss_data, pubmed_data, target_lang='zh-CN'):
    loc = get_loc(target_lang)
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    md_lines = []
    
    md_lines.append(f"# {loc['title_prefix']} {today}")
    md_lines.append(f"{loc['subtitle']}")
    md_lines.append("")
    
    # 1. Blogger Updates
    md_lines.append(loc['section1'])
    md_lines.append("")
    
    blogger_items = _sort_newest_first(rss_data.get("bloggers", []))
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

    # 2. Industry News
    md_lines.append(loc['section2'])
    md_lines.append("")
    
    industry_items = rss_data.get("industry", [])
    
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
    
    RESEARCH_KEYWORDS = [
        "research", "study", "science", "scientist", "clinical", "publication", "paper", "journal",
        "algorithm", "validation", "whitepaper", "engineering", "technology", "tech", "lab", 
        "measure", "accuracy", "biomarker", "sensor", "data", "analysis", "insight", "review",
        "deep dive", "explained", "how it works", "behind the scenes", "validity", "reliability",
        "testing", "beta", "update", "feature", "metric", "physiology",
        "ai", "artificial intelligence", "machine learning", "neural network", "deep learning", "model",
        "strain", "readiness", "load", "trend", "score", "stage", "zone", "baseline",
        "track", "detect", "predict", "alert", "notification", "insight", "optimize",
        "sleep architecture", "circadian", "rem", "deep sleep", "light sleep",
        "resting heart rate", "respiratory rate", "spo2", "temperature", "skin temp"
    ]
    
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
        "aviation", "cockpit", "flight", "pilot",
        "marathon training", "training plan", "join our", "program",
        "leaks", "rumor", "render", "concept"
    ]
    
    negative_pattern = re.compile(
        r'\b(' + '|'.join(map(re.escape, NEGATIVE_KEYWORDS)) + r')\b',
        re.IGNORECASE
    )
    
    filtered_industry_items = []
    
    for item in industry_items:
        text_to_check = (item.get('orig_title', '') + " " + item.get('orig_summary', '')).lower()
        if not text_to_check.strip():
             text_to_check = (item['title'] + " " + item['summary']).lower()
        
        source_name = item.get('source', '').lower()
        is_trusted_source = any(ts in source_name for ts in TRUSTED_SOURCES)
        
        has_positive = any(pk in text_to_check for pk in POSITIVE_KEYWORDS)
        has_research = any(rk in text_to_check for rk in RESEARCH_KEYWORDS)
        has_negative = bool(negative_pattern.search(text_to_check))
        
        STRONG_KEYWORDS = ["validation", "accuracy", "algorithm", "whitepaper"]
        has_strong = any(sk in text_to_check for sk in STRONG_KEYWORDS)
        
        if has_negative and not has_strong:
            is_relevant = False
        else:
            if is_trusted_source:
                is_relevant = has_positive
            else:
                is_relevant = has_positive and (has_research or has_strong)
            
        if is_relevant:
            filtered_industry_items.append(item)
        else:
            print(f"    ❌ Rejected: {item.get('orig_title', item['title'])[:30]}... (Pos:{has_positive}, Res:{has_research}, Str:{has_strong}, Trusted:{is_trusted_source})")
    
    if filtered_industry_items:
        filtered_industry_items = _sort_newest_first(filtered_industry_items)
        for item in filtered_industry_items:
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

    # 3. PubMed Data
    md_lines.append(loc['section3'])
    md_lines.append("")
    
    if pubmed_data:
        pubmed_data = _sort_newest_first(pubmed_data)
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
