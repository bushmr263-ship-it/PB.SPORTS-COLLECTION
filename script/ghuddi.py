import json
import os
import re
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

OUTPUT_DIR = "ghuddi_folder"
M3U_FILE = os.path.join(OUTPUT_DIR, "ghuddi.m3u")

LIVE_SITE_URLS = [
    "https://ghuddi.tv/Live-TVs",
    "https://ghuddi.tv/",
]

SOURCE_FEEDS = []

GHUDDI_CHANNELS = [
    # Bangla & General Entertainment
    {"name": "SATV", "group": "Bangla", "logo": "", "url": ""},
    {"name": "BTV", "group": "Bangla", "logo": "", "url": ""},
    {"name": "BTV World", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Asian TV", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Bijoy TV", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Nexus Television", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Global TV HD", "group": "Bangla", "logo": "", "url": ""},
    {"name": "ATN Bangla", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Bangla Vision", "group": "Bangla", "logo": "", "url": ""},
    {"name": "NTV", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Channel 9", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Mohona TV", "group": "Bangla", "logo": "", "url": ""},
    {"name": "MyTV", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Ananda TV", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Desh TV", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Ekushey TV", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Bangla TV", "group": "Bangla", "logo": "", "url": ""},
    {"name": "Bangla TV Europe", "group": "Bangla", "logo": "", "url": ""},

    # News
    {"name": "Channel 24", "group": "News", "logo": "", "url": ""},
    {"name": "Ekhon", "group": "News", "logo": "", "url": ""},
    {"name": "News24", "group": "News", "logo": "", "url": ""},
    {"name": "Ekattor TV", "group": "News", "logo": "", "url": ""},
    {"name": "DBC News", "group": "News", "logo": "", "url": ""},
    {"name": "Somoy TV", "group": "News", "logo": "", "url": ""},
    {"name": "Jamuna TV", "group": "News", "logo": "", "url": ""},
    {"name": "ATN News", "group": "News", "logo": "", "url": ""},
    {"name": "BTV News", "group": "News", "logo": "", "url": ""},
    {"name": "CNN", "group": "News", "logo": "", "url": ""},
    {"name": "Al Jazeera", "group": "News", "logo": "", "url": ""},

    # Kids & Infotainment
    {"name": "Cartoon Network", "group": "Kids", "logo": "", "url": ""},
    {"name": "Discovery", "group": "Infotainment", "logo": "", "url": ""},
    {"name": "TLC", "group": "Infotainment", "logo": "", "url": ""},
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json,text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Referer": "https://ghuddi.tv/",
}

STREAM_REGEX = re.compile(
    r'https?://[^\s"\'<>\\]+\.(?:m3u8|mpd)(?:\?[^\s"\'<>\\]*)?',
    re.IGNORECASE,
)

M3U_PLAYLIST_REGEX = re.compile(
    r'https?://[^\s"\'<>\\]+\.m3u(?:\?[^\s"\'<>\\]*)?',
    re.IGNORECASE,
)

JUNK_NAME_KEYWORDS = [
    "subtitles", ".vtt", "playstore", "app store", "android tv",
    "watch now", "view more", "login", "logout", "subscribe",
    "ghuddi", "live tv", "live tvs", "home", "originals", "films",
    "series", "drama", "tv shows", "documentary", "about us",
    "contact us", "terms of use", "privacy policy", "faq", "refund policy",
    "previous slide", "next slide", "help", "copyright"
]

JUNK_URL_KEYWORDS = [
    ".vtt", "/subtitles/", "/ads/", "google-play", "apple-play", "android-tv"
]

ALIAS_MAP = {
    "satv": "SATV",
    "sat tv": "SATV",
    "btv": "BTV",
    "btv world": "BTV World",
    "btv news": "BTV News",
    "asian tv": "Asian TV",
    "bijoy tv": "Bijoy TV",
    "nexus television": "Nexus Television",
    "nexus tv": "Nexus Television",
    "channel 24": "Channel 24",
    "ekhon": "Ekhon",
    "global tv hd": "Global TV HD",
    "global hd": "Global TV HD",
    "news24": "News24",
    "news 24": "News24",
    "atn bangla": "ATN Bangla",
    "ekattor tv": "Ekattor TV",
    "ekattor": "Ekattor TV",
    "bangla vision": "Bangla Vision",
    "ntv": "NTV",
    "dbc news": "DBC News",
    "dbc": "DBC News",
    "channel 9": "Channel 9",
    "somoy tv": "Somoy TV",
    "somoy": "Somoy TV",
    "jamuna tv": "Jamuna TV",
    "jamuna": "Jamuna TV",
    "mohona tv": "Mohona TV",
    "mytv": "MyTV",
    "my tv": "MyTV",
    "ananda tv": "Ananda TV",
    "desh tv": "Desh TV",
    "atn news": "ATN News",
    "ekushey tv": "Ekushey TV",
    "etv": "Ekushey TV",
    "bangla tv": "Bangla TV",
    "bangla tv europe": "Bangla TV Europe",
    "cnn": "CNN",
    "al jazeera": "Al Jazeera",
    "cn": "Cartoon Network",
    "cartoon network": "Cartoon Network",
    "discovery": "Discovery",
    "tlc": "TLC",
}

EXACT_URL_OWNER = {}


def normalize_key(text: str) -> str:
    s = (text or "").strip().lower()
    s = re.sub(r"[^a-z0-9\u0980-\u09ff]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def is_valid_stream_url(url: str) -> bool:
    u = (url or "").strip().lower()
    if not u.startswith(("http://", "https://")):
        return False
    if any(k in u for k in JUNK_URL_KEYWORDS):
        return False
    return ".m3u8" in u or ".mpd" in u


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
    for item in GHUDDI_CHANNELS:
        c_name = item["name"]
        if nk == normalize_key(c_name):
            return c_name
    return ""


def guess_name_from_stream(url: str) -> str:
    clean_path = url.split("?")[0].split("/")[-1]
    base = re.sub(r"\.(?:m3u8|mpd)$", "", clean_path, flags=re.IGNORECASE)
    base = re.sub(r"_[a-z0-9]{6,}$", "", base, flags=re.IGNORECASE)
    base = base.replace("_", " ").replace("-", " ").strip()
    return canonical_channel_name(base)


def get_preferred_group(ch_name: str, current_group: str = "General") -> str:
    nk = normalize_key(ch_name)
    for item in GHUDDI_CHANNELS:
        if normalize_key(item["name"]) == nk:
            return item["group"]
    return current_group or "General"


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
            meta = {
                "name": canonical_channel_name(raw_name),
                "group": group_m.group(1).strip() if group_m else "General",
                "logo": logo_m.group(1).strip() if logo_m else "",
                "url": "",
            }
        elif line.startswith("#"):
            continue
        else:
            if meta is not None and is_valid_stream_url(line):
                ch_name = meta["name"] or guess_name_from_stream(line)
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
        group = str(
            obj.get("group")
            or obj.get("group-title")
            or obj.get("category")
            or "General"
        ).strip()

        if is_valid_stream_url(stream_url):
            ch_name = canonical_channel_name(raw_name) or guess_name_from_stream(stream_url)
            if ch_name and not is_junk_channel(ch_name, stream_url):
                found.append({
                    "name": ch_name,
                    "group": get_preferred_group(ch_name, group),
                    "logo": logo,
                    "url": stream_url,
                })
        elif raw_name:
            c_name = canonical_channel_name(raw_name)
            if c_name and not is_junk_channel(c_name, ""):
                found.append({
                    "name": c_name,
                    "group": get_preferred_group(c_name, group),
                    "logo": logo,
                    "url": "",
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

            for s_url in list(dict.fromkeys(STREAM_REGEX.findall(html))):
                clean_s = s_url.replace("\\/", "/")
                if is_valid_stream_url(clean_s):
                    ch_name = guess_name_from_stream(clean_s)
                    if ch_name and not is_junk_channel(ch_name, clean_s):
                        discovered.append({
                            "name": ch_name,
                            "group": get_preferred_group(ch_name),
                            "logo": "",
                            "url": clean_s,
                        })

            soup = BeautifulSoup(html, "html.parser")

            next_data = soup.find("script", id="__NEXT_DATA__")
            if next_data and next_data.string:
                try:
                    extract_from_json(json.loads(next_data.string), discovered)
                except Exception:
                    pass

            for tag in soup.find_all(["a", "h3", "h4", "h5", "span", "p", "img"]):
                if tag.name == "img":
                    raw_t = (tag.get("alt") or tag.get("title") or "").strip()
                    src = (tag.get("src") or tag.get("data-src") or "").strip()
                    full_logo = urljoin(site_url, src) if src else ""
                else:
                    raw_t = (tag.get_text(" ", strip=True) or "").strip()
                    full_logo = ""

                c_name = canonical_channel_name(raw_t)
                if c_name and not is_junk_channel(c_name, ""):
                    discovered.append({
                        "name": c_name,
                        "group": get_preferred_group(c_name),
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


def build_channel_list(incoming_list):
    channel_map = {}
    order_keys = []

    for base_ch in GHUDDI_CHANNELS:
        c_name = canonical_channel_name(base_ch["name"])
        if not c_name or is_junk_channel(c_name, ""):
            continue
        key = normalize_key(c_name)
        if key not in channel_map:
            channel_map[key] = {
                "name": c_name,
                "group": get_preferred_group(c_name, base_ch.get("group")),
                "logo": base_ch.get("logo") or "",
                "links": [],
            }
            order_keys.append(key)

    for item in incoming_list:
        raw_name = (item.get("name") or "").strip()
        c_name = canonical_channel_name(raw_name)
        if not c_name or is_junk_channel(c_name, ""):
            continue
        key = normalize_key(c_name)
        stream_url = (item.get("url") or "").strip()
        logo = (item.get("logo") or "").strip()

        if key not in channel_map:
            channel_map[key] = {
                "name": c_name,
                "group": get_preferred_group(c_name, item.get("group")),
                "logo": logo,
                "links": [],
            }
            order_keys.append(key)

        entry = channel_map[key]
        if logo and not entry.get("logo"):
            entry["logo"] = logo
        entry["group"] = get_preferred_group(c_name, entry.get("group"))

        if stream_url and is_link_allowed_for_channel(c_name, stream_url):
            if stream_url not in entry["links"]:
                entry["links"].append(stream_url)

    return [channel_map[k] for k in order_keys]


def save_m3u_only(channels):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    m3u_lines = ["#EXTM3U"]
    seen_urls = set()
    included_channels = 0
    detected_names = 0

    for ch in channels:
        name = ch.get("name", "TV Channel")
        logo = ch.get("logo", "")
        group = ch.get("group") or "General"
        links = [
            u for u in (ch.get("links") or [])
            if is_link_allowed_for_channel(name, u)
        ]

        if links:
            detected_names += 1

        added_for_this_ch = 0
        for link in reversed(links):
            if link in seen_urls:
                continue
            seen_urls.add(link)
            m3u_lines.append(
                f'#EXTINF:-1 tvg-logo="{logo}" group-title="{group}",{name}'
            )
            m3u_lines.append(link)
            added_for_this_ch += 1

        if added_for_this_ch > 0:
            included_channels += 1

    with open(M3U_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(m3u_lines) + "\n")

    print(
        f"Ghuddi M3U Ready | Active Streams: {len(seen_urls)} | "
        f"Channels with Streams: {included_channels} | "
        f"Detected Stream Channels: {detected_names} | "
        f"Total Tracked Channels: {len(channels)}"
    )


if __name__ == "__main__":
    incoming = scrape_live_sites() + fetch_external_feeds()
    channels = build_channel_list(incoming)
    save_m3u_only(channels)
