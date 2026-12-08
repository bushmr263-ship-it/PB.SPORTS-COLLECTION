import json
import os
from datetime import datetime, timezone

JSON_FILE = "sports.json"
M3U_FILE = "sports.m3u"

# বর্তমানে চালু থাকা Sports চ্যানেলগুলোর Seed লিস্ট (শুধু Sports)
SEED_SPORTS_CHANNELS = [
    {
        "name": "Star Select 1",
        "group": "Sports",
        "logo": "https://alixbd.com/assets/images/starselect1_1788793208.png",
        "url": "https://cdn1.moviemasti.net/iptv/9thUITTaawbTrJNH8W6R/dc-Star-sports-select-1/index.m3u8",
        "status": "active",
    },
    {
        "name": "Star Select 2",
        "group": "Sports",
        "logo": "https://alixbd.com/assets/images/starselect2_1788793210.png",
        "url": "https://cdn1.moviemasti.net/iptv/9thUITTaawbTrJNH8W6R/dc-Star-sports-select-2/tracks-v1a1/mono.ts.m3u8",
        "status": "active",
    },
    {
        "name": "Star Sports 1",
        "group": "Sports",
        "logo": "https://alixbd.com/assets/images/starsports1_1788793214.png",
        "url": "https://cdn1.moviemasti.net/iptv/9thUITTaawbTrJNH8W6R/dc-STAR-SPORTS-1/index.m3u8",
        "status": "active",
    },
    {
        "name": "Star Sports 3",
        "group": "Sports",
        "logo": "https://alixbd.com/assets/images/starsports3_1788793218.png",
        "url": "https://cdn1.moviemasti.net/iptv/9thUITTaawbTrJNH8W6R/dc-STAR-SPORTS-3/tracks-v1a1/mono.ts.m3u8",
        "status": "active",
    },
    {
        "name": "Sony Ten Sports 1",
        "group": "Sports",
        "logo": "https://alixbd.com/assets/images/sonytensports1_1789212111.png",
        "url": "https://drk6xq0vhn.gpcdn.net/hls/sony_ten_1_j5wk9mr2xp7tq3v_720/index.m3u8",
        "status": "active",
    },
    {
        "name": "Sony Ten Sports 2 (Server 2)",
        "group": "Sports",
        "logo": "https://alixbd.com/assets/images/sonysports2_1788793127.png",
        "url": "https://drk6xq0vhn.gpcdn.net/hls/sony_ten_2_r6bv1yn8pk4wm9q_720/index.m3u8",
        "status": "active",
    },
    {
        "name": "Sony Ten Sports 5",
        "group": "Sports",
        "logo": "https://alixbd.com/assets/images/sonytensports5_1789211983.png",
        "url": "https://drk6xq0vhn.gpcdn.net/hls/sony_ten_5_n3tm7xp2lv9fd8z_720/index.m3u8",
        "status": "active",
    },
]


def is_sports_channel(ch: dict) -> bool:
    group = (ch.get("group") or "").strip().lower()
    name = (ch.get("name") or "").strip().lower()
    sports_keywords = [
        "sport", "cricket", "football", "soccer", "ten sports",
        "star sports", "star select", "willow", "ptv sports", "bein", "t sports"
    ]
    if group == "sports":
        return True
    return any(k in name for k in sports_keywords)


def load_existing_sports():
    if not os.path.exists(JSON_FILE):
        return []
    try:
        with open(JSON_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if not isinstance(data, list):
                return []
            # আগে থেকে কিছু থাকলে শুধু Sports চ্যানেলগুলোই রাখা হবে
            return [ch for ch in data if isinstance(ch, dict) and is_sports_channel(ch)]
    except Exception:
        return []


def fetch_incoming_sports():
    """
    ভবিষ্যতে কোনো নতুন Sports চ্যানেল/লিংক আসলে এখানে যুক্ত করতে পারেন।
    (যেমন: নতুন কোনো Sports channel dict বা external M3U/JSON থেকে ফিল্টার করা লিস্ট)
    """
    extra_channels = [
        # উদাহরণ: নতুন চ্যানেল এলে এখানে নিচের ফরম্যাটে যোগ করলে অটো মার্জ হবে
        # {
        #     "name": "T Sports HD",
        #     "group": "Sports",
        #     "logo": "",
        #     "url": "https://example.com/tsports/index.m3u8",
        #     "status": "active",
        # },
    ]
    return [ch for ch in (SEED_SPORTS_CHANNELS + extra_channels) if is_sports_channel(ch)]


def merge_sports_channels(existing_list, incoming_list):
    merged = {}
    now_iso = datetime.now(timezone.utc).isoformat()

    for ch in existing_list:
        key = (ch.get("name") or "").strip().lower()
        if not key:
            continue
        ch["group"] = "Sports"
        merged[key] = ch

    added = 0
    updated = 0

    for ch in incoming_list:
        key = (ch.get("name") or "").strip().lower()
        url = (ch.get("url") or "").strip()
        if not key or not url:
            continue

        ch["group"] = "Sports"
        ch["status"] = "active"

        if key in merged:
            if merged[key].get("url") != url or (ch.get("logo") and merged[key].get("logo") != ch.get("logo")):
                merged[key]["url"] = url
                if ch.get("logo"):
                    merged[key]["logo"] = ch["logo"]
                merged[key]["updated_at"] = now_iso
                updated += 1
        else:
            ch["added_at"] = now_iso
            ch["updated_at"] = now_iso
            merged[key] = ch
            added += 1

    print(f"Total Sports channels: {len(merged)} | Added: {added} | Updated: {updated}")
    return list(merged.values())


def save_files(channels):
    with open(JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(channels, f, ensure_ascii=False, indent=2)

    m3u_lines = ["#EXTM3U"]
    for ch in channels:
        name = ch.get("name", "Sports TV")
        logo = ch.get("logo", "")
        group = "Sports"
        url = ch.get("url", "").strip()
        if not url:
            continue

        extinf = f'#EXTINF:-1 tvg-logo="{logo}" group-title="{group}",{name}'
        m3u_lines.append(extinf)
        m3u_lines.append(url)

    with open(M3U_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(m3u_lines) + "\n")


if __name__ == "__main__":
    existing = load_existing_sports()
    incoming = fetch_incoming_sports()
    final_sports = merge_sports_channels(existing, incoming)
    save_files(final_sports)
