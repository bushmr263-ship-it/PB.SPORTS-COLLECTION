import json
import os
import re
from html import unescape
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

OUTPUT_DIR = "ottplus_folder"
M3U_FILE = os.path.join(OUTPUT_DIR, "ottplus.m3u")
DEBUG_JSON_FILE = os.path.join(OUTPUT_DIR, "ottplus_debug.json")

LIVE_SITE_URLS = [
    "https://ottplus.bd/",
    "https://ottplus.bd/live-tv",
    "https://ottplus.bd/live-tvs",
    "https://ottplus.bd/channels",
    "https://ottplus.bd/live-tvs/tv-categories/music-movies",
]

# চাইলে বাইরে থেকে M3U/JSON ফিড দিন; env var OTTPLUS_FEEDS দিয়েও (comma-separated) দিতে পারেন
ENV_FEEDS = [u.strip() for u in os.getenv("OTTPLUS_FEEDS", "").split(",") if u.strip()]
SOURCE_FEEDS = [] + ENV_FEEDS

OTTPLUS_CHANNELS = [
    # Sports
    {"name": "Euro Sport HD", "group": "Sports", "logo": "", "url": ""},
    {"name": "Sony Sports Ten 1 HD", "group": "Sports", "logo": "", "url": ""},
    {"name": "Sony Sports Ten 2 HD", "group": "Sports", "logo": "", "url": ""},
    {"name": "Sony Sports Ten 5 HD", "group": "Sports", "logo": "", "url": ""},
    {"name": "Ten Cricket HD", "group": "Sports", "logo": "", "url": ""},

    # Bangla
    {"name": "Zee Bangla", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Sony Aath", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Channel 1 HD", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Channel S HD", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Rajdhani TV", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Nexus TV", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Nagorik TV", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Mohona TV", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Global TV HD", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Channel 9", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Bijoy TV", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Bangla TV HD", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Asian TV", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Ananda TV", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Movie Bangla", "group": "Bangla Movies", "logo": "", "url": ""},
    {"name": "Zee Bangla Cinema", "group": "Bangla Movies", "logo": "", "url": ""},

    # Hindi & Entertainment
    {"name": "Sony Entertainment SD", "group": "Hindi", "logo": "", "url": ""},
    {"name": "Sony Entertainment HD", "group": "Hindi", "logo": "", "url": ""},
    {"name": "Zee TV", "group": "Hindi", "logo": "", "url": ""},
    {"name": "And TV", "group": "Hindi", "logo": "", "url": ""},
    {"name": "Zee Anmol", "group": "Hindi", "logo": "", "url": ""},
    {"name": "Sony SAB HD", "group": "Hindi", "logo": "", "url": ""},
    {"name": "Zee Cafe HD", "group": "English", "logo": "", "url": ""},
    {"name": "Hum Sitarey", "group": "Entertainment", "logo": "", "url": ""},
    {"name": "Hum TV", "group": "Entertainment", "logo": "", "url": ""},
    {"name": "Hum Masala", "group": "Entertainment", "logo": "", "url": ""},
    {"name": "KBS World", "group": "Entertainment", "logo": "", "url": ""},
    {"name": "NHK World", "group": "Entertainment", "logo": "", "url": ""},
    {"name": "TV5 Monde", "group": "Entertainment", "logo": "", "url": ""},
    {"name": "Arirang", "group": "Entertainment", "logo": "", "url": ""},
    {"name": "Lotus Macau", "group": "Entertainment", "logo": "", "url": ""},

    # Music & Movies
    {"name": "Zing SD", "group": "Music", "logo": "", "url": ""},
    {"name": "B4U Music", "group": "Music", "logo": "", "url": ""},
    {"name": "Zee Action", "group": "Movies", "logo": "", "url": ""},
    {"name": "Sony Max", "group": "Movies", "logo": "", "url": ""},
    {"name": "Sony Max 2", "group": "Movies", "logo": "", "url": ""},
    {"name": "Sony Max HD", "group": "Movies", "logo": "", "url": ""},
    {"name": "Sony Pix HD", "group": "Movies", "logo": "", "url": ""},
    {"name": "B4U Movies", "group": "Movies", "logo": "", "url": ""},
    {"name": "Zee Cinema HD", "group": "Movies", "logo": "", "url": ""},
    {"name": "And Pictures", "group": "Movies", "logo": "", "url": ""},

    # Infotainment & Documentary
    {"name": "Discovery HD", "group": "Infotainment", "logo": "", "url": ""},
    {"name": "Discovery SD", "group": "Infotainment", "logo": "", "url": ""},
    {"name": "Discovery Science", "group": "Infotainment", "logo": "", "url": ""},
    {"name": "Animal Planet HD", "group": "Infotainment", "logo": "", "url": ""},
    {"name": "Animal Planet", "group": "Infotainment", "logo": "", "url": ""},
    {"name": "TLC HD", "group": "Infotainment", "logo": "", "url": ""},
    {"name": "TLC", "group": "Infotainment", "logo": "", "url": ""},
    {"name": "ID HD", "group": "Infotainment", "logo": "", "url": ""},
    {"name": "Turbo India", "group": "Infotainment", "logo": "", "url": ""},

    # Kids
    {"name": "Cartoon Network", "group": "Kids", "logo": "", "url": ""},
    {"name": "Cartoon Network HD", "group": "Kids", "logo": "", "url": ""},
    {"name": "Sony YaY", "group": "Kids", "logo": "", "url": ""},
    {"name": "Pogo", "group": "Kids", "logo": "", "url": ""},
    {"name": "Discovery Kids", "group": "Kids", "logo": "", "url": ""},

    # News & Islamic
    {"name": "Jamuna TV", "group": "News", "logo": "", "url": ""},
    {"name": "Channel 24", "group": "News", "logo": "", "url": ""},
    {"name": "Independent TV", "group": "News", "logo": "", "url": ""},
    {"name": "Star News HD", "group": "News", "logo": "", "url": ""},
    {"name": "Al Jazeera", "group": "News", "logo": "", "url": ""},
    {"name": "CNA", "group": "News", "logo": "", "url": ""},
    {"name": "CNN", "group": "News", "logo": "", "url": ""},
    {"name": "France 24", "group": "News", "logo": "", "url": ""},
    {"name": "Euro News", "group": "News", "logo": "", "url": ""},
    {"name": "CGTN", "group": "News", "logo": "", "url": ""},
    {"name": "TRT World", "group": "News", "logo": "", "url": ""},
    {"name": "Russia Today", "group": "News", "logo": "", "url": ""},
    {"name": "DW TV Asia", "group": "News", "logo": "", "url": ""},
    {"name": "RTR Planeta", "group": "News", "logo": "", "url": ""},
    {"name": "Islamic TV", "group": "Islamic", "logo": "", "url": ""},
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json,text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Referer": "https://ottplus.bd/",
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
    "nagorik": "Nagorik TV",
    "nagorik tv": "Nagorik TV",
    "nagorik tv hd": "Nagorik TV",
    "hum": "Hum Sitarey",
    "hum sitaray": "Hum Sitarey",
    "hum sitarey": "Hum Sitarey",
    "hum tv": "Hum TV",
    "hum masala": "Hum Masala",
    "sony ent hd": "Sony Entertainment HD",
    "sony entertainmaint hd": "Sony Entertainment HD",
    "sony entertainment hd": "Sony Entertainment HD",
    "sony ent sd": "Sony Entertainment SD",
    "sony entertainment sd": "Sony Entertainment SD",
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
    "sony ert": "Sony Aath",
    "sonyert": "Sony Aath",
    "sonyert hbe": "Sony Aath",
    "sony aath": "Sony Aath",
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
}

