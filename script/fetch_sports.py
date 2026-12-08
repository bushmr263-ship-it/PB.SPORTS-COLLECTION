import json
import os
import re
from datetime import datetime, timezone
import requests

JSON_FILE = "sports.json"
M3U_FILE = "sports.m3u"

# চাইলে এখানে কোনো Live/External M3U URL দিতে পারেন; খালি রাখলেও নিচের MASTER_M3U কাজ করবে
EXTRA_M3U_URLS = [
    # "https://example.com/your-feed.m3u",
]

MASTER_M3U = """#EXTM3U
#EXTINF:-1 tvg-logo="https://alixbd.com/assets/images/stargoldhd_1788806906.png" group-title="Hindi",Star Gold HD
https://cdn1.moviemasti.net/iptv/9thUITTaawbTrJNH8W6R/dc-star-gold/tracks-v1a1/mono.ts.m3u8
#EXTINF:-1 tvg-logo="https://alixbd.com/assets/images/stargoldselect_1788806915.png" group-title="Hindi",Star Gold Select
https://cdn1.moviemasti.net/iptv/9thUITTaawbTrJNH8W6R/dc-STAR-GOLD-SELECT-HD/tracks-v1a1/mono.ts.m3u8
#EXTINF:-1 tvg-logo="https://alixbd.com/assets/images/starmovies.png" group-title="English",Star Movies HD
https://livetv.shamon-cable.net/proxy/proxy.php?id=ad809548c10c6cb571acf6f9d5c793a085d0
#EXTINF:-1 tvg-logo="https://alixbd.com/assets/images/starmoviesselect.png" group-title="English",Star Movies Select
https://livetv.shamon-cable.net/proxy/proxy.php?id=7307ad6796348e19a738c64938cd39514777
#EXTINF:-1 tvg-logo="https://alixbd.com/assets/images/Colors%20Bangla.png" group-title="Indian Bangla",Colors Bangla
https://livetv.shamon-cable.net/proxy/proxy.php?id=46daf13f73939b8fdd2a3e1acd64f25dd7be
#EXTINF:-1 tvg-logo="https://alixbd.com/assets/images/colorsbanglacinema.png" group-title="Indian Bangla",Colors Bangla Cinema
https://cdn1.moviemasti.net/iptv/9thUITTaawbTrJNH8W6R/dc-COLORS-BANGLA-CINEMA/tracks-v1a1/mono.ts.m3u8
#EXTINF:-1 tvg-logo="https://alixbd.com/assets/images/colors-hd.png" group-title="Indian Bangla",Colors HD
https://cdn1.moviemasti.net/iptv/9thUITTaawbTrJNH8W6R/dc-COLORS-BANGLA-HD/tracks-v1a1/mono.ts.m3u8
#EXTINF:-1 tvg-logo="https://alixbd.com/assets/images/starjalshamovies.png" group-title="Indian Bangla",Jalsha Movies
https://cdn1.moviemasti.net/iptv/9thUITTaawbTrJNH8W6R/dc-JALSHA-MOVIES/tracks-v1a1/mono.ts.m3u8

#EXTINF:-1 tvg-logo="https://alixbd.com/assets/images/starselect1_1788793208.png" group-title="Sports",Star Select 1
https://cdn1.moviemasti.net/iptv/9thUITTaawbTrJNH8W6R/dc-Star-sports-select-1/index.m3u8
#EXTINF:-1 tvg-logo="https://alixbd.com/assets/images/starselect2_1788793210.png" group-title="Sports",Star Select 2
https://cdn1.moviemasti.net/iptv/9thUITTaawbTrJNH8W6R/dc-Star-sports-select-2/tracks-v1a1/mono.ts.m3u8
#EXTINF:-1 tvg-logo="https://alixbd.com/assets/images/starsports1_1788793214.png" group-title="Sports",Star Sports 1
https://cdn1.moviemasti.net/iptv/9thUITTaawbTrJNH8W6R/dc-STAR-SPORTS-1/index.m3u8
#EXTINF:-1 tvg-logo="https://alixbd.com/assets/images/starsports3_1788793218.png" group-title="Sports",Star Sports 3
https://cdn1.moviemasti.net/iptv/9thUITTaawbTrJNH8W6R/dc-STAR-SPORTS-3/tracks-v1a1/mono.ts.m3u8
#EXTINF:-1 tvg-logo="https://alixbd.com/assets/images/sonytensports1_1789212111.png" group-title="Sports",Sony Ten Sports 1
https://drk6xq0vhn.gpcdn.net/hls/sony_ten_1_j5wk9mr2xp7tq3v_720/index.m3u8

#EXTINF:-1 tvg-logo="https://alixbd.com/assets/images/sonysports2_1788793127.png" group-title="Sports",Sony Ten Sports 2 (Server 2)
https://drk6xq0vhn.gpcdn.net/hls/sony_ten_2_r6bv1yn8pk4wm9q_720/index.m3u8

#EXTINF:-1 tvg-logo="https://alixbd.com/assets/images/sonytensports5_1789211983.png" group-title="Sports",Sony Ten Sports 5
https://drk6xq0vhn.gpcdn.net/hls/sony_ten_5_n3tm7xp2lv9fd8z_720/index.m3u8
"""


