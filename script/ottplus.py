import json
import os
import re
from datetime import datetime, timezone
import requests

OUTPUT_DIR = "ottplus_folder"
JSON_FILE = os.path.join(OUTPUT_DIR, "ottplus.json")
M3U_FILE = os.path.join(OUTPUT_DIR, "ottplus.m3u")

# ১. এখানে যেকোনো সোর্স M3U বা JSON লিংক দিতে পারেন (ঐ চ্যানেলের নামে নতুন লিংক এলে অটো আসবে)
SOURCE_FEEDS = [
    # "https://example.com/feed.m3u",
    # "https://example.com/feed.json",
]

# ২. যেকোনো চ্যানেলের লিংক চেঞ্জ হলে বা নতুন লিংক পেলে এখানে বা সোর্স ফিডে দিলে অটো আপডেট হবে
CHANNEL_LINKS = {
    "Euro Sport HD": "",
    "Sony Sports Ten 1 HD": "",
    "Sony Sports Ten 2 HD": "",
    "Sony Sports Ten 5 HD": "",
    "Ten Cricket HD": "",
    "Zee Bangla": "",
    "Sony Entertainment SD": "",
    "Sony Entertainment HD": "",
    "Sony Aath": "",
    "Zee TV": "",
    "And TV": "",
    "Zing SD": "",
    "Zee Action": "",
    "Zee Bangla Cinema": "",
    "Sony Max": "",
    "Sony Pix HD": "",
    "B4U Music": "",
    "B4U Movies": "",
    "Zee Cinema HD": "",
    "And Pictures": "",
    "Movie Bangla": "",
    "Lotus Macau": "",
    "Sony Max 2": "",
    "Sony Max HD": "",
}

# ottplus.bd এর চ্যানেল লিস্ট
OTTPLUS_CHANNELS = [
    {"name": "Euro Sport HD", "group": "Sports", "logo": "", "status": "active"},
    {"name": "Sony Sports Ten 1 HD", "group": "Sports", "logo": "", "status": "active"},
    {"name": "Sony Sports Ten 2 HD", "group": "Sports", "logo": "", "status": "active"},
    {"name": "Sony Sports Ten 5 HD", "group": "Sports", "logo": "", "status": "active"},
    {"name": "Ten Cricket HD", "group": "Sports", "logo": "", "status": "active"},
    {"name": "Zee Bangla", "group": "Bangla", "logo": "", "status": "active"},
    {"name": "Sony Entertainment SD", "group": "Hindi", "logo": "", "status": "active"},
    {"name": "Sony Entertainment HD", "group": "Hindi", "logo": "", "status": "active"},
    {"name": "Sony Aath", "group": "Bangla", "logo": "", "status": "active"},
    {"name": "Zee TV", "group": "Hindi", "logo": "", "status": "active"},
    {"name": "And TV", "group": "Hindi", "logo": "", "status": "active"},
    {"name": "Zing SD", "group": "Music", "logo": "", "status": "active"},
    {"name": "Zee Action", "group": "Movies", "logo": "", "status": "active"},
    {"name": "Zee Bangla Cinema", "group": "Bangla Movies", "logo": "", "status": "active"},
    {"name": "Sony Max", "group": "Movies", "logo": "", "status": "active"},
    {"name": "Sony Pix HD", "group": "Movies", "logo": "", "status": "active"},
    {"name": "B4U Music", "group": "Music", "logo": "", "status": "active"},
    {"name": "B4U Movies", "group": "Movies", "logo": "", "status": "active"},
    {"name": "Zee Cinema HD", "group": "Movies", "logo": "", "status": "active"},
    {"name": "And Pictures", "group": "Movies", "logo": "", "status": "active"},
    {"name": "Movie Bangla", "group": "Bangla Movies", "logo": "", "status": "active"},
    {"name": "Lotus Macau", "group": "Entertainment", "logo": "", "status": "active"},
    {"name": "Sony Max 2", "group": "Movies", "logo": "", "status": "active"},
    {"name": "Sony Max HD", "group": "Movies", "logo": "", "status": "active"},
]


def normalize_name(name: str) -> str:
    return re.sub(r"\s+", " ", (name or "").strip()).lower()