# যে লিংকগুলো ভুল চ্যানেলে যেত সেগুলো নির্দিষ্ট চ্যানেলে আটকে রাখা হয়েছে
EXACT_URL_OWNER = {
    "sony_c1kn7tv9qm3lx5w.m3u8": "Sony Aath",
}

BASE_GROUP_MAP = {
    normalize_key(item["name"]): item["group"] for item in OTTPLUS_CHANNELS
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
    base = re.sub(r"\.m3u8$", "", clean_path, flags=re.IGNORECASE)
    base = re.sub(r"_[a-z0-9]{6,}$", "", base, flags=re.IGNORECASE)
    base = base.replace("_", " ").replace("-", " ").strip()
    return canonical_channel_name(base)


def infer_group_for_new_channel(ch_name: str, current_group: str = "General") -> str:
    nk = normalize_key(ch_name)
    if nk in BASE_GROUP_MAP:
        return BASE_GROUP_MAP[nk]
    if current_group and current_group.lower() != "general":
        return current_group

    low = ch_name.lower()
    if any(k in low for k in ("sport", "ten ", "cricket", "euro sport", "willow", "bein")):
        return "Sports"
    if any(k in low for k in ("news", "jamuna", "24", "independent", "cnn", "bbc", "al jazeera", "dw", "trt")):
        return "News"
    if any(k in low for k in ("kids", "cartoon", "pogo", "nick", "yay")):
        return "Kids"
    if any(k in low for k in ("music", "zing", "9xm", "mtv")):
        return "Music"
    if any(k in low for k in ("movie", "cinema", "pix", "action", "pictures")):
        return "Movies"
    if any(k in low for k in ("bangla", "jalsha", "nagorik", "somoy", "ekattor", "rtv", "ntv", "deepto")):
        return "Bangla"
    return "New Channels"


def is_link_allowed_for_channel(ch_name: str, url: str) -> bool:
    if not is_valid_stream_url(url):
        return False
    fname = url.split("?")[0].split("/")[-1].lower()
    owner = EXACT_URL_OWNER.get(fname)
    if owner and normalize_key(owner) != normalize_key(ch_name):
        return False
    return True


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
            c_name = canonical_channel_name(raw_name)
            meta = {
                "name": c_name,
                "group": infer_group_for_new_channel(c_name, group_m.group(1).strip() if group_m else "General"),
                "logo": logo_m.group(1).strip() if logo_m else "",
                "url": "",
            }
        elif line.startswith("#"):
            continue
        else:
            if meta is not None and is_valid_stream_url(line):
                ch_name = meta["name"] or guess_name_from_m3u8(line)
                if ch_name and not is_junk_channel(ch_name, line):
                    meta["name"] = ch_name
                    meta["group"] = infer_group_for_new_channel(ch_name, meta["group"])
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
            ch_name = canonical_channel_name(raw_name) or guess_name_from_m3u8(stream_url)
            if ch_name and not is_junk_channel(ch_name, stream_url):
                found.append({
                    "name": ch_name,
                    "group": infer_group_for_new_channel(ch_name, group),
                    "logo": logo,
                    "url": stream_url,
                })

        for v in obj.values():
            if isinstance(v, (list, dict)):
                extract_from_json(v, found)


def scrape_live_sites():
    discovered = []
    session = requests.Session()
    session.headers.update(HEADERS)

    for site_url in LIVE_SITE_URLS:
        try:
            res = session.get(site_url, timeout=20)
            print(f"[SITE] {site_url} -> HTTP {res.status_code} ({len(res.text)} bytes)")
            if not res.ok:
                continue
            html = unescape(res.text)

            for m_url in list(dict.fromkeys(M3U_PLAYLIST_REGEX.findall(html))):
                clean_m = m_url.replace("\\/", "/")
                try:
                    m_res = session.get(clean_m, timeout=15)
                    if m_res.ok and "#EXTINF:" in m_res.text:
                        parsed = parse_m3u_text(m_res.text)
                        print(f"  [M3U] {clean_m} -> {len(parsed)} items")
                        discovered.extend(parsed)
                except Exception as e:
                    print(f"  [M3U ERR] {clean_m}: {e}")

            m3u8_hits = list(dict.fromkeys(M3U8_REGEX.findall(html)))
            if m3u8_hits:
                print(f"  [M3U8 HTML] {len(m3u8_hits)} hits")
            for s_url in m3u8_hits:
                clean_s = s_url.replace("\\/", "/")
                if is_valid_stream_url(clean_s):
                    ch_name = guess_name_from_m3u8(clean_s)
                    if ch_name and not is_junk_channel(ch_name, clean_s):
                        discovered.append({
                            "name": ch_name,
                            "group": infer_group_for_new_channel(ch_name),
                            "logo": "",
                            "url": clean_s,
                        })

            soup = BeautifulSoup(html, "html.parser")

            next_data = soup.find("script", id="__NEXT_DATA__")
            if next_data and next_data.string:
                try:
                    before = len(discovered)
                    extract_from_json(json.loads(next_data.string), discovered)
                    print(f"  [NEXT_DATA] +{len(discovered) - before} items")
                except Exception as e:
                    print(f"  [NEXT_DATA ERR] {e}")

            for img in soup.find_all("img"):
                alt_t = (img.get("alt") or img.get("title") or "").strip()
                src = (img.get("src") or img.get("data-src") or "").strip()
                full_logo = urljoin(site_url, src) if src else ""
                c_name = canonical_channel_name(alt_t)
                if c_name and not is_junk_channel(c_name, ""):
                    discovered.append({
                        "name": c_name,
                        "group": infer_group_for_new_channel(c_name),
                        "logo": full_logo,
                        "url": "",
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
                    a_res = session.get(clean_api, timeout=12)
                    if not a_res.ok:
                        continue
                    txt = a_res.text.strip()
                    before = len(discovered)
                    if "#EXTINF:" in txt:
                        discovered.extend(parse_m3u_text(txt))
                    elif txt.startswith("{") or txt.startswith("["):
                        extract_from_json(a_res.json(), discovered)
                    if len(discovered) > before:
                        print(f"  [API] {clean_api} -> +{len(discovered) - before} items")
                except Exception:
                    pass

        except Exception as e:
            print(f"[SCRAPE SKIP] {site_url}: {e}")

    return discovered


def fetch_external_feeds():
    collected = []
    session = requests.Session()
    session.headers.update(HEADERS)

    for feed_url in SOURCE_FEEDS:
        feed_url = (feed_url or "").strip()
        if not feed_url:
            continue
        try:
            res = session.get(feed_url, timeout=20)
            res.raise_for_status()
            txt = res.text.strip()
            if txt.startswith("#EXTM3U") or "#EXTINF:" in txt:
                collected.extend(parse_m3u_text(txt))
            else:
                extract_from_json(res.json(), collected)
            print(f"[FEED] {feed_url} -> total collected {len(collected)}")
        except Exception as e:
            print(f"[FEED SKIP] {feed_url}: {e}")
    return collected


def build_channel_list(incoming_list):
    channel_map = {}
    order_keys = []

    # 1. Base channels (order preserved)
    for base_ch in OTTPLUS_CHANNELS:
        c_name = canonical_channel_name(base_ch["name"])
        if not c_name or is_junk_channel(c_name, ""):
            continue
        key = normalize_key(c_name)
        if key not in channel_map:
            channel_map[key] = {
                "name": c_name,
                "group": infer_group_for_new_channel(c_name, base_ch.get("group")),
                "logo": base_ch.get("logo") or "",
                "links": [],
                "is_new": False,
            }
            order_keys.append(key)

    # 2. Incoming channels (existing + any newly discovered channel with link)
    new_channels_added = 0
    for item in incoming_list:
        raw_name = (item.get("name") or "").strip()
        c_name = canonical_channel_name(raw_name)
        if not c_name or is_junk_channel(c_name, ""):
            continue
        key = normalize_key(c_name)
        stream_url = (item.get("url") or "").strip()
        logo = (item.get("logo") or "").strip()

        if key not in channel_map:
            # শুধু তখনই নতুন চ্যানেল হিসেবে যোগ হবে যখন valid stream URL আছে
            if not stream_url or not is_valid_stream_url(stream_url):
                continue
            channel_map[key] = {
                "name": c_name,
                "group": infer_group_for_new_channel(c_name, item.get("group")),
                "logo": logo,
                "links": [],
                "is_new": True,
            }
            order_keys.append(key)
            new_channels_added += 1

        entry = channel_map[key]
        if logo and not entry.get("logo"):
            entry["logo"] = logo
        entry["group"] = infer_group_for_new_channel(c_name, entry.get("group"))

        if stream_url and is_link_allowed_for_channel(c_name, stream_url):
            if stream_url not in entry["links"]:
                entry["links"].append(stream_url)

    print(f"[BUILD] Total channels: {len(order_keys)} | New channels with links: {new_channels_added}")
    return [channel_map[k] for k in order_keys]


def save_m3u_only(channels):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    m3u_lines = ["#EXTM3U"]
    seen_urls = set()
    included_channels = 0
    new_included = 0
    debug_items = []

    for ch in channels:
        name = ch.get("name", "TV Channel")
        logo = ch.get("logo", "")
        group = ch.get("group") or "General"
        is_new = bool(ch.get("is_new"))
        links = [u for u in (ch.get("links") or []) if is_link_allowed_for_channel(name, u)]

        added_for_this_ch = 0
        for link in links:
            if link in seen_urls:
                continue
            seen_urls.add(link)
            m3u_lines.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{group}",{name}')
            m3u_lines.append(link)
            added_for_this_ch += 1

        if added_for_this_ch > 0:
            included_channels += 1
            if is_new:
                new_included += 1

        debug_items.append({
            "name": name,
            "group": group,
            "is_new": is_new,
            "links_count": len(links),
            "links": links,
        })

    with open(M3U_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(m3u_lines) + "\n")

    with open(DEBUG_JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(debug_items, f, indent=2, ensure_ascii=False)

    print(
        f"OTTPlus M3U Ready | Active Streams: {len(seen_urls)} | "
        f"Channels with Streams: {included_channels} | New Channels Added: {new_included}"
    )


if __name__ == "__main__":
    incoming = scrape_live_sites() + fetch_external_feeds()
    print(f"[RAW] Incoming items: {len(incoming)} | With URL: {sum(1 for x in incoming if x.get('url'))}")
    channels = build_channel_list(incoming)
    save_m3u_only(channels)
