import json
import os
import re
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

OUTPUT_DIR = "aynaott_folder"
M3U_FILE = os.path.join(OUTPUT_DIR, "aynaott.m3u")

LIVE_SITE_URLS = [
    "https://tvsen6.aynaott.com/",
    "https://tvsen6.aynaott.com/bangla",
    "https://tvsen6.aynaott.com/sports",
    "https://tvsen6.aynaott.com/live",
]

# কোনো বাহ্যিক M3U/JSON ফিড লিংক থাকলে এখানে দিন
SOURCE_FEEDS = []

# যে লিংকগুলো পাওয়া যাবে বা নতুন রুট আসবে সেগুলো নাম ও গ্রুপসহ এখানে বা নিচের লিস্টে রাখা যাবে
AYNA_STREAMS = [
    {
        "name": "Bangla Stream 1",
        "group": "Bangla",
        "logo": "",
        "url": "https://tvsen6.aynaott.com/YrVDF8gujkdh/index.m3u8",
    },
    {
        "name": "Sports Stream 1",
        "group": "Sports",
        "logo": "",
        "url": "https://tvsen6.aynaott.com/FNHpYvGZ7FkCE10PwTHm/index.m3u8",
    },
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json,text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Referer": "https://tvsen6.aynaott.com/",
    "Origin": "https://tvsen6.aynaott.com",
}

STREAM_URL_REGEX = re.compile(
    r'https?://[^\s"\'<>\\]+\.(?:m3u8|mpd)(?:\?[^\s"\'<>\\]*)?',
    re.IGNORECASE,
)

M3U_PLAYLIST_REGEX = re.compile(
    r'https?://[^\s"\'<>\\]+\.m3u(?:\?[^\s"\'<>\\]*)?',
    re.IGNORECASE,
)

JUNK_NAME_KEYWORDS = [
    "subtitles", ".vtt", "playstore", "app store", "android tv",
    "bottom-nav", "default ad", "campaign", "home", "search", "login"
]

JUNK_URL_KEYWORDS = [
    ".vtt", "/subtitles/", "/ads/", "campaigns/", "google-play", "apple-play"
]

BANGLA_KEYWORDS = [
    "bangla", "bd", "channel i", "ntv", "rtv", "atn", "ekattor", "somoy",
    "deepto", "channel 24", "independent", "sony aath", "colors bangla",
    "zee bangla", "btv", "jamuna", "nagorik", "maasranga", "boishakhi",
    "mohona", "bijoy", "asian", "ananda", "nexus", "global"
]

SPORTS_KEYWORDS = [
    "sport", "sports", "cricket", "football", "soccer", "willow", "ten",
    "star sports", "t sports", "ptv sports", "sony ten", "dubai sports",
    "bein", "euro sport", "fancode", "cric"
]

ALIAS_MAP = {
    "channel i": "Channel i",
    "channel i hd": "Channel i",
    "ntv": "NTV",
    "rtv": "RTV",
    "atn bangla": "ATN Bangla",
    "ekattor tv": "Ekattor TV",
    "somoy tv": "Somoy TV",
    "deepto tv": "Deepto TV",
    "channel 24": "Channel 24",
    "independent tv": "Independent TV",
    "sony aath": "Sony Aath",
    "sony ert": "Sony Aath",
    "colors bangla": "Colors Bangla",
    "zee bangla": "Zee Bangla",
    "btv": "BTV",
    "t sports": "T Sports",
    "willow": "Willow Sports",
    "willow sports": "Willow Sports",
    "willow 2": "Willow Sports 2",
    "willow sports 2": "Willow Sports 2",
}


