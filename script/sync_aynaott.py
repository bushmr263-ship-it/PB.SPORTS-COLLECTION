from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
import re
import threading
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import requests

AYNA_BASE = "https://web.aynaott.com"

TVSEN_SERVERS = [
    "https://tvsen3.aynaott.com",
    "https://tvsen5.aynaott.com",
    "https://tvsen6.aynaott.com",
    "https://tvsen7.aynaott.com",
]

AYNA_PAGES = [
    "https://web.aynaott.com/",
    "https://web.aynaott.com/live-tvs/willow-tv",
    "https://web.aynaott.com/live-tvs/channel-i",
    "https://web.aynaott.com/live-tvs",
    "https://web.aynaott.com/home/blocks/019f0e23-752f-71ba-a0c7-ec33901e27aa",
]

AYNA_API_ENDPOINTS = [
    "https://web.aynaott.com/api/live-tvs",
    "https://web.aynaott.com/api/channels",
    "https://web.aynaott.com/api/v1/live-tvs",
    "https://web.aynaott.com/home/blocks/019f0e23-752f-71ba-a0c7-ec33901e27aa?format=json",
]

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_CANDIDATE_PLAYLISTS = [
    os.path.join(ROOT_DIR, "playlist.m3u"),
    "playlist.m3u",
    "../playlist.m3u",
]
PLAYLIST_PATH = next(
    (p for p in _CANDIDATE_PLAYLISTS if os.path.exists(p)),
    os.path.join(ROOT_DIR, "playlist.m3u"),
)

AYNA_M3U_OUT = os.path.join(ROOT_DIR, "ayna_folder/aynaott.m3u")
CATALOG_CACHE_PATH = os.path.join(ROOT_DIR, "ayna_folder/ayna_catalog.json")
M3U_EXPORT_JSON_PATH = os.path.join(ROOT_DIR, "ayna_folder/ayna_channels.json")

STRICT_LIVE_ONLY = True
USE_CACHED_STREAMS = False
ENABLE_PLAYWRIGHT_FALLBACK = os.getenv("AYNA_PW_FALLBACK", "1") == "1"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json,text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Origin": "https://web.aynaott.com",
    "Referer": "https://web.aynaott.com/",
}

KNOWN_STREAM_PATHS = {
    "tsn-2": ["tsn2/index.m3u8"],
    "tnt-sport-1": ["asdfadsf/index.m3u8"],
    "t-sports-hd": ["Tndtrtnudrnurtmu/index.m3u8", "TndtrtnuAfsdg/index.m3u8"],
    "ptv-sports": ["kP9vX2mZ7qL5wN3t/index.m3u8", "kP9vX2mZ7qL5/index.m3u8"],
    "cricket-gold": ["M2W2UR49dmeKbZnmdRzN/index.m3u8"],
    "willow-tv": ["sdnrbyyyysdf/index.m3u8"],
    "willow-sports-2": ["sdruntsAFfgg/index.m3u8"],
    "rtv": ["ba47dHpDk3Sesdy/index.m3u8", "rtv/playlist.m3u8", "rtv/index.m3u8"],
    "travelxp": ["travelxp/playlist.m3u8", "travelxp/index.m3u8"],
    "atn-bangla": ["xftyxmxymnmAF/index.m3u8"],
    "ekhon-tv": ["fbgZdfyjudjdj/index.m3u8"],
    "iqra-bangla": ["iqrabangla/index.m3u8"],
    "channel-i": ["FNHpYdAfsdrhgAdfsw/index.m3u8"],
    "ntv": ["xV4jEfdbtundrdfty/index.m3u8"],
    "bangla-vision": ["tgUzrtunAFgd/index.m3u8"],
    "etv": ["y4mEVZNAAGbbZX/index.m3u8"],
    "maasranga-tv": ["dzxhhhbsdgtuiolui/index.m3u8"],
    "deepto-tv": ["tK2BNdfsdfsdf/index.m3u8"],
    "ekattor-tv": ["EWDrV5QskaAdf/index.m3u8"],
    "jamuna-tv": ["KGdZEdA7qzsdtjAd/index.m3u8"],
    "news-24-bd": ["dsrhshRAfAvfsde/index.m3u8"],
    "channel-24": ["ebbynsyhdbxcfgxfgj/index.m3u8"],
    "dbc-news": ["pF66TkzxfnunSFSdS/index.m3u8"],
    "independent-tv": ["Wef2Vaevlignobggyul/index.m3u8"],
    "sa-tv": ["rELXJLYUFGULIKBHBkdu/index.m3u8"],
    "bangla-tv": ["serrhsrhnhnmm5LsyD4t/index.m3u8"],
    "global-tv": ["y0q9eFAuquAfgjxdfhdhh/index.m3u8"],
    "btv-ctg": ["TjGR1cgnhxfhxfgnfgnj/index.m3u8"],
    "kolkata-tv": ["kolkatatv/index.m3u8"],
    "hbo": ["hbo/index.m3u8", "hbo/playlist.m3u8"],
    "hbo2": ["hbo2/index.m3u8", "hbo2/playlist.m3u8"],
    "bbc-news": ["BBCNews/index.m3u8"],
    "cnn": ["cnndrhzdrhdhhbg/index.m3u8"],
    "sky-news": ["skynews/index.m3u8"],
    "msnbc-news": ["msnbcxfdsthsdth/index.m3u8"],
}

