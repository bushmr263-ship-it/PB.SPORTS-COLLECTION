import json
import os
import re
from datetime import datetime, timezone
import requests
from bs4 import BeautifulSoup

TARGET_URL = "https://ashtv.com.bd/"
JSON_FILE = "sports.json"
M3U_FILE = "sports.m3u"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Referer": TARGET_URL,
}


def load_existing_channels():
    if not os.path.exists(JSON_FILE):
        return []
    try:
        with open(JSON_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def fetch_current_sports_channels():
    found = []
    try:
        res = requests.get(TARGET_URL, headers=HEADERS, timeout=20)
        res.raise_for_status()
        html = res.text
        _ = BeautifulSoup(html, "html.parser")

        stream_urls = list(dict.fromkeys(
            re.findall(r'https?://[^\s"\'<>]+(?:\.m3u8|\.mpd)[^\s"\'<>]*', html, re.IGNORECASE)
        ))

        for idx, url in enumerate(stream_urls, start=1):
            found.append({
                "name": f"Sports Channel {idx}",
                "group": "Sports",
                "logo": "",
                "url": url,
                "referrer": TARGET_URL,
                "user_agent": HEADERS["User-Agent"],
                "status": "active",
            })
    except Exception as e:
        print(f"Fetch warning: {e}")

    return found


def merge_channels(existing_list, new_list):
    merged = {}
    now_iso = datetime.now(timezone.utc).isoformat()

    for ch in existing_list:
        key = (ch.get("name") or ch.get("url") or "").strip().lower()
        if not key:
            continue
        merged[key] = ch

    added_count = 0
    for ch in new_list:
        key = (ch.get("name") or ch.get("url") or "").strip().lower()
        if not key or not ch.get("url"):
            continue

        if key in merged:
            merged[key]["url"] = ch["url"]
            if ch.get("logo"):
                merged[key]["logo"] = ch["logo"]
            merged[key]["updated_at"] = now_iso
        else:
            ch["added_at"] = now_iso
            ch["updated_at"] = now_iso
            merged[key] = ch
            added_count += 1

    print(f"Total channels: {len(merged)} | Newly added: {added_count}")
    return list(merged.values())


def save_outputs(channels):
    with open(JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(channels, f, ensure_ascii=False, indent=2)

    m3u_lines = ["#EXTM3U"]
    for ch in channels:
        url = ch.get("url", "").strip()
        if not url:
            continue
        name = ch.get("name", "Sports TV")
        logo = ch.get("logo", "")
        group = ch.get("group", "Sports")

        extinf = f'#EXTINF:-1 group-title="{group}"'
        if logo:
            extinf += f' tvg-logo="{logo}"'
        extinf += f",{name}"
        m3u_lines.append(extinf)

        if ch.get("referrer"):
            m3u_lines.append(f'#EXTVLCOPT:http-referrer={ch["referrer"]}')
        if ch.get("user_agent"):
            m3u_lines.append(f'#EXTVLCOPT:http-user-agent={ch["user_agent"]}')
        m3u_lines.append(url)

    with open(M3U_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(m3u_lines) + "\n")


if __name__ == "__main__":
    existing = load_existing_channels()
    incoming = fetch_current_sports_channels()
    final_list = merge_channels(existing, incoming)
    save_outputs(final_list)
