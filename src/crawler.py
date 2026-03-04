import urllib.request
import urllib.parse
import json
import feedparser
import re
import datetime
import xml.etree.ElementTree as ET
from datetime import timezone

from src.config import RSS_FEEDS, ITEMS_PER_FEED, RETMAX_PUBMED, PUBMED_JOURNALS, PUBMED_BLOCKLIST
from src.translator import translate_text

# Pre-compile the PubMed blocklist pattern
pubmed_block_pattern = re.compile(
    r'\b(' + '|'.join(map(re.escape, PUBMED_BLOCKLIST)) + r')\b',
    re.IGNORECASE
)

def is_recent(entry_date_struct, days):
    """Check if date is within lookback period"""
    if not entry_date_struct: return False
    now = datetime.datetime.now(timezone.utc)
    try:
        pub_date = datetime.datetime(*entry_date_struct[:6], tzinfo=timezone.utc)
        delta = now - pub_date
        return delta.days < days
    except:
        return False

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
                    if len(feed.entries) == 0:
                        print(f"    ⚠️ Feed Parse Error (BOZO) for {name}: {feed.bozo_exception}")
                        continue
                
                count = 0
                for entry in feed.entries:
                    if count >= ITEMS_PER_FEED: break
                    
                    try:
                        date_struct = getattr(entry, 'published_parsed', None) or getattr(entry, 'updated_parsed', None)
                        if not is_recent(date_struct, days): continue
                        
                        # Capture ISO date for sorting
                        try:
                            entry_date = datetime.datetime(*date_struct[:6], tzinfo=timezone.utc).isoformat()
                        except:
                            entry_date = ''
                        
                        link = getattr(entry, 'link', '')
                        if not link and hasattr(entry, 'links'):
                            for l in entry.links:
                                if l.get('rel') == 'alternate':
                                    link = l.get('href')
                                    break
                        
                        if not link: continue
                        
                        if not disable_history and link in history_set:
                            continue
                        
                        title = getattr(entry, 'title', 'No Title')
                        
                        summary = ""
                        if hasattr(entry, 'summary'): summary = entry.summary
                        elif hasattr(entry, 'description'): summary = entry.description
                        elif hasattr(entry, 'media_description'): summary = entry.media_description
                        
                        if hasattr(entry, 'media_group'):
                            media_desc = entry.media_group.get('media_description', '')
                            if media_desc:
                                summary = media_desc
                        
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
                            'orig_summary': summary,
                            'source': name,
                            'date': entry_date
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
    
    # 1. Search
    journal_query = " OR ".join([f'"{j}"[Journal]' for j in PUBMED_JOURNALS])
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
                    title = article.findtext(".//ArticleTitle") or "No Title"
                    journal = article.findtext(".//Journal/Title") or "Unknown Journal"
                    pmid = article.findtext(".//PMID")
                    if not pmid: continue
                    link = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
                    
                    # Parse PubDate for sorting
                    pub_date_node = article.find(".//PubDate")
                    if pub_date_node is not None:
                        y = pub_date_node.findtext('Year') or '2000'
                        m = pub_date_node.findtext('Month') or '01'
                        d = pub_date_node.findtext('Day') or '01'
                        # Month may be text like 'Mar'
                        try:
                            m_int = int(m)
                        except ValueError:
                            try:
                                m_int = list(datetime.date(2000, i, 1).strftime('%b') for i in range(1,13)).index(m[:3].title()) + 1
                            except:
                                m_int = 1
                        try:
                            paper_date = datetime.datetime(int(y), m_int, int(d), tzinfo=timezone.utc).isoformat()
                        except:
                            paper_date = f"{y}-{m_int:02d}-{int(d):02d}T00:00:00+00:00"
                    else:
                        paper_date = ''
                    
                    abstract_parts = []
                    abstract_texts = article.findall(".//AbstractText")
                    
                    if abstract_texts:
                        for elem in abstract_texts:
                            label = elem.get('Label') 
                            text = elem.text
                            if not text: continue
                            
                            if label:
                                abstract_parts.append(f"**{label.title()}**: {text}")
                            else:
                                abstract_parts.append(text)
                        full_abstract = "\n\n".join(abstract_parts)
                    else:
                        full_abstract = "No abstract available."
                    
                    # Blocklist Check
                    text_to_check = (title + " " + full_abstract).lower()
                    if pubmed_block_pattern.search(text_to_check):
                        print(f"    🚫 Blocked (Topic): {title[:50]}...")
                        new_links.add(link) 
                        continue
                        
                    print(f"    📄 Translating: {title[:30]}...")
                    title_zh = translate_text(title, target_lang=target_lang)
                    
                    abstract_zh_parts = []
                    for part in abstract_parts:
                        if part.startswith("**"):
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
                        'summary': abstract_zh,
                        'date': paper_date
                    })
                    new_links.add(link)
                    
                except Exception as e:
                    print(f"    ⚠️ Error parsing paper: {e}")
                    continue
                    
        return papers, new_links
        
    except Exception as e:
        print(f"    ⚠️ PubMed Search Error: {e}")
        return [], new_links