MISSING_PRIORITY_CHANNELS = {
    "tsn-3": ["tsn3/index.m3u8", "tsn3/playlist.m3u8"],
    "espn": ["espn/index.m3u8", "espn/playlist.m3u8"],
    "willow-tv": ["willowtv/index.m3u8", "willow/index.m3u8", "sdnrbyyyysdf/index.m3u8"],
    "willow-sports-2": ["willowsports2/index.m3u8", "willow2/index.m3u8", "sdruntsAFfgg/index.m3u8"],
    "sportv": ["sportv/index.m3u8", "sportv1/index.m3u8"],
    "bein-sports-1": ["beinsports1/index.m3u8", "bein1/index.m3u8", "beinsportssftjsfhh/index.m3u8"],
    "bleav-football": ["bleavfootball/index.m3u8", "bleav/index.m3u8"],
    "fox-sports-1": ["foxsports1/index.m3u8", "fs1/index.m3u8"],
    "fox-sports-2": ["foxsports2/index.m3u8", "fs2/index.m3u8"],
    "dubai-sports-1": ["dubaisports1/index.m3u8", "dubaisports/index.m3u8"],
    "dd-sports": ["ddsports/index.m3u8", "ddsports/playlist.m3u8"],
    "sony-aath": ["sonyaath/index.m3u8", "sonyaath/playlist.m3u8"],
    "zee-bangla-sonar": ["zeebanglasonar/index.m3u8", "zeebangla/index.m3u8"],
    "hbo": ["hbo/index.m3u8", "hbo/playlist.m3u8"],
    "hbo2": ["hbo2/index.m3u8", "hbo2/playlist.m3u8"],
    "disney-xd": ["disneyxd/index.m3u8", "disney/index.m3u8"],
    "teennick": ["teennick/index.m3u8", "nick/index.m3u8"],
}

INITIAL_SPORTS_CATALOG = [
    {"slug": "tsn-1", "name": "TSN 1", "group": "SPORTS", "stream_url": ""},
    {"slug": "tsn-2", "name": "TSN 2", "group": "SPORTS", "stream_url": ""},
    {"slug": "tsn-3", "name": "TSN 3", "group": "SPORTS", "stream_url": ""},
    {"slug": "espn", "name": "ESPN", "group": "SPORTS", "stream_url": ""},
    {"slug": "willow-tv", "name": "Willow TV", "group": "SPORTS", "stream_url": ""},
    {"slug": "willow-sports-2", "name": "Willow Sports 2", "group": "SPORTS", "stream_url": ""},
    {"slug": "tnt-sport-1", "name": "TNT Sport 1", "group": "SPORTS", "stream_url": "https://tvsen5.aynaott.com/asdfadsf/index.m3u8"},
    {"slug": "t-sports-hd", "name": "T Sports HD", "group": "SPORTS", "stream_url": "https://tvsen5.aynaott.com/Tndtrtnudrnurtmu/index.m3u8"},
    {"slug": "ptv-sports", "name": "PTV Sports", "group": "SPORTS", "stream_url": "https://tvsen5.aynaott.com/kP9vX2mZ7qL5wN3t/index.m3u8"},
    {"slug": "sportv", "name": "Sportv", "group": "SPORTS", "stream_url": ""},
    {"slug": "bein-sports-1", "name": "Bein Sports 1", "group": "SPORTS", "stream_url": ""},
    {"slug": "bleav-football", "name": "Bleav Football", "group": "SPORTS", "stream_url": ""},
    {"slug": "cricket-gold", "name": "Cricket Gold", "group": "SPORTS", "stream_url": "https://tvsen6.aynaott.com/M2W2UR49dmeKbZnmdRzN/index.m3u8"},
    {"slug": "xtrem-sports", "name": "Xtrem Sports", "group": "SPORTS", "stream_url": "https://streams2.sofast.tv/v1/master/611d79b11b77e2f571934fd80ca1413453772ac7/e0b81a5c-6ab5-48cd-aaa9-f82de4ab5bf9/manifest.m3u8"},
    {"slug": "fox-sports-1", "name": "Fox Sports 1", "group": "SPORTS", "stream_url": ""},
    {"slug": "fox-sports-2", "name": "Fox Sports 2", "group": "SPORTS", "stream_url": ""},
    {"slug": "sports-first-tv", "name": "Sports First TV", "group": "SPORTS", "stream_url": "https://d4ddgdmj1cvnm.cloudfront.net/scheduler/scheduleMaster/409.m3u8"},
    {"slug": "goal-tv", "name": "Goal TV", "group": "SPORTS", "stream_url": "https://streams2.sofast.tv/sofastplayout/WiseM3U8_1/master.m3u8"},
    {"slug": "dubai-sports-1", "name": "Dubai Sports 1", "group": "SPORTS", "stream_url": ""},
    {"slug": "dd-sports", "name": "DD Sports", "group": "SPORTS", "stream_url": ""},
]