def normalize_key(text: str) -> str:
    s = (text or "").strip().lower()
    s = re.sub(r"[^a-z0-9\u0980-\u09ff]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def clean_channel_name(raw_name: str) -> str:
    return re.sub(r"\s+", " ", (raw_name or "").strip())


def canonical_channel_name(raw_name: str) -> str:
    cleaned = clean_channel_name(raw_name)
    nk = normalize_key(cleaned)
    if not nk:
        return ""
    if nk in ALIAS_MAP:
        return ALIAS_MAP[nk]
    return cleaned


def is_valid_stream_url(url: str) -> bool:
    u = (url or "").strip().lower()
    if not u.startswith(("http://", "https://")):
        return False
    if any(k in u for k in JUNK_URL_KEYWORDS):
        return False
    return (".m3u8" in u) or (".mpd" in u)


def is_junk_channel(name: str, url: str = "") -> bool:
    n = (name or "").strip().lower()
    u = (url or "").strip().lower()
    if not n or len(n) < 2 or n.isdigit():
        return True
    if any(k in n for k in JUNK_NAME_KEYWORDS):
        return True
    if url and not is_valid_stream_url(u):
        return True
    return False


def guess_name_from_url(url: str, fallback_index: int = 0) -> str:
    clean_url = url.split("?")[0].rstrip("/")
    parts = clean_url.split("/")
    last = parts[-1].lower() if parts else ""
    if last in {"index.m3u8", "master.m3u8", "playlist.m3u8", "manifest.mpd"} and len(parts) >= 2:
        slug = parts[-2]
    else:
        slug = re.sub(r"\.(?:m3u8|mpd)$", "", last, flags=re.IGNORECASE)

    # র‍্যান্ডম টোকেন/আইডি হলে সাধারণ নাম দেওয়া
    if not slug or len(slug) > 14 or not re.search(r"[a-zA-Z]", slug):
        return f"Ayna Stream {fallback_index}" if fallback_index else "Ayna Stream"

    slug = slug.replace("_", " ").replace("-", " ").strip()
    return canonical_channel_name(slug.title())


def classify_group(name: str, url: str = "", current_group: str = "") -> str:
    g = (current_group or "").strip()
    if g and g.lower() != "general":
        return g
    combined = f"{name} {url}".lower()
    if any(k in combined for k in SPORTS_KEYWORDS):
        return "Sports"
    if any(k in combined for k in BANGLA_KEYWORDS):
        return "Bangla"
    return "Bangla"


def is_bangla_or_sports(group: str) -> bool:
    return (group or "").strip().lower() in {"bangla", "sports"}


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
            raw_name = name_m.group(1).strip() if name_m else ""
            meta = {
                "name": canonical_channel_name(raw_name),
                "group": group_m.group(1).strip() if group_m else "",
                "logo": logo_m.group(1).strip() if logo_m else "",
                "url": "",
                "license_url": "",
                "clear_key": "",
            }
        elif line.startswith("#KODIPROP:") or line.startswith("#EXTVLCOPT:"):
            if meta is not None:
                lic_m = re.search(r"license_key=([^\s]+)", line, re.IGNORECASE)
                if lic_m:
                    val = lic_m.group(1).strip()
                    if val.startswith("http"):
                        meta["license_url"] = val
                    elif ":" in val:
                        meta["clear_key"] = val
        elif line.startswith("#"):
            continue
        else:
            if meta is not None and is_valid_stream_url(line):
                ch_name = meta["name"] or guess_name_from_url(line)
                grp = classify_group(ch_name, line, meta["group"])
                if ch_name and not is_junk_channel(ch_name, line) and is_bangla_or_sports(grp):
                    meta["name"] = ch_name
                    meta["group"] = grp
                    meta["url"] = line
                    items.append(meta)
            meta = None
    return items


def extract_from_json(obj, found, base_url="https://tvsen6.aynaott.com/"):
    if isinstance(obj, list):
        for el in obj:
            extract_from_json(el, found, base_url)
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
            or ""
        ).strip()
        if logo:
            logo = urljoin(base_url, logo)

        group = str(
            obj.get("group")
            or obj.get("group-title")
            or obj.get("category")
            or ""
        ).strip()

        license_url = str(
            obj.get("license_url")
            or obj.get("licenseUrl")
            or obj.get("drm_url")
            or ""
        ).strip()

        kid = str(obj.get("kid") or obj.get("key_id") or "").strip()
        key_val = str(obj.get("key") or obj.get("clear_key") or obj.get("clearKey") or "").strip()
        clear_key = f"{kid}:{key_val}" if (kid and key_val) else (key_val if ":" in key_val else "")

        if is_valid_stream_url(stream_url):
            ch_name = canonical_channel_name(raw_name) or guess_name_from_url(stream_url)
            grp = classify_group(ch_name, stream_url, group)
            if ch_name and not is_junk_channel(ch_name, stream_url) and is_bangla_or_sports(grp):
                found.append({
                    "name": ch_name,
                    "group": grp,
                    "logo": logo,
                    "url": stream_url,
                    "license_url": license_url,
                    "clear_key": clear_key,
                })

        for v in obj.values():
            if isinstance(v, (list, dict)):
                extract_from_json(v, found, base_url)


