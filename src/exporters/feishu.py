import os
import json
import time
import urllib.request
import urllib.parse
from src.translator import get_loc

def sync_to_feishu(md_content, filename, target_lang='zh-CN', env_vars=None):
    if env_vars is None: env_vars = {}
    
    APP_ID = os.environ.get("FEISHU_APP_ID", env_vars.get("FEISHU_APP_ID", "cli_a92ba73924f8dbb5"))
    APP_SECRET = os.environ.get("FEISHU_APP_SECRET", env_vars.get("FEISHU_APP_SECRET", "Z8fbarryanAbfmPDDXJYojzF0DjbawnE"))
    CHAT_ID = os.environ.get("FEISHU_RECEIVE_ID", env_vars.get("FEISHU_RECEIVE_ID", "oc_06cd84bed42a7680e086c67e2971018f"))
    
    loc = get_loc(target_lang)
    print("🔄 同步到 飞书 (Feishu) 云文档...")
    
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
                elif job_status != 1 and job_status != 2: 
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
