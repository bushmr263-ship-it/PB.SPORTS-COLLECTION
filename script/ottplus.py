import json
import os
import re
from datetime import datetime, timezone
import requests

OUTPUT_DIR = "ottplus_folder"
JSON_FILE = os.path.join(OUTPUT_DIR, "ottplus.json")
M3U_FILE = os.path.join(OUTPUT_DIR, "ottplus.m3u")

# চাইলে এখানে কোনো API / M3U / JSON ফিড লিংক দিতে পারেন (নতুন লিংক আসলে অটো মার্জ হবে)
SOURCE_FEEDS = [
    # "https://example.com/ottplus-feed.json",
    # "https://example.com/ottplus-feed.m3u",
]

# ottplus.bd এর ছবিগুলোতে দেখা চ্যানেল লিস্ট
OTTPLUS_CHANNELS = [
    # Sports
    {"name": "Euro Sport HD", "group": "Sports", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Sports Ten 1 HD", "group": "Sports", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Sports Ten 2 HD", "group": "Sports", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Sports Ten 5 HD", "group": "Sports", "logo": "", "url": "", "status": "active"},
    {"name": "Ten Cricket HD", "group": "Sports", "logo": "", "url": "", "status": "active"},

    # Bangla / Hindi Entertainment
    {"name": "Zee Bangla", "group": "Bangla", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Entertainment SD", "group": "Hindi", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Entertainment HD", "group": "Hindi", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Aath", "group": "Bangla", "logo": "", "url": "", "status": "active"},
    {"name": "Zee TV", "group": "Hindi", "logo": "", "url": "", "status": "active"},
    {"name": "And TV", "group": "Hindi", "logo": "", "url": "", "status": "active"},

    # Music & Movies
    {"name": "Zing SD", "group": "Music", "logo": "", "url": "", "status": "active"},
    {"name": "Zee Action", "group": "Movies", "logo": "", "url": "", "status": "active"},
    {"name": "Zee Bangla Cinema", "group": "Bangla Movies", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Max", "group": "Movies", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Pix HD", "group": "Movies", "logo": "", "url": "", "status": "active"},
    {"name": "B4U Music", "group": "Music", "logo": "", "url": "", "status": "active"},
    {"name": "B4U Movies", "group": "Movies", "logo": "", "url": "", "status": "active"},
    {"name": "Zee Cinema HD", "group": "Movies", "logo": "", "url": "", "status": "active"},
    {"name": "And Pictures", "group": "Movies", "logo": "", "url": "", "status": "active"},
    {"name": "Movie Bangla", "group": "Bangla Movies", "logo": "", "url": "", "status": "active"},
    {"name": "Lotus Macau", "group": "Entertainment", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Max 2", "group": "Movies", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Max HD", "group": "Movies", "logo": "", "url": "", "status": "active"},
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
            if meta is not None:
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
                    if name:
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
        ch["url"] = links[-1] if links else ch.get("url", "")
        merged_map[key] = ch
        order_keys.append(key)

    added_ch = 0
    added_links = 0

    for item in incoming_list:
        name = (item.get("name") or "").strip()
        key = normalize_name(name)
        if not key:
            continue

        new_links = list(dict.fromkeys(
            [u.strip() for u in (item.get("links") or []) if u and u.strip()]
            + ([item["url"].strip()] if item.get("url") else [])
        ))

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

            latest_url = existing_links[-1] if existing_links else existing_ch.get("url", "")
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

    print(f"OTTPlus Total: {len(order_keys)} | New Channels: {added_ch} | New Links: {added_links}")
    return [merged_map[k] for k in order_keys]


def save_outputs(channels):
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    with open(JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(channels, f, ensure_ascii=False, indent=2)

    m3u_lines = ["#EXTM3U"]
    for ch in channels:
        name = ch.get("name", "TV Channel")
        logo = ch.get("logo", "")
        group = ch.get("group", "General")
        links = ch.get("links") or ([ch["url"]] if ch.get("url") else [])

        if links:
            for link in links:
                link = (link or "").strip()
                if not link:
                    continue
                m3u_lines.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{group}",{name}')
                m3u_lines.append(link)
        else:
            m3u_lines.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{group}",{name}')

    with open(M3U_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(m3u_lines) + "\n")


if __name__ == "__main__":
    existing = load_existing()
    incoming = OTTPLUS_CHANNELS + fetch_external_feeds()
    final_channels = merge_channels(existing, incoming)
    save_outputs(final_channels)