def scan_text_for_streams(text: str, discovered: list):
    for m_url in list(dict.fromkeys(M3U_PLAYLIST_REGEX.findall(text))):
        clean_m = m_url.replace("\\/", "/")
        try:
            m_res = requests.get(clean_m, headers=HEADERS, timeout=15)
            if m_res.ok and "#EXTINF:" in m_res.text:
                discovered.extend(parse_m3u_text(m_res.text))
        except Exception:
            pass

    for idx, s_url in enumerate(list(dict.fromkeys(STREAM_URL_REGEX.findall(text))), start=1):
        clean_s = s_url.replace("\\/", "/")
        if is_valid_stream_url(clean_s):
            ch_name = guess_name_from_url(clean_s, fallback_index=idx)
            grp = classify_group(ch_name, clean_s, "")
            if ch_name and not is_junk_channel(ch_name, clean_s) and is_bangla_or_sports(grp):
                discovered.append({
                    "name": ch_name,
                    "group": grp,
                    "logo": "",
                    "url": clean_s,
                    "license_url": "",
                    "clear_key": "",
                })


def scrape_ayna_site():
    discovered = []
    visited_js = set()

    for item in AYNA_STREAMS:
        u = (item.get("url") or "").strip()
        if is_valid_stream_url(u):
            nm = canonical_channel_name(item.get("name") or "") or guess_name_from_url(u)
            grp = classify_group(nm, u, item.get("group") or "")
            if is_bangla_or_sports(grp):
                discovered.append({
                    "name": nm,
                    "group": grp,
                    "logo": item.get("logo") or "",
                    "url": u,
                    "license_url": item.get("license_url") or "",
                    "clear_key": item.get("clear_key") or "",
                })

    for site_url in LIVE_SITE_URLS:
        try:
            res = requests.get(site_url, headers=HEADERS, timeout=20)
            if not res.ok:
                continue
            html = res.text
            scan_text_for_streams(html, discovered)

            soup = BeautifulSoup(html, "html.parser")
            next_data = soup.find("script", id="__NEXT_DATA__")
            if next_data and next_data.string:
                try:
                    extract_from_json(json.loads(next_data.string), discovered, site_url)
                except Exception:
                    pass

            for script_tag in soup.find_all("script"):
                src = (script_tag.get("src") or "").strip()
                if not src:
                    continue
                js_url = urljoin(site_url, src)
                if js_url in visited_js:
                    continue
                visited_js.add(js_url)
                try:
                    js_res = requests.get(js_url, headers=HEADERS, timeout=15)
                    if js_res.ok and js_res.text:
                        scan_text_for_streams(js_res.text, discovered)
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
            txt = res.text.strip()
            if txt.startswith("#EXTM3U") or "#EXTINF:" in txt:
                collected.extend(parse_m3u_text(txt))
            else:
                extract_from_json(res.json(), collected)
        except Exception as e:
            print(f"Feed skipped ({feed_url}): {e}")
    return collected


def build_channel_list(incoming_list):
    channel_map = {}
    order_keys = []

    for item in incoming_list:
        c_name = canonical_channel_name(item.get("name") or "")
        url = (item.get("url") or "").strip()
        if not is_valid_stream_url(url):
            continue
        if not c_name or is_junk_channel(c_name, url):
            continue

        grp = classify_group(c_name, url, item.get("group") or "")
        if not is_bangla_or_sports(grp):
            continue

        key = f"{normalize_key(c_name)}::{url}"
        if key not in channel_map:
            channel_map[key] = {
                "name": c_name,
                "group": grp,
                "logo": item.get("logo") or "",
                "url": url,
                "license_url": item.get("license_url") or "",
                "clear_key": item.get("clear_key") or "",
            }
            order_keys.append(key)

    return [channel_map[k] for k in order_keys]


def save_m3u_only(channels):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    lines = ["#EXTM3U"]
    seen_urls = set()
    count = 0

    for ch in channels:
        url = ch["url"]
        if url in seen_urls:
            continue
        seen_urls.add(url)
        lines.append(f'#EXTINF:-1 tvg-logo="{ch.get("logo", "")}" group-title="{ch["group"]}",{ch["name"]}')
        if ch.get("clear_key"):
            lines.append("#KODIPROP:inputstream.adaptive.license_type=clearkey")
            lines.append(f'#KODIPROP:inputstream.adaptive.license_key={ch["clear_key"]}')
        elif ch.get("license_url"):
            lines.append("#KODIPROP:inputstream.adaptive.license_type=com.widevine.alpha")
            lines.append(f'#KODIPROP:inputstream.adaptive.license_key={ch["license_url"]}')
        lines.append(url)
        count += 1

    with open(M3U_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"AynaOTT Bangla & Sports M3U Ready | Total Channels: {count}")


if __name__ == "__main__":
    incoming = scrape_ayna_site() + fetch_external_feeds()
    channels = build_channel_list(incoming)
    save_m3u_only(channels)
