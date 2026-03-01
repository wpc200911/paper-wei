import os
import requests
import json
import glob
from requests.exceptions import RequestException
from dotenv import load_dotenv

load_dotenv()

APP_ID = os.getenv("FEISHU_APP_ID")
APP_SECRET = os.getenv("FEISHU_APP_SECRET")
RECEIVE_ID = os.getenv("FEISHU_RECEIVE_ID")

def get_tenant_access_token():
    url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
    payload = {
        "app_id": APP_ID,
        "app_secret": APP_SECRET
    }
    response = requests.post(url, json=payload)
    response.raise_for_status()
    data = response.json()
    if data.get("code") != 0:
        raise Exception(f"Failed to get token: {data}")
    return data.get("tenant_access_token")

def send_text_message(token, receive_id, text_content):
    url = "https://open.feishu.cn/open-apis/im/v1/messages?receive_id_type=open_id"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "receive_id": receive_id,
        "msg_type": "text",
        "content": json.dumps({
            "text": text_content
        })
    }
    
    response = requests.post(url, headers=headers, json=payload)
    return response.json()

if __name__ == "__main__":
    if not all([APP_ID, APP_SECRET, RECEIVE_ID]):
        print("❌ 错误：缺少飞书 API 凭证。")
        print("请在 .env 文件或环境变量中设置 FEISHU_APP_ID, FEISHU_APP_SECRET, FEISHU_RECEIVE_ID。")
        exit(1)

    md_files = glob.glob("*_运动科学日报.md")
    if not md_files:
        print("No markdown files found.")
        exit(1)
    
    latest_file = max(md_files, key=os.path.getmtime)
    print(f"Reading file: {latest_file}")
    
    with open(latest_file, "r", encoding="utf-8") as f:
        md_content = f.read()
    
    # 飞书文本消息最长支持 20000 字符。以换行符为界限进行安全切割
    MAX_LEN = 15000 

    def safe_send(token, text):
        """发送文本，如果单段仍超限则硬截断分发"""
        if len(text) <= MAX_LEN:
            res = send_text_message(token, RECEIVE_ID, text)
            print(f"Sent chunk ({len(text)} chars): code={res.get('code')}")
        else:
            for i in range(0, len(text), MAX_LEN):
                sub = text[i:i + MAX_LEN]
                res = send_text_message(token, RECEIVE_ID, sub)
                print(f"Sent sub-chunk ({len(sub)} chars): code={res.get('code')}")

    try:
        token = get_tenant_access_token()
        
        # Split by sections (looking for '## ') to avoid breaking in the middle of a sentence
        sections = md_content.split('\n## ')
        current_chunk = sections[0]
        
        for section in sections[1:]:
            section_text = '\n## ' + section
            if len(current_chunk) + len(section_text) > MAX_LEN:
                safe_send(token, current_chunk)
                current_chunk = section_text
            else:
                current_chunk += section_text
                
        if current_chunk:
            safe_send(token, current_chunk)
            
    except Exception as e:
        print(f"Error: {e}")
