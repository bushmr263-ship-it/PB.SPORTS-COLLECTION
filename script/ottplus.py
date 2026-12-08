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
    "https://ottplus.bd/live-tvs",
    "https://ottplus.bd/channels",
]

SOURCE_FEEDS = []

OTTPLUS_CHANNELS = [
    # Sports
    {"name": "Euro Sport HD", "group": "Sports", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Sports Ten 1 HD", "group": "Sports", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Sports Ten 2 HD", "group": "Sports", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Sports Ten 5 HD", "group": "Sports", "logo": "", "url": "", "status": "active"},
    {"name": "Ten Cricket HD", "group": "Sports", "logo": "", "url": "", "status": "active"},

    # Bangla
    {"name": "Zee Bangla", "group": "Bangla", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Aath", "group": "Bangla", "logo": "", "url": "", "status": "active"},
    {"name": "Channel 1 HD", "group": "Bangla", "logo": "", "url": "", "status": "active"},
    {"name": "Channel S HD", "group": "Bangla", "logo": "", "url": "", "status": "active"},
    {"name": "Rajdhani TV", "group": "Bangla", "logo": "", "url": "", "status": "active"},
    {"name": "Nexus TV", "group": "Bangla", "logo": "", "url": "", "status": "active"},
    {"name": "Mohona TV", "group": "Bangla", "logo": "", "url": "", "status": "active"},
    {"name": "Global TV HD", "group": "Bangla", "logo": "", "url": "", "status": "active"},
    {"name": "Channel 9", "group": "Bangla", "logo": "", "url": "", "status": "active"},
    {"name": "Bijoy TV", "group": "Bangla", "logo": "", "url": "", "status": "active"},
    {"name": "Bangla TV HD", "group": "Bangla", "logo": "", "url": "", "status": "active"},
    {"name": "Asian TV", "group": "Bangla", "logo": "", "url": "", "status": "active"},
    {"name": "Ananda TV", "group": "Bangla", "logo": "", "url": "", "status": "active"},
    {"name": "Movie Bangla", "group": "Bangla Movies", "logo": "", "url": "", "status": "active"},
    {"name": "Zee Bangla Cinema", "group": "Bangla Movies", "logo": "", "url": "", "status": "active"},

    # Hindi & Entertainment
    {"name": "Sony Entertainment SD", "group": "Hindi", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Entertainment HD", "group": "Hindi", "logo": "", "url": "", "status": "active"},
    {"name": "Zee TV", "group": "Hindi", "logo": "", "url": "", "status": "active"},
    {"name": "And TV", "group": "Hindi", "logo": "", "url": "", "status": "active"},
    {"name": "Zee Anmol", "group": "Hindi", "logo": "", "url": "", "status": "active"},
    {"name": "Sony SAB HD", "group": "Hindi", "logo": "", "url": "", "status": "active"},
    {"name": "Zee Cafe HD", "group": "English", "logo": "", "url": "", "status": "active"},
    {"name": "Hum Sitarey", "group": "Entertainment", "logo": "", "url": "", "status": "active"},
    {"name": "Hum TV", "group": "Entertainment", "logo": "", "url": "", "status": "active"},
    {"name": "Hum Masala", "group": "Entertainment", "logo": "", "url": "", "status": "active"},
    {"name": "KBS World", "group": "Entertainment", "logo": "", "url": "", "status": "active"},
    {"name": "NHK World", "group": "Entertainment", "logo": "", "url": "", "status": "active"},
    {"name": "TV5 Monde", "group": "Entertainment", "logo": "", "url": "", "status": "active"},
    {"name": "Arirang", "group": "Entertainment", "logo": "", "url": "", "status": "active"},
    {"name": "Lotus Macau", "group": "Entertainment", "logo": "", "url": "", "status": "active"},

    # Music & Movies
    {"name": "Zing SD", "group": "Music", "logo": "", "url": "", "status": "active"},
    {"name": "B4U Music", "group": "Music", "logo": "", "url": "", "status": "active"},
    {"name": "Zee Action", "group": "Movies", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Max", "group": "Movies", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Max 2", "group": "Movies", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Max HD", "group": "Movies", "logo": "", "url": "", "status": "active"},
    {"name": "Sony Pix HD", "group": "Movies", "logo": "", "url": "", "status": "active"},
    {"name": "B4U Movies", "group": "Movies", "logo": "", "url": "", "status": "active"},
    {"name": "Zee Cinema HD", "group": "Movies", "logo": "", "url": "", "status": "active"},
    {"name": "And Pictures", "group": "Movies", "logo": "", "url": "", "status": "active"},

    # Infotainment & Documentary
    {"name": "Discovery HD", "group": "Infotainment", "logo": "", "url": "", "status": "active"},
    {"name": "Discovery SD", "group": "Infotainment", "logo": "", "url": "", "status": "active"},
    {"name": "Discovery Science", "group": "Infotainment", "logo": "", "url": "", "status": "active"},
    {"name": "Animal Planet HD", "group": "Infotainment", "logo": "", "url": "", "status": "active"},
    {"name": "Animal Planet", "group": "Infotainment", "logo": "", "url": "", "status": "active"},
    {"name": "TLC HD", "group": "Infotainment", "logo": "", "url": "", "status": "active"},
    {"name": "TLC", "group": "Infotainment", "logo": "", "url": "", "status": "active"},
    {"name": "ID HD", "group": "Infotainment", "logo": "", "url": "", "status": "active"},
    {"name": "Turbo India", "group": "Infotainment", "logo": "", "url": "", "status": "active"},

    # Kids
    {"name": "Cartoon Network", "group": "Kids", "logo": "", "url": "", "status": "active"},
    {"name": "Cartoon Network HD", "group": "Kids", "logo": "", "url": "", "status": "active"},
    {"name": "Sony YaY", "group": "Kids", "logo": "", "url": "", "status": "active"},
    {"name": "Pogo", "group": "Kids", "logo": "", "url": "", "status": "active"},
    {"name": "Discovery Kids", "group": "Kids", "logo": "", "url": "", "status": "active"},

    # News & Islamic
    {"name": "Jamuna TV", "group": "News", "logo": "", "url": "", "status": "active"},
    {"name": "Channel 24", "group": "News", "logo": "", "url": "", "status": "active"},
    {"name": "Independent TV", "group": "News", "logo": "", "url": "", "status": "active"},
    {"name": "Star News HD", "group": "News", "logo": "", "url": "", "status": "active"},
    {"name": "Al Jazeera", "group": "News", "logo": "", "url": "", "status": "active"},
    {"name": "CNA", "group": "News", "logo": "", "url": "", "status": "active"},
    {"name": "CNN", "group": "News", "logo": "", "url": "", "status": "active"},
    {"name": "France 24", "group": "News", "logo": "", "url": "", "status": "active"},
    {"name": "Euro News", "group": "News", "logo": "", "url": "", "status": "active"},
    {"name": "CGTN", "group": "News", "logo": "", "url": "", "status": "active"},
    {"name": "TRT World", "group": "News", "logo": "", "url": "", "status": "active"},
    {"name": "Russia Today", "group": "News", "logo": "", "url": "", "status": "active"},
    {"name": "DW TV Asia", "group": "News", "logo": "", "url": "", "status": "active"},
    {"name": "RTR Planeta", "group": "News", "logo": "", "url": "", "status": "active"},
    {"name": "Islamic TV", "group": "Islamic", "logo": "", "url": "", "status": "active"},
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json,text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

M3U8_REGEX = re.compile(
    r'https?://[^\s"\'<>\\]+\.m3u8(?:\?[^\s"\'<>\\]*)?',
    re.IGNORECASE,
)

M3U_PLAYLIST_REGEX = re.compile(
    r'https?://[^\s"\'<>\\]+\.m3u(?:\?[^\s"\'<>\\]*)?',
    re.IGNORECASE,
)

JUNK_NAME_KEYWORDS = [
    "subtitles", ".vtt", "playstore", "app store", "android tv",
    "bottom-nav", "ott plus", "default ad", "campaign"
]

JUNK_URL_KEYWORDS = [
    ".vtt", "chorki.net", "chorki.com", "bongobd.com",
    "/subtitles/", "/ads/", "campaigns/", "google-play", "apple-play", "android-tv"
]

ALIAS_MAP = {
    "hum": "Hum Sitarey",
    "hum sitaray": "Hum Sitarey",
    "hum sitarey": "Hum Sitarey",
    "hum tv": "Hum TV",
    "hum masala": "Hum Masala",
    "sony ent hd": "Sony Entertainment HD",
    "sony entertainmaint hd": "Sony Entertainment HD",
    "sony entertainment hd": "Sony Entertainment HD",
    "sony sab": "Sony SAB HD",
    "sony sab hd": "Sony SAB HD",
    "zee café": "Zee Cafe HD",
    "zee cafe": "Zee Cafe HD",
    "zee cafe hd": "Zee Cafe HD",
    "zee anmol": "Zee Anmol",
    "cn": "Cartoon Network",
    "cartoon network": "Cartoon Network",
    "cn hd": "Cartoon Network HD",
    "cartoon network hd": "Cartoon Network HD",
    "euro sports hd": "Euro Sport HD",
    "euro sport hd": "Euro Sport HD",
    "sony ten 1": "Sony Sports Ten 1 HD",
    "sony sports ten 1 hd": "Sony Sports Ten 1 HD",
    "sony ten 2": "Sony Sports Ten 2 HD",
    "sony sports ten 2 hd": "Sony Sports Ten 2 HD",
    "sony ten 5": "Sony Sports Ten 5 HD",
    "sony sports ten 5 hd": "Sony Sports Ten 5 HD",
    "ten cricket hd": "Ten Cricket HD",
    "al jazeera int": "Al Jazeera",
    "al jazeera": "Al Jazeera",
    "cna sd": "CNA",
    "cna": "CNA",
    "cnn sd": "CNN",
    "cnn": "CNN",
    "france24": "France 24",
    "france 24": "France 24",
    "euro news": "Euro News",
    "cgtn": "CGTN",
    "tv5 monde": "TV5 Monde",
    "trt world": "TRT World",
    "russia today": "Russia Today",
    "dw tv asia": "DW TV Asia",
    "rtr": "RTR Planeta",
    "rtr planeta": "RTR Planeta",
    "kbs world": "KBS World",
    "nhk world": "NHK World",
    "discovery hd": "Discovery HD",
    "star news hd": "Star News HD",
    "jamuna tv": "Jamuna TV",
    "channel 24": "Channel 24",
    "independent tv": "Independent TV",
    "islamic tv": "Islamic TV",
    "channel 1 hd": "Channel 1 HD",
    "channel s hd": "Channel S HD",
    "rajdhani tv": "Rajdhani TV",
    "nexus tv": "Nexus TV",
    "mohona tv": "Mohona TV",
    "global tv hd": "Global TV HD",
    "channel 9": "Channel 9",
    "bijoy tv": "Bijoy TV",
    "bangla tv hd": "Bangla TV HD",
    "asian tv": "Asian TV",
    "ananda tv": "Ananda TV",
}

ALIAS_MAP.update({
    # Sony Aath / Sony Ert aliases
    "sony ert": "Sony Aath",
    "sonyert": "Sony Aath",
    "sonyert hbe": "Sony Aath",
    "sony aath": "Sony Aath",

    # Music & Movies
    "zing sd": "Zing SD",
    "zee action": "Zee Action",
    "zee bangla cinema": "Zee Bangla Cinema",
    "sony max": "Sony Max",
    "sony pix hd": "Sony Pix HD",
    "b4u music": "B4U Music",
    "b4u movies": "B4U Movies",
    "zee cinema hd": "Zee Cinema HD",
    "and picture": "And Pictures",
    "and pictures": "And Pictures",
    "movie bangla": "Movie Bangla",
    "lotus macau": "Lotus Macau",
    "sony max 2": "Sony Max 2",
    "sony max hd": "Sony Max HD",

    # Bangla & News
    "channel s hd": "Channel S HD",
    "bangla tv hd": "Bangla TV HD",
    "bijoy tv": "Bijoy TV",
    "mohona tv": "Mohona TV",
    "rajdhani tv": "Rajdhani TV",
    "nexus tv": "Nexus TV",
    "global tv hd": "Global TV HD",
    "channel 9": "Channel 9",
    "asian tv": "Asian TV",
    "ananda tv": "Ananda TV",
    "channel 1 hd": "Channel 1 HD",
    "jamuna tv": "Jamuna TV",
    "islamic tv": "Islamic TV",
    "star news hd": "Star News HD",
    "channel 24": "Channel 24",
})

EXACT_URL_OWNER = {
    "sony_ten_1_j5wk9mr2xp7tq3v.m3u8": "Sony Sports Ten 1 HD",
    "sony_c1kn7tv9qm3lx5w.m3u8": "Sony Aath",
    "sony_k7nm9px2qw4vz8a.m3u8": "Sony Entertainment HD",
    "sony_ent_hd_k7nm9px2qw4vz8a.m3u8": "Sony Entertainment HD",
}


def normalize_key(text: str) -> str:
    s = (text or "").strip().lower()
    s = s.replace("entertainmaint", "entertainment").replace("café", "cafe")
    s = re.sub(r"[^a-z0-9\u0980-\u09ff]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def is_valid_stream_url(url: str) -> bool:
    u = (url or "").strip().lower()
    if not u.startswith(("http://", "https://")):
        return False
    if any(k in u for k in JUNK_URL_KEYWORDS):
        return False
    return ".m3u8" in u


def is_junk_channel(name: str, url: str = "") -> bool:
    n = (name or "").strip().lower()
    u = (url or "").strip().lower()
    if any(k in n for k in JUNK_NAME_KEYWORDS):
        return True
    if url and not is_valid_stream_url(u):
        return True
    return False


def canonical_channel_name(raw_name: str) -> str:
    nk = normalize_key(raw_name)
    if not nk:
        return ""
    if nk in ALIAS_MAP:
        return ALIAS_MAP[nk]
    for item in OTTPLUS_CHANNELS:
        c_name = item["name"]
        if nk == normalize_key(c_name):
            return c_name
    return (raw_name or "").strip()


def guess_name_from_m3u8(url: str) -> str:
    clean_path = url.split("?")[0].split("/")[-1]
    fname_lower = clean_path.lower()
    if fname_lower in EXACT_URL_OWNER:
        return EXACT_URL_OWNER[fname_lower]
    base = re.sub(r"\.m3u8$", "", clean_path, flags=re.IGNORECASE)
    base = re.sub(r"_[a-z0-9]{6,}$", "", base, flags=re.IGNORECASE)
    base = base.replace("_", " ").replace("-", " ").strip()
    return canonical_channel_name(base)


def get_preferred_group(ch_name: str, current_group: str = "General") -> str:
    nk = normalize_key(ch_name)
    for item in OTTPLUS_CHANNELS:
        if normalize_key(item["name"]) == nk:
            return item["group"]
    return current_group or "General"


def filter_owner_links(ch_name: str, urls: list) -> list:
    cleaned = []
    for u in urls:
        u = (u or "").strip()
        if not is_valid_stream_url(u):
            continue
        fname = u.split("?")[0].split("/")[-1].lower()
        owner = EXACT_URL_OWNER.get(fname)
        # নির্দিষ্ট মালিক জানা থাকলে ভুল চ্যানেলে রাখবে না; নতুন লিংক এলে অটো অ্যাড হবে
        if owner and normalize_key(owner) != normalize_key(ch_name):
            continue
        if u not in cleaned:
            cleaned.append(u)
    return cleaned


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
                "group": group_m.group(1).strip() if group_m else "General",
                "logo": logo_m.group(1).strip() if logo_m else "",
                "url": "",
                "status": "active",
            }
        elif line.startswith("#"):
            continue
        else:
            if meta is not None and is_valid_stream_url(line):
                fname = line.split("?")[0].split("/")[-1].lower()
                ch_name = EXACT_URL_OWNER.get(fname) or meta["name"] or guess_name_from_m3u8(line)
                if ch_name and not is_junk_channel(ch_name, line):
                    meta["name"] = ch_name
                    meta["group"] = get_preferred_group(ch_name, meta["group"])
                    meta["url"] = line
                    items.append(meta)
            meta = None
    return items


def extract_from_json(obj, found):
    if isinstance(obj, list):
        for el in obj:
            extract_from_json(el, found)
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
        group = str(
            obj.get("group")
            or obj.get("group-title")
            or obj.get("category")
            or "General"
        ).strip()

        if is_valid_stream_url(stream_url):
            fname = stream_url.split("?")[0].split("/")[-1].lower()
            ch_name = (
                EXACT_URL_OWNER.get(fname)
                or canonical_channel_name(raw_name)
                or guess_name_from_m3u8(stream_url)
            )
            if ch_name and not is_junk_channel(ch_name, stream_url):
                found.append({
                    "name": ch_name,
                    "group": get_preferred_group(ch_name, group),
                    "logo": logo,
                    "url": stream_url,
                    "status": "active",
                })

        for v in obj.values():
            if isinstance(v, (list, dict)):
                extract_from_json(v, found)


def scrape_live_sites():
    discovered = []

    for site_url in LIVE_SITE_URLS:
        try:
            res = requests.get(site_url, headers=HEADERS, timeout=20)
            if not res.ok:
                continue
            html = res.text

            for m_url in list(dict.fromkeys(M3U_PLAYLIST_REGEX.findall(html))):
                clean_m = m_url.replace("\\/", "/")
                try:
                    m_res = requests.get(clean_m, headers=HEADERS, timeout=15)
                    if m_res.ok and "#EXTINF:" in m_res.text:
                        discovered.extend(parse_m3u_text(m_res.text))
                except Exception:
                    pass

            for s_url in list(dict.fromkeys(M3U8_REGEX.findall(html))):
                clean_s = s_url.replace("\\/", "/")
                if is_valid_stream_url(clean_s):
                    ch_name = guess_name_from_m3u8(clean_s)
                    if ch_name and not is_junk_channel(ch_name, clean_s):
                        discovered.append({
                            "name": ch_name,
                            "group": get_preferred_group(ch_name),
                            "logo": "",
                            "url": clean_s,
                            "status": "active",
                        })

            soup = BeautifulSoup(html, "html.parser")

            next_data = soup.find("script", id="__NEXT_DATA__")
            if next_data and next_data.string:
                try:
                    extract_from_json(json.loads(next_data.string), discovered)
                except Exception:
                    pass

            for img in soup.find_all("img"):
                alt_t = (img.get("alt") or img.get("title") or "").strip()
                src = (img.get("src") or img.get("data-src") or "").strip()
                full_logo = urljoin(site_url, src) if src else ""
                c_name = canonical_channel_name(alt_t)
                if c_name and not is_junk_channel(c_name, ""):
                    discovered.append({
                        "name": c_name,
                        "group": get_preferred_group(c_name),
                        "logo": full_logo,
                        "url": "",
                        "status": "active",
                    })

            api_urls = re.findall(
                r'https?://[^\s"\'<>\\]*(?:api|channel|stream|live|iptv|playlist)[^\s"\'<>\\]*',
                html,
                re.IGNORECASE,
            )
            for api_u in list(dict.fromkeys(api_urls))[:20]:
                clean_api = api_u.replace("\\/", "/")
                if any(k in clean_api.lower() for k in JUNK_URL_KEYWORDS):
                    continue
                try:
                    a_res = requests.get(clean_api, headers=HEADERS, timeout=12)
                    if not a_res.ok:
                        continue
                    txt = a_res.text.strip()
                    if "#EXTINF:" in txt:
                        discovered.extend(parse_m3u_text(txt))
                    elif txt.startswith("{") or txt.startswith("["):
                        extract_from_json(a_res.json(), discovered)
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
        c_name = canonical_channel_name(raw_name)
        if not c_name or is_junk_channel(c_name, ""):
            continue
        key = normalize_key(c_name)
        raw_links = (ch.get("links") or []) + ([ch["url"].strip()] if ch.get("url") else [])
        valid_links = filter_owner_links(c_name, raw_links)

        if key in merged_map:
            prev = merged_map[key]
            for l in valid_links:
                if l not in prev["links"]:
                    prev["links"].append(l)
            prev["url"] = prev["links"][-1] if prev["links"] else ""
            if ch.get("logo") and not prev.get("logo"):
                prev["logo"] = ch["logo"]
            prev["group"] = get_preferred_group(c_name, prev.get("group"))
        else:
            ch["name"] = c_name
            ch["group"] = get_preferred_group(c_name, ch.get("group"))
            ch["links"] = valid_links
            ch["url"] = valid_links[-1] if valid_links else ""
            merged_map[key] = ch
            order_keys.append(key)

    added_ch = 0
    added_links = 0

    for item in incoming_list:
        raw_name = (item.get("name") or "").strip()
        c_name = canonical_channel_name(raw_name)
        if not c_name or is_junk_channel(c_name, ""):
            continue
        key = normalize_key(c_name)

        new_url = (item.get("url") or "").strip()
        new_links = filter_owner_links(c_name, [new_url]) if new_url else []

        if key in merged_map:
            existing_ch = merged_map[key]
            existing_links = filter_owner_links(
                c_name,
                (existing_ch.get("links") or []) + ([existing_ch["url"].strip()] if existing_ch.get("url") else [])
            )

            changed = False
            for link in new_links:
                if link not in existing_links:
                    # নতুন লিংক এলে লিস্টে যোগ হবে এবং লেটেস্ট লিংক হিসেবে সেট হবে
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
            pref_g = get_preferred_group(c_name, existing_ch.get("group"))
            if pref_g != existing_ch.get("group"):
                existing_ch["group"] = pref_g
                changed = True
            existing_ch["status"] = "active"
            if changed:
                existing_ch["updated_at"] = now_iso
        else:
            if not new_links:
                continue
            merged_map[key] = {
                "name": c_name,
                "group": get_preferred_group(c_name, item.get("group")),
                "logo": item.get("logo") or "",
                "url": new_links[-1],
                "links": new_links,
                "status": "active",
                "added_at": now_iso,
                "updated_at": now_iso,
            }
            order_keys.append(key)
            added_ch += 1

    print(f"OTTPlus Clean Total: {len(order_keys)} | New Channels: {added_ch} | New Links Added: {added_links}")
    return [merged_map[k] for k in order_keys]


def save_outputs(channels):
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    with open(JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(channels, f, ensure_ascii=False, indent=2)

    m3u_lines = ["#EXTM3U"]
    seen_urls = set()

    for ch in channels:
        name = ch.get("name", "TV Channel")
        logo = ch.get("logo", "")
        group = ch.get("group") or "General"
        links = filter_owner_links(
            name,
            (ch.get("links") or []) + ([ch["url"].strip()] if ch.get("url") else [])
        )

        # নতুন আসা লিংক আগে দেখাবে (reverse) যাতে প্লেয়ার সর্বশেষ লিংক সহজে পায়
        for link in reversed(links):
            if link in seen_urls:
                continue
            seen_urls.add(link)
            m3u_lines.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{group}",{name}')
            m3u_lines.append(link)

    with open(M3U_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(m3u_lines) + "\n")


if __name__ == "__main__":
    existing = load_existing()
    incoming = OTTPLUS_CHANNELS + scrape_live_sites() + fetch_external_feeds()
    final_channels = merge_channels(existing, incoming)
    save_outputs(final_channels)
