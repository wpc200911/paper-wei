import urllib.request
import urllib.error
import urllib.parse
import json
import datetime
import re

def parse_markdown_to_notion_blocks(markdown_text):
    """
    Improved Markdown parser for Notion blocks.
    Handles headers, bold, links, and paragraphs.
    """
    blocks = []
    lines = markdown_text.split('\n')
    
    current_paragraph = []
    
    for line in lines:
        line = line.rstrip() 
        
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
            
        if line.startswith("# ") or line.startswith("## ") or line.startswith("### ") or line.startswith("---"):
            if current_paragraph:
                text_content = "\n".join(current_paragraph)
                blocks.append({
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {"rich_text": parse_rich_text(text_content)}
                })
                current_paragraph = []
                
            if line.startswith("# "):
                pass 
            elif line.startswith("## "):
                blocks.append({"object": "block", "type": "heading_2", "heading_2": {"rich_text": parse_rich_text(line[3:])}})
            elif line.startswith("### "):
                blocks.append({"object": "block", "type": "heading_3", "heading_3": {"rich_text": parse_rich_text(line[4:])}})
            elif line.startswith("---"):
                blocks.append({"object": "block", "type": "divider", "divider": {}})
        
        elif line.startswith("> "):
             if current_paragraph:
                text_content = "\n".join(current_paragraph)
                blocks.append({"object": "block", "type": "paragraph", "paragraph": {"rich_text": parse_rich_text(text_content)}})
                current_paragraph = []
             blocks.append({"object": "block", "type": "quote", "quote": {"rich_text": parse_rich_text(line[2:])}})
        
        else:
            current_paragraph.append(line)
            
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
    link_pattern = re.compile(r'\[([^\]]+)\]\((http[^\)]+)\)')
    bold_pattern = re.compile(r'\*\*([^\*]+)\*\*')
    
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

