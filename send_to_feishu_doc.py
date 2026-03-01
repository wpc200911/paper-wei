"""
将运动科学日报以飞书云文档的形式发送给用户。
流程：
1. 获取 tenant_access_token
2. 创建飞书云文档 (docx)
3. 将 Markdown 内容转换为飞书 Block 格式写入文档
4. 通过消息把文档链接发送给用户
"""

import requests
import json
import glob
import os
import re
import time
import datetime
from dotenv import load_dotenv

load_dotenv()

APP_ID = os.getenv("FEISHU_APP_ID")
APP_SECRET = os.getenv("FEISHU_APP_SECRET")
RECEIVE_ID = os.getenv("FEISHU_RECEIVE_ID")


def get_tenant_access_token():
    url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
    resp = requests.post(url, json={"app_id": APP_ID, "app_secret": APP_SECRET})
    resp.raise_for_status()
    data = resp.json()
    if data.get("code") != 0:
        raise Exception(f"Failed to get token: {data}")
    return data["tenant_access_token"]


def feishu_api(token, method, endpoint, payload=None):
    """通用飞书 API 调用"""
    url = f"https://open.feishu.cn/open-apis{endpoint}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    if method == "POST":
        resp = requests.post(url, headers=headers, json=payload or {})
    elif method == "PATCH":
        resp = requests.patch(url, headers=headers, json=payload or {})
    elif method == "GET":
        resp = requests.get(url, headers=headers)
    else:
        raise ValueError(f"Unsupported method: {method}")

    data = resp.json()
    if data.get("code") != 0:
        print(f"API Error [{endpoint}]: {json.dumps(data, ensure_ascii=False)}")
    return data


def create_document(token, title):
    """创建一份新的飞书云文档"""
    data = feishu_api(token, "POST", "/docx/v1/documents", {
        "title": title
    })
    if data.get("code") != 0:
        raise Exception(f"Failed to create document: {data}")
    doc = data["data"]["document"]
    print(f"✅ 文档已创建: {doc['title']} (ID: {doc['document_id']})")
    return doc["document_id"]


def make_text_elements(text):
    """将一行文本转换为飞书 rich text elements，支持 **bold** 和 [link](url)"""
    elements = []
    # 先处理 markdown 链接和加粗
    pattern = re.compile(r'(\*\*([^*]+)\*\*)|(\[([^\]]+)\]\(([^)]+)\))')
    last_idx = 0

    for m in pattern.finditer(text):
        # 前面的普通文本
        if m.start() > last_idx:
            plain = text[last_idx:m.start()]
            if plain:
                elements.append({
                    "text_run": {"content": plain}
                })

        if m.group(2):  # **bold**
            elements.append({
                "text_run": {
                    "content": m.group(2),
                    "text_element_style": {"bold": True}
                }
            })
        elif m.group(4) and m.group(5):  # [text](url)
            elements.append({
                "text_run": {
                    "content": m.group(4),
                    "text_element_style": {
                        "link": {"url": m.group(5)}
                    }
                }
            })
        last_idx = m.end()

    # 剩余文本
    if last_idx < len(text):
        remaining = text[last_idx:]
        if remaining:
            elements.append({
                "text_run": {"content": remaining}
            })

    if not elements:
        elements.append({"text_run": {"content": text or " "}})

    return elements


def markdown_to_blocks(md_content):
    """将 Markdown 转换成飞书文档 Block 列表"""
    blocks = []
    lines = md_content.split('\n')

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        if stripped.startswith('# '):
            # 一级标题 — 跳过（文档本身有标题）
            continue
        elif stripped.startswith('### '):
            text = stripped[4:]
            blocks.append({
                "block_type": 5,  # heading3
                "heading3": {
                    "elements": make_text_elements(text)
                }
            })
        elif stripped.startswith('## '):
            text = stripped[3:]
            blocks.append({
                "block_type": 4,  # heading2
                "heading2": {
                    "elements": make_text_elements(text)
                }
            })
        elif stripped.startswith('> '):
            text = stripped[2:]
            blocks.append({
                "block_type": 2,  # text (paragraph) — 飞书没有原生 quote block type via API
                "text": {
                    "elements": [
                        {"text_run": {"content": "💬 " + text, "text_element_style": {"italic": True}}}
                    ]
                }
            })
        elif stripped == '---':
            blocks.append({
                "block_type": 22,  # divider
                "divider": {}
            })
        else:
            blocks.append({
                "block_type": 2,  # text (paragraph)
                "text": {
                    "elements": make_text_elements(stripped)
                }
            })

    return blocks


def add_blocks_to_document(token, document_id, blocks):
    """将 blocks 分批写入文档（飞书 API 每次最多 50 个 block）"""
    BATCH_SIZE = 20
    total = len(blocks)

    for i in range(0, total, BATCH_SIZE):
        batch = blocks[i:i + BATCH_SIZE]
        data = feishu_api(token, "POST",
                          f"/docx/v1/documents/{document_id}/blocks/{document_id}/children",
                          {"children": batch})

        if data.get("code") != 0:
            print(f"⚠️ 写入 block 失败 (batch {i // BATCH_SIZE + 1}): {data.get('msg')}")
        else:
            print(f"   ✍️ 已写入 {min(i + BATCH_SIZE, total)}/{total} 个 block")
        time.sleep(0.3)  # 避免触发频率限制


def send_doc_link(token, receive_id, document_id, title):
    """通过飞书消息把文档链接发给用户"""
    doc_url = f"https://bytedance.feishu.cn/docx/{document_id}"

    # 发送一个包含链接的文本消息
    msg_content = json.dumps({
        "text": f"📄 {title}\n\n你的运动科学日报已生成，点击查看：\n{doc_url}"
    })

    data = feishu_api(token, "POST",
                      "/im/v1/messages?receive_id_type=open_id",
                      {
                          "receive_id": receive_id,
                          "msg_type": "text",
                          "content": msg_content
                      })

    if data.get("code") == 0:
        print(f"✅ 文档链接已发送给用户！")
    else:
        print(f"⚠️ 发送链接失败: {data}")

    return doc_url


def main():
    if not all([APP_ID, APP_SECRET, RECEIVE_ID]):
        print("❌ 错误：缺少飞书 API 凭证。")
        print("请在 .env 文件或环境变量中设置 FEISHU_APP_ID, FEISHU_APP_SECRET, FEISHU_RECEIVE_ID。")
        return

    # 1. 找到最新的日报文件
    md_files = glob.glob(os.path.join(os.path.dirname(__file__) or '.', "*_运动科学日报.md"))
    if not md_files:
        print("❌ 没有找到日报 Markdown 文件，请先运行 daily_sports_update.py")
        return

    latest_file = max(md_files, key=os.path.getctime)
    print(f"📖 读取文件: {latest_file}")

    with open(latest_file, "r", encoding="utf-8") as f:
        md_content = f.read()

    # 2. 获取 Token
    token = get_tenant_access_token()

    # 3. 创建飞书云文档
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    title = f"🧬 运动科学日报 - {today}"
    document_id = create_document(token, title)

    # 4. 转换 Markdown → Blocks
    blocks = markdown_to_blocks(md_content)
    print(f"📝 共生成 {len(blocks)} 个内容块")

    # 5. 写入文档
    add_blocks_to_document(token, document_id, blocks)

    # 6. 发送文档链接
    doc_url = send_doc_link(token, RECEIVE_ID, document_id, title)
    print(f"\n🎉 完成！文档链接: {doc_url}")


if __name__ == "__main__":
    main()