def normalize_name(name: str) -> str:
    return re.sub(r"\s+", " ", (name or "").strip()).lower()


def parse_m3u_text(m3u_text: str):
    channels = []
    current_meta = None

    for raw_line in (m3u_text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue

        if line.startswith("#EXTINF:"):
            logo_match = re.search(r'tvg-logo="([^"]*)"', line, re.IGNORECASE)
            group_match = re.search(r'group-title="([^"]*)"', line, re.IGNORECASE)
            name_match = re.search(r",(.+)$", line)

            name = name_match.group(1).strip() if name_match else "Unknown Channel"
            logo = logo_match.group(1).strip() if logo_match else ""
            group = group_match.group(1).strip() if group_match else "General"

            current_meta = {
                "name": name,
                "group": group,
                "logo": logo,
                "links": [],
                "status": "active",
            }
        elif line.startswith("#"):
            continue
        else:
            if current_meta is not None:
                current_meta["links"].append(line)
                channels.append(current_meta)
                current_meta = None

    return channels


def fetch_extra_m3u_channels():
    collected = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    for url in EXTRA_M3U_URLS:
        url = (url or "").strip()
        if not url:
            continue
        try:
            res = requests.get(url, headers=headers, timeout=20)
            res.raise_for_status()
            collected.extend(parse_m3u_text(res.text))
        except Exception as e:
            print(f"Extra M3U fetch skipped ({url}): {e}")
    return collected


def load_existing_channels():
    if not os.path.exists(JSON_FILE):
        return []
    try:
        with open(JSON_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def merge_by_name_auto_links(existing_list, incoming_list):
    """
    একই নামে নতুন লিংক এলে:
    - primary `url` আপডেট করবে
    - পুরোনো/নতুন সব লিংক `links` অ্যারেতে রেখে দেবে (ডুপ্লিকেট ছাড়া)
    - একেবারে নতুন নামে চ্যানেল এলে লিস্টে যোগ করবে
    """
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
        ch["url"] = links[0] if links else ch.get("url", "")
        merged_map[key] = ch
        order_keys.append(key)

    added_channels = 0
    new_links_added = 0

    for item in incoming_list:
        name = (item.get("name") or "").strip()
        key = normalize_name(name)
        if not key:
            continue

        incoming_links = list(dict.fromkeys(
            [u.strip() for u in (item.get("links") or []) if u and u.strip()]
            + ([item["url"].strip()] if item.get("url") else [])
        ))
        if not incoming_links:
            continue

        if key in merged_map:
            existing_ch = merged_map[key]
            existing_links = list(dict.fromkeys(
                [u.strip() for u in (existing_ch.get("links") or []) if u and u.strip()]
                + ([existing_ch["url"].strip()] if existing_ch.get("url") else [])
            ))

            # নতুন লিংক এলে শুরুতে বা শেষে যুক্ত করা
            added_for_this = False
            for link in incoming_links:
                if link not in existing_links:
                    existing_links.append(link)
                    new_links_added += 1
                    added_for_this = True

            # লেটেস্ট লিংকটিকে প্রধান url হিসেবে সেট করা
            latest_url = incoming_links[-1]
            existing_ch["links"] = existing_links
            existing_ch["url"] = latest_url
            if item.get("logo"):
                existing_ch["logo"] = item["logo"]
            if item.get("group"):
                existing_ch["group"] = item["group"]
            existing_ch["status"] = "active"
            if added_for_this or existing_ch.get("url") != latest_url:
                existing_ch["updated_at"] = now_iso
        else:
            merged_map[key] = {
                "name": name,
                "group": item.get("group") or "General",
                "logo": item.get("logo") or "",
                "url": incoming_links[-1],
                "links": incoming_links,
                "status": "active",
                "added_at": now_iso,
                "updated_at": now_iso,
            }
            order_keys.append(key)
            added_channels += 1

    print(
        f"Total channels: {len(order_keys)} | "
        f"New channels added: {added_channels} | "
        f"New links merged on existing names: {new_links_added}"
    )
    return [merged_map[k] for k in order_keys]


def save_outputs(channels):
    with open(JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(channels, f, ensure_ascii=False, indent=2)

    m3u_lines = ["#EXTM3U"]
    for ch in channels:
        name = ch.get("name", "TV Channel")
        logo = ch.get("logo", "")
        group = ch.get("group", "General")
        links = ch.get("links") or ([ch["url"]] if ch.get("url") else [])

        for link in links:
            link = (link or "").strip()
            if not link:
                continue
            m3u_lines.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{group}",{name}')
            m3u_lines.append(link)

    with open(M3U_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(m3u_lines) + "\n")


if __name__ == "__main__":
    existing = load_existing_channels()
    incoming = parse_m3u_text(MASTER_M3U) + fetch_extra_m3u_channels()
    final_list = merge_by_name_auto_links(existing, incoming)
    save_outputs(final_list)