def parse_m3u_text(m3u_text: str):
    items = []
    meta = None

    for raw_line in (m3u_text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#EXTINF:"):
            logo_m = re.search(r'tvg-logo="([^"]*)"', line, re.IGNORECASE)
            group_m = re.search(r'group-title="([^"]*)"', line, re.IGNORECASE)
            name_m = re.search(r",(.+)$", line)
            meta = {
                "name": name_m.group(1).strip() if name_m else "Unknown",
                "group": group_m.group(1).strip() if group_m else "General",
                "logo": logo_m.group(1).strip() if logo_m else "",
                "url": "",
                "status": "active",
            }
        elif line.startswith("#"):
            continue
        else:
            if meta is not None and line.startswith(("http://", "https://")):
                meta["url"] = line
                items.append(meta)
                meta = None
    return items


def fetch_external_feeds():
    collected = []
    headers = {"User-Agent": "Mozilla/5.0"}

    for feed_url in SOURCE_FEEDS:
        feed_url = (feed_url or "").strip()
        if not feed_url:
            continue
        try:
            res = requests.get(feed_url, headers=headers, timeout=20)
            res.raise_for_status()
            text = res.text.strip()

            if text.startswith("#EXTM3U") or "#EXTINF:" in text:
                collected.extend(parse_m3u_text(text))
            else:
                data = res.json()
                rows = data if isinstance(data, list) else (data.get("channels") or data.get("data") or [])
                for r in rows:
                    if not isinstance(r, dict):
                        continue
                    name = (r.get("name") or r.get("title") or r.get("channel_name") or "").strip()
                    url = (r.get("url") or r.get("stream_url") or r.get("link") or "").strip()
                    logo = (r.get("logo") or r.get("tvg-logo") or r.get("image") or "").strip()
                    group = (r.get("group") or r.get("group-title") or r.get("category") or "General").strip()
                    if name and url.startswith(("http://", "https://")):
                        collected.append({
                            "name": name,
                            "group": group,
                            "logo": logo,
                            "url": url,
                            "status": "active",
                        })
        except Exception as e:
            print(f"Feed skipped ({feed_url}): {e}")

    return collected


def load_existing():
    if not os.path.exists(JSON_FILE):
        return []
    try:
        with open(JSON_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def build_incoming_list():
    link_map_norm = {normalize_name(k): (v or "").strip() for k, v in CHANNEL_LINKS.items()}
    incoming = []

    for ch in OTTPLUS_CHANNELS:
        name = (ch.get("name") or "").strip()
        key = normalize_name(name)
        mapped_url = link_map_norm.get(key, "")
        incoming.append({
            "name": name,
            "group": ch.get("group") or "General",
            "logo": ch.get("logo") or "",
            "url": mapped_url,
            "status": "active",
        })

    incoming.extend(fetch_external_feeds())
    return incoming


def merge_channels(existing_list, incoming_list):
    merged_map = {}
    order_keys = []
    now_iso = datetime.now(timezone.utc).isoformat()

    for ch in existing_list:
        key = normalize_name(ch.get("name", ""))
        if not key:
            continue
        links = list(dict.fromkeys(
            [u.strip() for u in (ch.get("links") or []) if u and u.strip()]
            + ([ch["url"].strip()] if ch.get("url") else [])
        ))
        ch["links"] = links
        ch["url"] = links[-1] if links else ""
        merged_map[key] = ch
        order_keys.append(key)

    added_ch = 0
    added_links = 0

    for item in incoming_list:
        name = (item.get("name") or "").strip()
        key = normalize_name(name)
        if not key:
            continue

        new_url = (item.get("url") or "").strip()
        new_links = [new_url] if new_url else []

        if key in merged_map:
            existing_ch = merged_map[key]
            existing_links = list(dict.fromkeys(
                [u.strip() for u in (existing_ch.get("links") or []) if u and u.strip()]
                + ([existing_ch["url"].strip()] if existing_ch.get("url") else [])
            ))

            changed = False
            for link in new_links:
                if link not in existing_links:
                    existing_links.append(link)
                    added_links += 1
                    changed = True

            latest_url = existing_links[-1] if existing_links else ""
            if latest_url and existing_ch.get("url") != latest_url:
                existing_ch["url"] = latest_url
                changed = True

            existing_ch["links"] = existing_links
            if item.get("logo"):
                existing_ch["logo"] = item["logo"]
            if item.get("group"):
                existing_ch["group"] = item["group"]
            existing_ch["status"] = "active"
            if changed:
                existing_ch["updated_at"] = now_iso
        else:
            merged_map[key] = {
                "name": name,
                "group": item.get("group") or "General",
                "logo": item.get("logo") or "",
                "url": new_links[-1] if new_links else "",
                "links": new_links,
                "status": "active",
                "added_at": now_iso,
                "updated_at": now_iso,
            }
            order_keys.append(key)
            added_ch += 1

    print(f"OTTPlus Total: {len(order_keys)} | New Channels: {added_ch} | New Links Added: {added_links}")
    return [merged_map[k] for k in order_keys]


def save_outputs(channels):
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    with open(JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(channels, f, ensure_ascii=False, indent=2)

    m3u_lines = ["#EXTM3U"]
    for ch in channels:
        name = ch.get("name", "TV Channel")
        logo = ch.get("logo", "")
        group = ch.get("group") or "General"
        links = list(dict.fromkeys(
            [u.strip() for u in (ch.get("links") or []) if u and u.strip()]
            + ([ch["url"].strip()] if ch.get("url") else [])
        ))

        # সর্বশেষ (নতুন) লিংক আগে বা সব লিংক সিরিয়ালি যুক্ত করা
        if links:
            for link in links:
                m3u_lines.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{group}",{name}')
                m3u_lines.append(link)
        else:
            m3u_lines.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{group}",{name}')

    with open(M3U_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(m3u_lines) + "\n")


if __name__ == "__main__":
    existing = load_existing()
    incoming = build_incoming_list()
    final_channels = merge_channels(existing, incoming)
    save_outputs(final_channels)