KNOWN_CHANNELS = [
    ("channel-i", "Channel I", "BANGLA"),
    ("sony-aath", "Sony AATH", "INDIAN BANGLA"),
    ("sangeet-bangla", "Sangeet Bangla", "INDIAN BANGLA"),
    ("colors-bangla", "Colors Bangla", "INDIAN BANGLA"),
    ("zee-24-ghanta", "Zee 24 Ghanta", "INDIAN BANGLA"),
    ("kolkata-tv", "kolkata TV", "INDIAN BANGLA"),
    ("zee-bangla-sonar", "Zee Bangla Sonar", "INDIAN BANGLA"),
    ("rupshi-bangla", "Rupshi Bangla", "INDIAN BANGLA"),
    ("rongon", "Rongon", "INDIAN BANGLA"),
    ("republic-bangla", "Republic Bangla", "INDIAN BANGLA"),
    ("tv9-bangla", "TV9 Bangla", "INDIAN BANGLA"),
    ("assam-talks", "ASSAM TALKS", "INDIAN BANGLA"),
    ("rplus", "RPLUS", "INDIAN BANGLA"),
    ("news-time-bangla", "NEWS TIME BANGLA", "INDIAN BANGLA"),
    ("enterr10-bangla", "Enterr10 Bangla", "INDIAN BANGLA"),
    ("atn-bangla", "ATN Bangla", "BANGLA"),
    ("gtv", "Gazi TV", "BANGLA"),
    ("ekhon-tv", "Ekhon TV", "BANGLA"),
    ("btv-world", "BTV World", "BANGLA"),
    ("peace-tv-bangla-hd", "Peace TV Bangla HD", "BANGLA"),
    ("dhoom-music-bangla", "Dhoom Music Bangla", "BANGLA"),
    ("iqra-bangla", "IQRA Bangla", "BANGLA"),
    ("ntv", "NTV", "BANGLA"),
    ("bangla-vision", "Bangla Vision", "BANGLA"),
    ("rtv", "RTV", "BANGLA"),
    ("etv", "ETV", "BANGLA"),
    ("maasranga-tv", "Maasranga TV", "BANGLA"),
    ("deepto-tv", "Deepto TV", "BANGLA"),
    ("ekattor-tv", "Ekattor TV", "BANGLA"),
    ("jamuna-tv", "Jamuna TV", "BANGLA"),
    ("news-24-bd", "News 24 BD", "BANGLA"),
    ("channel-24", "Channel 24", "BANGLA"),
    ("dbc-news", "DBC News", "BANGLA"),
    ("atn-news", "ATN News", "BANGLA"),
    ("independent-tv", "Independent TV", "BANGLA"),
    ("sa-tv", "SA TV", "BANGLA"),
    ("asian-tv", "Asian TV", "BANGLA"),
    ("channel-9", "Channel 9", "BANGLA"),
    ("bangla-tv", "Bangla TV", "BANGLA"),
    ("desh-tv", "Desh TV", "BANGLA"),
    ("boishakhi-tv", "Boishakhi TV", "BANGLA"),
    ("mohona-tv", "Mohona TV", "BANGLA"),
    ("nexus-tv", "NEXUS TV", "BANGLA"),
    ("bijoy-tv", "Bijoy TV", "BANGLA"),
    ("global-tv", "Global TV", "BANGLA"),
    ("my-tv", "My TV", "BANGLA"),
    ("ananda-tv", "Ananda TV", "BANGLA"),
    ("btv-national-hd", "BTV NATIONAL HD", "BANGLA"),
    ("btv-ctg", "BTV CTG", "BANGLA"),
    ("btv-news", "BTV News", "BANGLA"),
    ("and-pictures-hd", "And Pictures HD", "HINDI"),
    ("music-india", "Music India", "HINDI"),
    ("hindi-classic-24", "Hindi Classic 24", "HINDI"),
    ("9xm", "9xM", "HINDI"),
    ("zoom-tv", "Zoom TV", "HINDI"),
    ("mastiii", "Mastiii", "HINDI"),
    ("tv9-bharatvarsh", "TV9 Bharatvarsh", "HINDI"),
    ("bharat-samachar", "Bharat Samachar", "HINDI"),
    ("network-10", "Network 10", "HINDI"),
    ("republic-tv-bharat", "Republic TV Bharat", "HINDI"),
    ("dangal", "Dangal", "HINDI"),
    ("shemaroo-tv", "Shemaroo TV", "HINDI"),
    ("dhamaal", "Dhamaal", "HINDI"),
    ("b4u-kadak", "B4U Kadak", "HINDI"),
    ("dhinchak", "Dhinchak", "HINDI"),
    ("9x-tashan", "9X Tashan", "HINDI"),
    ("disney-xd", "Disney XD", "CARTOON"),
    ("teennick", "TeenNick", "CARTOON"),
    ("discovery-hd", "Discovery HD", "DOCUMENTARY"),
    ("national-geographic-channel", "National Geographic Channel", "DOCUMENTARY"),
    ("travelxp", "Travelxp", "DOCUMENTARY"),
    ("hbo", "HBO", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("hbo2", "HBO 2", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("sky-cinema-animation", "Sky Cinema Animation", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("bbc-news", "BBC News", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("dw-news", "DW News", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("cnn", "CNN", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("aljazeera-news", "Aljazeera News", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("fox-news", "Fox News", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("sky-news", "Sky News", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("msnbc-news", "MSNBC News", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("life-time", "LIFE TIME", "ENGLISH (MOVIES & ENTERTAINMENT)"),
]

CHANNEL_ALIASES = {
    "tsn 1": ["tsn 1", "tsn1"],
    "tsn 2": ["tsn 2", "tsn2"],
    "tsn 3": ["tsn 3", "tsn3"],
    "espn": ["espn"],
    "willow tv": ["willow tv", "willow", "willow hd"],
    "willow sports 2": ["willow sports 2", "willow 2"],
    "tnt sport 1": ["tnt sport 1", "tnt sports 1", "asdfadsf"],
    "t sports hd": ["t sports hd", "t sports", "tsports", "tndtrtnudrnurtmu"],
    "ptv sports": ["ptv sports", "ptvsports", "kp9vx2mz7ql5wn3t"],
    "sportv": ["sportv"],
    "bein sports 1": ["bein sports 1", "bein sports", "bein 1"],
    "bleav football": ["bleav football", "bleav"],
    "cricket gold": ["cricket gold", "m2w2ur49dmekbznmdrzn"],
    "xtrem sports": ["xtrem sports", "extreme sports", "e0b81a5c-6ab5-48cd-aaa9-f82de4ab5bf9"],
    "fox sports 1": ["fox sports 1", "fs1", "fox sports1"],
    "fox sports 2": ["fox sports 2", "fs2", "fox sports2"],
    "sports first tv": ["sports first tv", "sports first", "schedulemaster/409"],
    "goal tv": ["goal tv", "wisem3u8_1"],
    "dubai sports 1": ["dubai sports 1", "dubai sports"],
    "dd sports": ["dd sports", "doordarshan sports"],
    "channel i": ["channel i", "channel-i", "channel 1"],
    "sony aath": ["sony aath", "sonyaath", "sony 8"],
    "zee bangla sonar": ["zee bangla sonar"],
    "rupshi bangla": ["rupshi bangla", "rupsi bangla"],
    "rongon": ["rongon", "rongeon"],
    "enterr10 bangla": ["enterr10 bangla"],
    "tv9 bharatvarsh": ["tv9 bharatvarsh"],
    "bharat samachar": ["bharat samachar"],
    "network 10": ["network 10"],
    "mastiii": ["mastiii", "masti"],
    "disney xd": ["disney xd"],
    "teennick": ["teennick", "teen nick"],
    "travelxp": ["travelxp", "travel xp"],
    "sky cinema animation": ["sky cinema animation", "sky cinema"],
    "life time": ["life time", "lifetime"],
}

STOP_WORDS = {
    "hd", "fhd", "sd", "4k", "live", "stream", "official", "tv", "channel",
    "bd", "bangla", "bengali", "hindi", "english", "sports", "sport", "news",
    "plus", "max", "world", "intl", "international",
}

NOISE_SOURCE_NAMES = {
    "aynaott", "live tv", "live tvs", "home", "drama", "movies", "series",
    "subscribe", "login", "search", "more like this", "sort recommended",
}

_URL_CACHE = {}
_CACHE_LOCK = threading.Lock()
_SESSION = requests.Session()
_SESSION.headers.update(HEADERS)


def normalize_name(name: str) -> str:
    s = (name or "").lower()
    s = re.sub(r"\[[^\]]*\]|\([^)]*\)", " ", s)
    s = re.sub(r"\b(hd|fhd|sd|4k|live|stream|official|tv|channel)\b", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return re.sub(r"\s+", " ", s)


def is_noise_source(name: str, slug: str) -> bool:
    n_low = normalize_name(name)
    s_low = (slug or "").strip().lower()
    if not n_low and not s_low:
        return True
    if n_low in NOISE_SOURCE_NAMES or s_low in {"live-tvs", "home", "drama", "movies", "series"}:
        return True
    return False


def extract_name_tokens(text: str) -> set:
    norm = normalize_name(text)
    if not norm:
        return set()
    tokens = {tok for tok in norm.split() if len(tok) > 1 and tok not in STOP_WORDS}
    return tokens if tokens else set(norm.split())


def infer_name_from_url(url: str) -> str:
    cleaned = re.sub(r"https?://", "", (url or "").lower()).split("?", 1)[0]
    parts = re.split(r"[/._-]+", cleaned)
    meaningful = [
        p for p in parts
        if p and len(p) > 2
        and p not in {
            "http", "https", "www", "m3u8", "mpd", "ts", "index", "playlist",
            "master", "live", "stream", "hls", "dash", "chunklist", "manifest",
            "com", "net", "org", "in", "aynaott", "tvsen3", "tvsen5", "tvsen6", "tvsen7",
        }
        and not p.isdigit()
    ]
    return " ".join(meaningful[:3]).title() if meaningful else "Live Channel"


def guess_group(name: str, slug: str) -> str:
    low = f"{name} {slug}".lower()
    if any(k in low for k in ["sport", "willow", "tsn", "ptv", "bein", "tnt", "espn", "bleav", "cricket gold", "ifa", "nfl", "talksport", "bahrain", "sharjah", "golf", "arq", "goal"]):
        return "SPORTS"
    if any(k in low for k in ["disney", "teennick", "cartoon", "nick"]):
        return "CARTOON"
    if any(k in low for k in ["discovery", "national geographic", "nat geo", "travelxp", "history"]):
        return "DOCUMENTARY"
    if any(k in low for k in ["sony aath", "kolkata", "sonar", "rupshi", "rupsi", "ghanta", "sangeet", "khushboo", "thikana", "rplus", "assam", "enterr10", "colors", "rongon", "rongeon"]):
        return "INDIAN BANGLA"
    if any(k in low for k in ["bangla", "peace tv", "dhoom", "iqra", "ntv", "rtv", "etv", "maasranga", "deepto", "ekhon", "ekattor", "jamuna", "news 24", "channel 24", "dbc", "independent", "sa tv", "asian tv", "gazi", "channel 9", "desh", "boishakhi", "mohona", "nexus", "bijoy", "global tv", "my tv", "ananda", "btv", "channel i"]):
        return "BANGLA"
    if any(k in low for k in ["hindi", "goldmines", "dangal", "shemaroo", "dhamaal", "b4u", "dabangg", "zoom", "manoranjan", "pictures", "and tv", "bharat", "india", "tashan", "jalwa", "taaza", "dhinchak", "9xm", "mastiii", "samachar", "network 10"]):
        return "HINDI"
    return "ENGLISH (MOVIES & ENTERTAINMENT)"


def smart_name_match_score(source_name: str, source_slug: str, source_url: str, target_name: str) -> int:
    if is_noise_source(source_name, source_slug):
        return 0
    t_norm = normalize_name(target_name)
    s_norm = normalize_name(source_name)
    sl_norm = normalize_name((source_slug or "").replace("-", " "))
    u_low = (source_url or "").lower()
    if not t_norm:
        return 0
    if s_norm and t_norm == s_norm:
        return 100
    if sl_norm and t_norm == sl_norm:
        return 95

    for key, aliases in CHANNEL_ALIASES.items():
        key_norm = normalize_name(key)
        alias_norms = [normalize_name(a) for a in aliases] + [key_norm]
        t_hit = (t_norm == key_norm) or any(a and (a == t_norm or f" {a} " in f" {t_norm} ") for a in alias_norms)
        s_hit = any(
            a and (a == s_norm or a == sl_norm or (s_norm and a in s_norm) or a.replace(" ", "") in u_low or a.replace(" ", "_") in u_low)
            for a in alias_norms
        )
        if t_hit and s_hit:
            return 90

    t_tokens = extract_name_tokens(target_name)
    s_tokens = extract_name_tokens(f"{source_name} {source_slug}")
    if t_tokens and s_tokens:
        common = t_tokens & s_tokens
        if common:
            if t_tokens.issubset(s_tokens) or s_tokens.issubset(t_tokens):
                return 80 + len(common) * 5
            if len(common) >= 2 or (len(t_tokens) == 1 and len(common) == 1):
                return 65 + len(common) * 5

    for tok in t_tokens:
        if len(tok) >= 3 and tok in u_low:
            return 60
    return 0


def fetch_text(url: str, timeout: int = 6) -> str:
    try:
        r = _SESSION.get(url, timeout=timeout)
        return (r.text or "") if r.status_code == 200 else ""
    except Exception:
        return ""


def _headers_for_url(url: str) -> dict:
    parsed = urlparse(url)
    origin = f"{parsed.scheme}://{parsed.netloc}" if parsed.netloc else AYNA_BASE
    return {
        "User-Agent": HEADERS["User-Agent"],
        "Accept": "*/*",
        "Origin": origin,
        "Referer": f"{origin}/",
    }


def is_alive_stream(url: str) -> bool:
    u = (url or "").strip()
    if not u.startswith(("http://", "https://")):
        return False
    with _CACHE_LOCK:
        if u in _URL_CACHE:
            return _URL_CACHE[u]

    alive = False
    try:
        r = _SESSION.get(u, headers=_headers_for_url(u), timeout=7, stream=True)
        if 200 <= r.status_code < 400:
            chunk = b""
            for part in r.iter_content(chunk_size=1024):
                if part:
                    chunk += part
                if len(chunk) >= 1024:
                    break
            txt = chunk.decode("utf-8", errors="ignore")
            alive = (
                ("#EXTM3U" in txt)
                or ("#EXTINF" in txt)
                or ("#EXT-X-STREAM-INF" in txt)
                or ("<MPD" in txt)
            )
        r.close()
    except Exception:
        alive = False

    with _CACHE_LOCK:
        _URL_CACHE[u] = alive
    return alive


def extract_path_and_query(url: str) -> str:
    parsed = urlparse(url)
    path = parsed.path or ""
    return f"{path}?{parsed.query}" if parsed.query else path


def mirror_url_across_servers(url: str) -> list:
    u = (url or "").strip()
    if not u:
        return []
    out = [u]
    parsed = urlparse(u)
    if parsed.netloc.endswith(".aynaott.com"):
        suffix = u[len(f"{parsed.scheme}://{parsed.netloc}") :]
        for srv in TVSEN_SERVERS:
            cand = f"{srv}{suffix}"
            if cand not in out:
                out.append(cand)
    return out


def load_cached_catalog() -> list:
    if not os.path.exists(CATALOG_CACHE_PATH):
        return []
    try:
        with open(CATALOG_CACHE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
            if isinstance(data, dict):
                return list(data.values())
    except Exception:
        pass
    return []


def extract_cached_paths() -> dict[str, list[str]]:
    path_map: dict[str, list[str]] = {}
    for cached in load_cached_catalog():
        if not isinstance(cached, dict):
            continue
        slug = (cached.get("slug") or "").strip().lower()
        u = (cached.get("stream_url") or cached.get("url") or "").strip()
        if not slug or "aynaott.com" not in u:
            continue
        pq = extract_path_and_query(u)
        if pq:
            path_map.setdefault(slug, [])
            if pq not in path_map[slug]:
                path_map[slug].append(pq)
    return path_map


def parse_existing_m3u_seeds(m3u_path: str) -> dict[str, list[str]]:
    seeds: dict[str, list[str]] = {}
    if not os.path.exists(m3u_path):
        return seeds
    with open(m3u_path, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.read().splitlines()
    cur_slug = ""
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#EXTINF:"):
            name = line.split(",", 1)[1].strip() if "," in line else ""
            cur_slug = re.sub(r"[^a-z0-9]+", "-", normalize_name(name)).strip("-")
        elif not line.startswith("#") and cur_slug:
            for u in re.split(r"\s{2,}", line):
                u = u.strip()
                if u:
                    seeds.setdefault(cur_slug, [])
                    if u not in seeds[cur_slug]:
                        seeds[cur_slug].append(u)
    return seeds


def save_catalog_json(entries: list):
    os.makedirs(os.path.dirname(CATALOG_CACHE_PATH) or ".", exist_ok=True)
    clean_list = []
    for e in entries:
        s = (e.get("slug") or "").strip().lower()
        if not s:
            continue
        clean_list.append({
            "slug": s,
            "name": (e.get("name") or s.replace("-", " ").title()).strip(),
            "group": (e.get("group") or guess_group(e.get("name", ""), s)).strip(),
            "stream_url": (e.get("stream_url") or e.get("url") or "").strip(),
        })
    with open(CATALOG_CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(clean_list, f, ensure_ascii=False, indent=2)


def extract_json_entries(obj, out: list):
    stream_rx = re.compile(r'https?://[^\s"\'<>\\]+\.(?:m3u8|mpd)(?:\?[^\s"\'<>\\]*)?', re.IGNORECASE)
    if isinstance(obj, dict):
        name = str(obj.get("name") or obj.get("title") or obj.get("channelName") or "").strip()
        slug = str(obj.get("slug") or obj.get("id") or "").strip().lower()
        for key in ("stream_url", "streamUrl", "url", "playbackUrl", "hls", "mpd"):
            val = obj.get(key)
            if isinstance(val, str) and stream_rx.search(val):
                out.append({"name": name, "slug": slug, "url": val.strip()})
        for v in obj.values():
            extract_json_entries(v, out)
    elif isinstance(obj, list):
        for item in obj:
            extract_json_entries(item, out)


def fetch_dynamic_api_streams() -> list:
    discovered = []
    seen = set()
    for api_url in AYNA_API_ENDPOINTS:
        raw = fetch_text(api_url, timeout=5)
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except Exception:
            continue
        entries = []
        extract_json_entries(data, entries)
        for e in entries:
            for cand in mirror_url_across_servers(e["url"]):
                if cand in seen:
                    continue
                seen.add(cand)
                if is_alive_stream(cand):
                    slug = e["slug"] or re.sub(r"[^a-z0-9]+", "-", normalize_name(e["name"])).strip("-")
                    name = e["name"] or infer_name_from_url(cand)
                    discovered.append({
                        "slug": slug or "channel",
                        "name": name,
                        "group": guess_group(name, slug),
                        "url": cand,
                    })
    return discovered


def build_base_catalog_and_streams() -> tuple:
    by_slug = {}
    seed_urls_by_slug = {}

    def register(slug: str, name: str, group: str, stream_url: str = ""):
        s = (slug or "").strip().lower()
        if not s or is_noise_source(name, s):
            return
        n = (name or s.replace("-", " ").title()).strip()
        g = (group or guess_group(n, s)).strip()
        u = (stream_url or "").strip()

        if s not in by_slug:
            by_slug[s] = {"slug": s, "name": n, "group": g, "stream_url": ""}
            seed_urls_by_slug[s] = []
        else:
            if n and by_slug[s]["name"] == s.replace("-", " ").title():
                by_slug[s]["name"] = n
            if g:
                by_slug[s]["group"] = g

        if u and u not in seed_urls_by_slug[s]:
            seed_urls_by_slug[s].append(u)

    for item in INITIAL_SPORTS_CATALOG:
        register(item["slug"], item["name"], item["group"], item.get("stream_url", ""))

    if USE_CACHED_STREAMS:
        for cached in load_cached_catalog():
            if isinstance(cached, dict):
                register(
                    cached.get("slug", ""),
                    cached.get("name", ""),
                    cached.get("group", ""),
                    cached.get("stream_url") or cached.get("url") or "",
                )

    for slug, name, grp in KNOWN_CHANNELS:
        register(slug, name, grp, "")

    # ক্যাশ ও আগের playlist.m3u থেকে শুধু পাথ/ব্যাকআপ সিড নেওয়া (ডেড লিংক সরাসরি আউটপুটে যাবে না)
    cached_paths = extract_cached_paths()
    for s, pqs in cached_paths.items():
        if s in by_slug:
            for pq in pqs:
                for srv in TVSEN_SERVERS:
                    u = f"{srv}{pq}"
                    if u not in seed_urls_by_slug[s]:
                        seed_urls_by_slug[s].append(u)

    m3u_seeds = parse_existing_m3u_seeds(PLAYLIST_PATH)
    for s, us in m3u_seeds.items():
        if s in by_slug:
            for u in us:
                if u not in seed_urls_by_slug[s]:
                    seed_urls_by_slug[s].append(u)

    stream_rx = re.compile(r'https?://[^\s"\'<>\\]+\.(?:m3u8|mpd)(?:\?[^\s"\'<>\\]*)?', re.IGNORECASE)
    discovered_streams = fetch_dynamic_api_streams()
    seen_urls = {d["url"] for d in discovered_streams}

    for page_url in AYNA_PAGES:
        html = fetch_text(page_url, timeout=6)
        if not html:
            continue

        page_m = re.search(r"/live-tvs/([a-zA-Z0-9_-]+)", page_url)
        page_slug = page_m.group(1).lower() if page_m else ""
        page_name = page_slug.replace("-", " ").title() if page_slug else ""

        soup = BeautifulSoup(html, "html.parser")
        for a in soup.find_all("a", href=True):
            href = urljoin(AYNA_BASE, a["href"].strip())
            m = re.search(r"/live-tvs/([a-zA-Z0-9_-]+)", href)
            if not m:
                continue
            slug = m.group(1).lower()
            label = re.sub(r"\s+", " ", a.get_text(" ", strip=True)).strip() or slug.replace("-", " ").title()
            register(slug, label, guess_group(label, slug), "")

        json_entries = []
        for script in soup.find_all("script"):
            txt = script.string or script.get_text() or ""
            if "m3u8" in txt or "mpd" in txt:
                for m_json in re.findall(r"\{[^{}]*(?:m3u8|mpd)[^{}]*\}", txt):
                    try:
                        extract_json_entries(json.loads(m_json), json_entries)
                    except Exception:
                        pass
        for je in json_entries:
            for cand in mirror_url_across_servers(je["url"]):
                if cand not in seen_urls and is_alive_stream(cand):
                    seen_urls.add(cand)
                    s_slug = je["slug"] or page_slug or "channel"
                    s_name = je["name"] or page_name or infer_name_from_url(cand)
                    discovered_streams.append({
                        "name": s_name,
                        "slug": s_slug,
                        "group": guess_group(s_name, s_slug),
                        "url": cand,
                    })

        if page_slug and not is_noise_source(page_name, page_slug):
            for raw_u in stream_rx.findall(html.replace("\\/", "/")):
                for cand in mirror_url_across_servers(raw_u.strip()):
                    if cand not in seen_urls and is_alive_stream(cand):
                        seen_urls.add(cand)
                        discovered_streams.append({
                            "name": page_name,
                            "slug": page_slug,
                            "group": guess_group(page_name, page_slug),
                            "url": cand,
                        })

    return by_slug, seed_urls_by_slug, discovered_streams


def build_tvsen_candidates(slug: str, seed_urls: list[str]) -> list[str]:
    paths: list[str] = []

    def add_path(p: str) -> None:
        p = (p or "").strip()
        if not p.startswith("/"):
            p = "/" + p
        if p not in paths:
            paths.append(p)

    for kp in KNOWN_STREAM_PATHS.get(slug, []):
        add_path(kp)
    for mp in MISSING_PRIORITY_CHANNELS.get(slug, []):
        add_path(mp)

    for u in seed_urls:
        if "aynaott.com" in u:
            add_path(extract_path_and_query(u))

    clean_slug = slug.replace("-", "")
    for p in (
        f"{slug}/index.m3u8",
        f"{slug}/playlist.m3u8",
        f"{slug}/master.m3u8",
        f"{slug}/live.m3u8",
    ):
        add_path(p)
    if clean_slug != slug:
        add_path(f"{clean_slug}/index.m3u8")
        add_path(f"{clean_slug}/playlist.m3u8")

    candidates: list[str] = []
    for srv in TVSEN_SERVERS:
        for p in paths:
            candidates.append(f"{srv}{p}")
    return candidates


def fallback_playwright_probe(slug: str, wait_sec: int = 6) -> list[str]:
    if not ENABLE_PLAYWRIGHT_FALLBACK:
        return []
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return []

    found: list[str] = []
    seen: set[str] = set()
    page_url = f"{AYNA_BASE}/live-tvs/{slug}"

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(user_agent=HEADERS["User-Agent"])
            page = context.new_page()

            def on_request(req) -> None:
                u = req.url
                if re.search(r"\.(?:m3u8|mpd)(\?|$)", u, re.IGNORECASE) and u not in seen:
                    seen.add(u)
                    found.append(u)

            page.on("request", on_request)
            page.goto(page_url, wait_until="domcontentloaded", timeout=25000)
            page.wait_for_timeout(wait_sec * 1000)
            browser.close()
    except Exception:
        return []

    live: list[str] = []
    for u in found:
        for cand in mirror_url_across_servers(u):
            if is_alive_stream(cand) and cand not in live:
                live.append(cand)
    return live


def fetch_live_mirrors_for_channel(ch: dict, seed_urls: list[str]) -> list[dict]:
    slug = ch["slug"]
    page_url = f"{AYNA_BASE}/live-tvs/{slug}"
    html = fetch_text(page_url, timeout=6)

    stream_rx = re.compile(r'https?://[^\s"\'<>\\]+\.(?:m3u8|mpd)(?:\?[^\s"\'<>\\]*)?', re.IGNORECASE)
    html_urls = [u.strip() for u in stream_rx.findall(html.replace("\\/", "/"))] if html else []

    all_seeds = list(seed_urls) + html_urls
    candidates = build_tvsen_candidates(slug, all_seeds)

    external_urls = []
    for u in all_seeds:
        if "aynaott.com" not in u and u not in external_urls:
            external_urls.append(u)

    live_urls: list[str] = []
    seen = set()
    to_check = [u for u in (candidates + external_urls) if not (u in seen or seen.add(u))]

    with ThreadPoolExecutor(max_workers=8) as sub_ex:
        futs = {sub_ex.submit(is_alive_stream, u): u for u in to_check}
        for fut in as_completed(futs):
            u = futs[fut]
            try:
                if fut.result():
                    live_urls.append(u)
            except Exception:
                pass

    # Priority চ্যানেলগুলোতে কিছু না মিললে Playwright fallback
    if not live_urls and slug in MISSING_PRIORITY_CHANNELS:
        for u in fallback_playwright_probe(slug):
            if u not in live_urls:
                live_urls.append(u)

    ordered: list[str] = []
    for srv in TVSEN_SERVERS:
        for u in live_urls:
            if u.startswith(srv) and u not in ordered:
                ordered.append(u)
    for u in live_urls:
        if u not in ordered:
            ordered.append(u)

    return [
        {"slug": slug, "name": ch["name"], "group": ch["group"], "url": u}
        for u in ordered
    ]


def attach_new_links_to_catalog(incoming_links: list, by_slug: dict, urls_by_slug: dict) -> list:
    for item in incoming_links:
        u = (item.get("url") or item.get("stream_url") or "").strip()
        if not u:
            continue
        if STRICT_LIVE_ONLY and not is_alive_stream(u):
            continue

        name = (item.get("name") or "").strip()
        slug = (item.get("slug") or "").strip().lower()
        grp = (item.get("group") or "").strip()
        if is_noise_source(name, slug):
            continue

        best_slug = None
        best_score = 0
        if slug and slug in by_slug:
            best_slug = slug
            best_score = 100
        else:
            for s_key, entry in by_slug.items():
                score = smart_name_match_score(name, slug, u, entry["name"])
                if score > best_score:
                    best_score = score
                    best_slug = s_key

        if best_slug and best_score >= 60:
            target = by_slug[best_slug]
            if u not in urls_by_slug[best_slug]:
                urls_by_slug[best_slug].append(u)
            if not target["stream_url"]:
                target["stream_url"] = u
            if grp:
                target["group"] = grp
        else:
            new_slug = slug or re.sub(
                r"[^a-z0-9]+", "-", normalize_name(name or infer_name_from_url(u))
            ).strip("-")
            if not new_slug or is_noise_source(name, new_slug):
                continue
            new_name = name or new_slug.replace("-", " ").title()
            new_grp = grp or guess_group(new_name, new_slug)
            by_slug[new_slug] = {"slug": new_slug, "name": new_name, "group": new_grp, "stream_url": u}
            urls_by_slug[new_slug] = [u]

    return list(by_slug.values())


def write_outputs(catalog_entries: list, urls_by_slug: dict) -> list:
    save_catalog_json(catalog_entries)

    m3u_items = []
    for e in catalog_entries:
        s = e["slug"]
        raw_urls = [u for u in (urls_by_slug.get(s) or []) if (not STRICT_LIVE_ONLY or is_alive_stream(u))]
        ordered = []
        seen = set()
        for srv in TVSEN_SERVERS:
            for u in raw_urls:
                if u.startswith(srv) and u not in seen:
                    seen.add(u)
                    ordered.append(u)
        for u in raw_urls:
            if u not in seen:
                seen.add(u)
                ordered.append(u)

        if ordered:
            e["stream_url"] = ordered[0]
            m3u_items.append({
                "slug": s,
                "name": e["name"],
                "group": e["group"],
                "url": ordered[0],
                "urls": ordered,
            })

    os.makedirs(os.path.dirname(M3U_EXPORT_JSON_PATH) or ".", exist_ok=True)
    with open(M3U_EXPORT_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(m3u_items, f, ensure_ascii=False, indent=2)

    os.makedirs(os.path.dirname(AYNA_M3U_OUT) or ".", exist_ok=True)
    m3u_lines = ["#EXTM3U"]
    for it in m3u_items:
        m3u_lines.append(f'#EXTINF:-1 group-title="{it["group"]}",{it["name"]}')
        m3u_lines.append("  ".join(it["urls"]))
    with open(AYNA_M3U_OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(m3u_lines).strip() + "\n")

    print(f"[SYNC OK] Live M3U & JSON items: {len(m3u_items)}", flush=True)
    return m3u_items


def merge_into_playlist(items: list, playlist_path: str):
    if not os.path.exists(playlist_path):
        print(f"[WARN] {playlist_path} not found; skipping merge.", flush=True)
        return

    with open(playlist_path, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.read().splitlines()

    added_count = 0
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("#EXTINF:"):
            ch_name = line.split(",", 1)[1].strip() if "," in line else ""
            j = i + 1
            while j < len(lines) and (not lines[j].strip() or lines[j].strip().startswith("#")):
                j += 1

            if j < len(lines):
                existing_urls = [u.strip() for u in lines[j].split("  ") if u.strip()]
                existing_set = set(existing_urls)
                new_for_ch = []

                for it in items:
                    for u in it.get("urls") or ([it["url"]] if it.get("url") else []):
                        u = u.strip()
                        if (
                            u
                            and u not in existing_set
                            and (not STRICT_LIVE_ONLY or is_alive_stream(u))
                            and smart_name_match_score(it.get("name", ""), it.get("slug", ""), u, ch_name) >= 60
                        ):
                            new_for_ch.append(u)
                            existing_set.add(u)

                if new_for_ch:
                    lines[j] = "  ".join(existing_urls + new_for_ch)
                    added_count += len(new_for_ch)
                    print(f"[MERGED] {ch_name}: +{len(new_for_ch)} live link(s)", flush=True)
                i = j + 1
                continue
        i += 1

    with open(playlist_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines).rstrip() + "\n")
    print(f"[DONE] Total new live links merged into {playlist_path}: {added_count}", flush=True)


if __name__ == "__main__":
    by_slug, seed_map, page_streams = build_base_catalog_and_streams()
    urls_by_slug = {s: [] for s in by_slug}
    incoming = list(page_streams)

    catalog_list = list(by_slug.values())
    live_slugs = set()

    with ThreadPoolExecutor(max_workers=16) as ex:
        fmap = {
            ex.submit(fetch_live_mirrors_for_channel, ch, seed_map.get(ch["slug"], [])): ch
            for ch in catalog_list
        }
        for fut in as_completed(fmap):
            ch = fmap[fut]
            try:
                rows = fut.result() or []
                for res in rows:
                    incoming.append(res)
                if rows:
                    live_slugs.add(ch["slug"])
                    servers_hit = sorted({
                        urlparse(r["url"]).netloc for r in rows if "aynaott.com" in r["url"]
                    })
                    print(
                        f"[LIVE] [{rows[0]['group']}] {rows[0]['name']} -> {len(rows)} link(s) ({', '.join(servers_hit)})",
                        flush=True,
                    )
            except Exception:
                pass

    missing = [ch["slug"] for ch in catalog_list if ch["slug"] not in live_slugs]
    if missing:
        print(f"[MISSING] {len(missing)} channel(s) had no live stream: {', '.join(missing[:25])}", flush=True)

    final_catalog = attach_new_links_to_catalog(incoming, by_slug, urls_by_slug)
    final_m3u_items = write_outputs(final_catalog, urls_by_slug)
    merge_into_playlist(final_m3u_items, PLAYLIST_PATH)
