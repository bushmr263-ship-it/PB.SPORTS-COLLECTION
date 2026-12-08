import json
import os
import re
from datetime import datetime, timezone
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

OUTPUT_DIR = "ottplus_folder"
JSON_FILE = os.path.join(OUTPUT_DIR, "ottplus.json")
M3U_FILE = os.path.join(OUTPUT_DIR, "ottplus.m3u")

LIVE_SITE_URLS = [
    "https://ottplus.bd/",
    "https://ottplus.bd/live-tv",
]

SOURCE_FEEDS = []

OTTPLUS_CHANNELS = [
    {"name": "Euro Sport HD", "group": "Sports", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Sports Ten 1 HD", "group": "Sports", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Sports Ten 2 HD", "group": "Sports", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Sports Ten 5 HD", "group": "Sports", "logo": "", "url": "", "status": "active"},
    {"name": "Ten Cricket HD", "group": "Sports", "logo": "", "url": "", "status": "active"},
    {"name": "Zee Bangla", "group": "Bangla", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Entertainment SD", "group": "Hindi", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Entertainment HD", "group": "Hindi", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Aath", "group": "Bangla", "logo": "", "url": "", "status": "active"},
    {"name": "Zee TV", "group": "Hindi", "logo": "", "url": "", "status": "active"},
    {"name": "And TV", "group": "Hindi", "logo": "", "url": "", "status": "active"},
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

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json,text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

STREAM_REGEX = re.compile(
    r'https?://[^\s"\'<>\\]+\.(?:m3u8|mpd|m3u)(?:\?[^\s"\'<>\\]*)?',
    re.IGNORECASE,
)

BLOCKED_KEYWORDS = ["default ad campaign", "/ads/", "campaigns/"]


def normalize_name(name: str) -> str:
    s = (name or "").strip().lower()
    s = s.replace("entertainmaint", "entertainment")
    s = re.sub(r"[^a-z0-9\u0980-\u09ff]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def is_blocked_item(name: str, url: str = "") -> bool:
    n = (name or "").strip().lower()
    u = (url or "").strip().lower()
    return any(b in n or b in u for b in BLOCKED_KEYWORDS)


def match_canonical_name(raw_name: str) -> str:
    norm_raw = normalize_name(raw_name)
    if not norm_raw:
        return ""
    for item in OTTPLUS_CHANNELS:
        canon = item["name"]
        norm_canon = normalize_name(canon)
        if norm_raw == norm_canon or norm_canon in norm_raw or norm_raw in norm_canon:
            return canon
    return (raw_name or "").strip()


def guess_stream_name_from_url(stream_url: str) -> str:
    path_part = stream_url.split("?")[0].split("/")[-1]
    base = re.sub(r"\.(?:m3u8|mpd|m3u)$", "", path_part, flags=re.IGNORECASE)
    base = re.sub(r"_[a-z0-9]{6,}$", "", base, flags=re.IGNORECASE)
    base = base.replace("_", " ").replace("-", " ").strip()
    if not base:
        return ""
    return match_canonical_name(base)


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
            raw_ch_name = name_m.group(1).strip() if name_m else "Unknown"
            meta = {
                "name": match_canonical_name(raw_ch_name),
                "group": group_m.group(1).strip() if group_m else "General",
                "logo": logo_m.group(1).strip() if logo_m else "",
                "url": "",
                "status": "active",
            }
        elif line.startswith("#"):
            continue
        else:
            if meta is not None and line.startswith(("http://", "https://")):
                if not is_blocked_item(meta["name"], line):
                    meta["url"] = line
                    items.append(meta)
                meta = None
    return items


def extract_from_json_obj(obj, found_list):
    if isinstance(obj, list):
        for entry in obj:
            extract_from_json_obj(entry, found_list)
    elif isinstance(obj, dict):
        raw_name = str(
            obj.get("name")
            or obj.get("title")
            or obj.get("channel_name")
            or obj.get("channelName")
            or ""
        ).strip()
        stream_url = str(
            obj.get("url")
            or obj.get("stream_url")
            or obj.get("streamUrl")
            or obj.get("hls_url")
            or obj.get("mpd_url")
            or obj.get("link")
            or ""
        ).strip()
        logo = str(
            obj.get("logo")
            or obj.get("tvg-logo")
            or obj.get("image")
            or obj.get("poster")
            or obj.get("thumbnail")
            or ""
        ).strip()
        group = str(
            obj.get("group")
            or obj.get("group-title")
            or obj.get("category")
            or obj.get("genre")
            or "General"
        ).strip()

        clean_name = match_canonical_name(raw_name) or guess_stream_name_from_url(stream_url)
        if clean_name and stream_url.startswith(("http://", "https://")) and not is_blocked_item(clean_name, stream_url):
            found_list.append({
                "name": clean_name,
                "group": group,
                "logo": logo,
                "url": stream_url,
                "status": "active",
            })

        for val in obj.values():
            if isinstance(val, (list, dict)):
                extract_from_json_obj(val, found_list)


def scrape_site_for_streams():
    discovered = []

    for site_url in LIVE_SITE_URLS:
        try:
            res = requests.get(site_url, headers=HEADERS, timeout=20)
            if not res.ok:
                continue
            html = res.text

            raw_streams = list(dict.fromkeys(STREAM_REGEX.findall(html)))
            for s_url in raw_streams:
                clean_url = s_url.replace("\\/", "/")
                if is_blocked_item("", clean_url):
                    continue
                if clean_url.lower().endswith(".m3u") or ".m3u?" in clean_url.lower():
                    try:
                        m_res = requests.get(clean_url, headers=HEADERS, timeout=15)
                        if m_res.ok and "#EXTINF:" in m_res.text:
                            discovered.extend(parse_m3u_text(m_res.text))
                    except Exception:
                        pass
                else:
                    guessed_name = guess_stream_name_from_url(clean_url)
                    if guessed_name:
                        discovered.append({
                            "name": guessed_name,
                            "group": "General",
                            "logo": "",
                            "url": clean_url,
                            "status": "active",
                        })

            soup = BeautifulSoup(html, "html.parser")
            for img in soup.find_all("img"):
                alt_text = (img.get("alt") or img.get("title") or "").strip()
                src = (img.get("src") or img.get("data-src") or "").strip()
                full_logo = urljoin(site_url, src) if src else ""
                matched = match_canonical_name(alt_text)
                if matched and not is_blocked_item(matched, full_logo):
                    discovered.append({
                        "name": matched,
                        "group": "General",
                        "logo": full_logo,
                        "url": "",
                        "status": "active",
                    })

            api_matches = re.findall(
                r'https?://[^\s"\'<>\\]*(?:api|channel|stream|live|iptv|playlist)[^\s"\'<>\\]*',
                html,
                re.IGNORECASE,
            )
            for api_u in list(dict.fromkeys(api_matches))[:20]:
                clean_api = api_u.replace("\\/", "/")
                if is_blocked_item("", clean_api):
                    continue
                try:
                    a_res = requests.get(clean_api, headers=HEADERS, timeout=12)
                    if not a_res.ok:
                        continue
                    txt = a_res.text.strip()
                    if "#EXTINF:" in txt:
                        discovered.extend(parse_m3u_text(txt))
                    elif txt.startswith("{") or txt.startswith("["):
                        extract_from_json_obj(a_res.json(), discovered)
                except Exception:
                    pass

        except Exception as e:
            print(f"Scrape skipped ({site_url}): {e}")

    return discovered


def fetch_external_feeds():
    collected = []
    for feed_url in SOURCE_FEEDS:
        feed_url = (feed_url or "").strip()
        if not feed_url:
            continue
        try:
            res = requests.get(feed_url, headers=HEADERS, timeout=20)
            res.raise_for_status()
            text = res.text.strip()
            if text.startswith("#EXTM3U") or "#EXTINF:" in text:
                collected.extend(parse_m3u_text(text))
            else:
                extract_from_json_obj(res.json(), collected)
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
        raw_name = ch.get("name", "")
        if is_blocked_item(raw_name, ch.get("url", "")):
            continue
        canon_name = match_canonical_name(raw_name) or raw_name.strip()
        key = normalize_name(canon_name)
        if not key:
            continue
        links = list(dict.fromkeys([
            u.strip()
            for u in ((ch.get("links") or []) + ([ch["url"].strip()] if ch.get("url") else []))
            if u and u.strip() and not is_blocked_item(canon_name, u.strip())
        ]))
        ch["name"] = canon_name
        ch["links"] = links
        ch["url"] = links[-1] if links else ""
        merged_map[key] = ch
        order_keys.append(key)

    added_ch = 0
    added_links = 0

    for item in incoming_list:
        raw_name = (item.get("name") or "").strip()
        if is_blocked_item(raw_name, item.get("url", "")):
            continue
        name = match_canonical_name(raw_name) or raw_name
        key = normalize_name(name)
        if not key:
            continue

        new_url = (item.get("url") or "").strip()
        new_links = (
            [new_url]
            if new_url.startswith(("http://", "https://")) and not is_blocked_item(name, new_url)
            else []
        )

        if key in merged_map:
            existing_ch = merged_map[key]
            existing_links = list(dict.fromkeys([
                u.strip()
                for u in (
                    (existing_ch.get("links") or [])
                    + ([existing_ch["url"].strip()] if existing_ch.get("url") else [])
                )
                if u and u.strip() and not is_blocked_item(name, u.strip())
            ]))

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
            if item.get("logo") and not existing_ch.get("logo"):
                existing_ch["logo"] = item["logo"]
                changed = True
            if item.get("group") and existing_ch.get("group") == "General" and item.get("group") != "General":
                existing_ch["group"] = item["group"]
                changed = True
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
    incoming = OTTPLUS_CHANNELS + scrape_site_for_streams() + fetch_external_feeds()
    final_channels = merge_channels(existing, incoming)
    save_outputs(final_channels)
