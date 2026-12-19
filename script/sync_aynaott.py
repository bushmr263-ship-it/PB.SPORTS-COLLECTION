from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
import re
import threading
from urllib.parse import urljoin, urlparse, urlsplit, urlunsplit
from bs4 import BeautifulSoup
import requests

AYNA_BASE = "https://web.aynaott.com"
ALL_TVSEN_HOSTS = [
    "tvsen7.aynaott.com",
    "tvsen6.aynaott.com",
    "tvsen3.aynaott.com",
    "tvsen5.aynaott.com",
]
TVSEN_SERVERS = [f"https://{h}" for h in ALL_TVSEN_HOSTS]
SERVER_PRIORITY = {
    "tvsen7.aynaott.com": 0,
    "tvsen6.aynaott.com": 1,
    "tvsen3.aynaott.com": 2,
    "tvsen5.aynaott.com": 3,
}
TOKEN_QUERY_KEYS = (
    "token",
    "auth",
    "hdnts",
    "expires",
    "sig",
    "sign",
    "key",
    "session",
)

AYNA_PAGES = [
    "https://web.aynaott.com/",
    "https://web.aynaott.com/live-tvs/willow-tv",
    "https://web.aynaott.com/live-tvs/willow-sports-2",
    "https://web.aynaott.com/live-tvs/somoy-tv",
    "https://web.aynaott.com/live-tvs/channel-i",
    "https://web.aynaott.com/live-tvs",
    "https://web.aynaott.com/home/blocks/019f0e23-752f-71ba-a0c7-ec33901e27aa",
]

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SCRIPT_DIR)
REPO_ROOT = os.environ.get("GITHUB_WORKSPACE") or ROOT_DIR

_CANDIDATE_PLAYLISTS = [
    os.path.join(REPO_ROOT, "playlist.m3u"),
    os.path.join(ROOT_DIR, "playlist.m3u"),
    "playlist.m3u",
    "../playlist.m3u",
]
PLAYLIST_PATH = next(
    (p for p in _CANDIDATE_PLAYLISTS if os.path.exists(p)),
    os.path.join(REPO_ROOT, "playlist.m3u"),
)
AYNA_M3U_OUT = os.path.join(REPO_ROOT, "ayna_folder/aynaott.m3u")
CATALOG_CACHE_PATH = os.path.join(REPO_ROOT, "ayna_folder/ayna_catalog.json")
M3U_EXPORT_JSON_PATH = os.path.join(REPO_ROOT, "ayna_folder/ayna_channels.json")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Origin": "https://web.aynaott.com",
    "Referer": "https://web.aynaott.com/",
}

GROUP_OVERRIDES = {
    "atn news": "BANGLA",
    "somoy tv": "BANGLA",
    "rongeen tv": "INDIAN BANGLA",
    "dhinchaak": "HINDI",
    "dhinchak": "HINDI",
    "usa tv": "ENGLISH (MOVIES & ENTERTAINMENT)",
    "animal planet hd": "DOCUMENTARY",
    "a sports": "SPORTS",
    "bein sports 1": "SPORTS",
    "bein sports": "SPORTS",
}

SPORTS_PATH_HINTS = {
    "a-sports": [
        "asports-bkp/index.m3u8",
        "asports/index.m3u8",
        "asports/playlist.m3u8",
    ],
    "tsn-1": ["tsn1/mono.m3u8", "tsn1/index.m3u8", "tsn1/playlist.m3u8"],
    "tsn-2": ["tsn2/mono.m3u8", "tsn2/index.m3u8", "tsn2/playlist.m3u8"],
    "tsn-3": ["tsn3/index.m3u8", "tsn3/playlist.m3u8"],
    "espn": ["espn/index.m3u8", "espn/playlist.m3u8"],
    "willow-tv": [
        "sdnrbyyyysdf/index.m3u8",
        "willowtv/index.m3u8",
        "willow/index.m3u8",
        "willow/playlist.m3u8",
    ],
    "willow-sports-2": [
        "Sports1/mono.m3u8",
        "sdruntsAFfgg/index.m3u8",
        "willowsports2/index.m3u8",
        "willow2/index.m3u8",
        "willow2/playlist.m3u8",
    ],
    "tnt-sport-1": ["asdfadsf/index.m3u8", "tnt1/index.m3u8"],
    "t-sports-hd": [
        "TndtrtnuAfsdg/index.m3u8",
        "Tndtrtnudrnurtmu/index.m3u8",
        "tsports/index.m3u8",
    ],
    "ptv-sports": [
        "kP9vX2mZ7qL5/index.m3u8",
        "kP9vX2mZ7qL5wN3t/index.m3u8",
        "ptvsports/index.m3u8",
    ],
    "sportv": ["sportv/index.m3u8", "sportv1/index.m3u8"],
    "bein-sports-1": [
        "beinsportssftjsfhh/index.m3u8",
        "bein1/index.m3u8",
        "beinsports1/index.m3u8",
    ],
    "bleav-football": ["bleav/index.m3u8", "bleavfootball/index.m3u8"],
    "cricket-gold": ["M2W2UR49dmeKbZnmdRzN/index.m3u8", "cricketgold/index.m3u8"],
    "fox-sports-1": ["fs1/index.m3u8", "foxsports1/index.m3u8"],
    "fox-sports-2": ["fs2/index.m3u8", "foxsports2/index.m3u8"],
    "sports-first-tv": [
        "sportsfirsttv/mono.m3u8",
        "sportsfirsttv/index.m3u8",
        "sportsfirsttv/playlist.m3u8",
    ],
    "dubai-sports-1": ["dubaisports1/index.m3u8", "dubaisports/index.m3u8"],
    "dd-sports": ["ddsports/index.m3u8", "ddsports/playlist.m3u8"],
    "channel-i": ["FNHpYdAfsdrhgAdfsw/index.m3u8"],
    "kolkata-tv": ["kolkatatv/mono.m3u8", "kolkatatv/index.m3u8"],
    "somoy-tv": ["4XcqdofghuAsdsdfS/index.m3u8"],
}

INITIAL_SPORTS_CATALOG = [
    {"slug": "a-sports", "name": "A Sports", "group": "SPORTS", "stream_url": ""},
    {"slug": "tsn-1", "name": "TSN 1", "group": "SPORTS", "stream_url": ""},
    {"slug": "tsn-2", "name": "TSN 2", "group": "SPORTS", "stream_url": ""},
    {"slug": "tsn-3", "name": "TSN 3", "group": "SPORTS", "stream_url": ""},
    {"slug": "espn", "name": "ESPN", "group": "SPORTS", "stream_url": ""},
    {"slug": "willow-tv", "name": "Willow TV", "group": "SPORTS", "stream_url": ""},
    {"slug": "willow-sports-2", "name": "Willow Sports 2", "group": "SPORTS", "stream_url": ""},
    {"slug": "tnt-sport-1", "name": "TNT Sport 1", "group": "SPORTS", "stream_url": ""},
    {"slug": "t-sports-hd", "name": "T Sports HD", "group": "SPORTS", "stream_url": ""},
    {"slug": "ptv-sports", "name": "PTV Sports", "group": "SPORTS", "stream_url": ""},
    {"slug": "sportv", "name": "Sportv", "group": "SPORTS", "stream_url": ""},
    {"slug": "bein-sports-1", "name": "Bein Sports 1", "group": "SPORTS", "stream_url": ""},
    {"slug": "bleav-football", "name": "Bleav Football", "group": "SPORTS", "stream_url": ""},
    {"slug": "cricket-gold", "name": "Cricket Gold", "group": "SPORTS", "stream_url": ""},
    {"slug": "xtrem-sports", "name": "Xtrem Sports", "group": "SPORTS", "stream_url": ""},
    {"slug": "fox-sports-1", "name": "Fox Sports 1", "group": "SPORTS", "stream_url": ""},
    {"slug": "fox-sports-2", "name": "Fox Sports 2", "group": "SPORTS", "stream_url": ""},
    {"slug": "sports-first-tv", "name": "Sports First TV", "group": "SPORTS", "stream_url": ""},
    {"slug": "goal-tv", "name": "Goal TV", "group": "SPORTS", "stream_url": ""},
    {"slug": "dubai-sports-1", "name": "Dubai Sports 1", "group": "SPORTS", "stream_url": ""},
    {"slug": "dd-sports", "name": "DD Sports", "group": "SPORTS", "stream_url": ""},
]

KNOWN_CHANNELS = [
    ("somoy-tv", "Somoy TV", "BANGLA"),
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
    "a sports": ["a sports", "a sports hd", "asports", "asports-bkp"],
    "tsn 1": ["tsn 1", "tsn1"],
    "tsn 2": ["tsn 2", "tsn2"],
    "tsn 3": ["tsn 3", "tsn3"],
    "espn": ["espn"],
    "willow tv": ["willow tv", "willow", "willow hd", "willowtv", "sdnrbyyyysdf"],
    "willow sports 2": ["willow sports 2", "willow 2", "willowsports2", "sdruntsafgg"],
    "tnt sport 1": ["tnt sport 1", "tnt sports 1", "asdfadsf"],
    "t sports hd": ["t sports hd", "t sports", "tsports", "tndtrtnuafsdg", "tndtrtnudrnurtmu"],
    "ptv sports": ["ptv sports", "ptvsports", "kp9vx2mz7ql5", "kp9vx2mz7ql5wn3t"],
    "sportv": ["sportv"],
    "bein sports 1": ["bein sports 1", "bein sports", "bein 1", "beinsportssftjsfhh"],
    "bleav football": ["bleav football", "bleav"],
    "cricket gold": ["cricket gold", "m2w2ur49dmekbznmdrzn"],
    "xtrem sports": ["xtrem sports", "extreme sports", "e0b81a5c-6ab5-48cd-aaa9-f82de4ab5bf9"],
    "fox sports 1": ["fox sports 1", "fs1", "fox sports1"],
    "fox sports 2": ["fox sports 2", "fs2", "fox sports2"],
    "sports first tv": ["sports first tv", "sports first", "sportsfirsttv", "schedulemaster/409"],
    "goal tv": ["goal tv", "wisem3u8_1"],
    "dubai sports 1": ["dubai sports 1", "dubai sports"],
    "dd sports": ["dd sports", "doordarshan sports"],
    "somoy tv": ["somoy tv", "somoy", "somoy-tv", "4xcqdofghuasdsdfs"],
    "channel i": ["channel i", "channel-i", "channel 1", "fnhpydafsdrhgadfsw"],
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


def normalize_stream_keep_token(url: str) -> str:
  u = (url or "").strip()
  if not u:
    return ""
  parts = urlsplit(u)
  scheme = (parts.scheme or "https").lower()
  netloc = (parts.netloc or "").lower()
  path = re.sub(r"/+", "/", parts.path or "")
  return urlunsplit((scheme, netloc, path, parts.query, ""))


def dedup_preserve_order(urls: list) -> list:
  out = []
  seen = set()
  for raw in urls or []:
    u = normalize_stream_keep_token(raw)
    if not u or u in seen:
      continue
    seen.add(u)
    out.append(u)
  return out


def extract_path_and_query(url: str) -> str:
  parts = urlsplit((url or "").strip())
  path = re.sub(r"/+", "/", parts.path or "")
  return f"{path}?{parts.query}" if parts.query else path


def server_rank(url: str) -> int:
  host = (urlsplit(url).netloc or "").lower()
  return SERVER_PRIORITY.get(host, 99)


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
          "com", "net", "org", "in",
      }
      and not p.isdigit()
  ]
  return " ".join(meaningful[:3]).title() if meaningful else "Live Channel"


def guess_group(name: str, slug: str) -> str:
  norm = normalize_name(name)
  if norm in GROUP_OVERRIDES:
    return GROUP_OVERRIDES[norm]
  low = f"{name} {slug}".lower()
  if any(k in low for k in ["sport", "willow", "tsn", "ptv", "bein", "tnt", "espn", "bleav", "cricket gold", "ifa", "nfl", "talksport", "bahrain", "sharjah", "golf", "arq", "goal", "a sports", "asports"]):
    return "SPORTS"
  if any(k in low for k in ["disney", "teennick", "cartoon", "nick"]):
    return "CARTOON"
  if any(k in low for k in ["discovery", "national geographic", "nat geo", "travelxp", "history", "animal planet"]):
    return "DOCUMENTARY"
  if any(k in low for k in ["sony aath", "kolkata", "sonar", "rupshi", "rupsi", "ghanta", "sangeet", "khushboo", "thikana", "rplus", "assam", "enterr10", "colors", "rongon", "rongeon"]):
    return "INDIAN BANGLA"
  if any(k in low for k in ["bangla", "peace tv", "dhoom", "iqra", "ntv", "rtv", "etv", "maasranga", "deepto", "ekhon", "ekattor", "jamuna", "news 24", "channel 24", "dbc", "independent", "sa tv", "asian tv", "gazi", "channel 9", "desh", "boishakhi", "mohona", "nexus", "bijoy", "global tv", "my tv", "ananda", "btv", "channel i", "atn news", "somoy tv"]):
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

  if "willow" in t_norm and ("2" in t_norm or "sports 2" in t_norm):
    if "willow" in f"{s_norm} {sl_norm}" and not ("2" in f"{s_norm} {sl_norm}" or "sports 2" in f"{s_norm} {sl_norm}"):
      return 0
  elif "willow" in t_norm:
    if "2" in f"{s_norm} {sl_norm}" or "sports 2" in f"{s_norm} {sl_norm}":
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


def is_alive_stream(url: str) -> bool:
  u = normalize_stream_keep_token(url)
  if not u.startswith(("http://", "https://")):
    return False
  with _CACHE_LOCK:
    if u in _URL_CACHE:
      return _URL_CACHE[u]

  alive = False
  try:
    r = _SESSION.get(u, timeout=6, stream=True)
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


def generate_all_mirror_candidates(urls: list, extra_paths: list = None) -> list:
  tails = []
  seen_tails = set()

  for u in urls or []:
    t = extract_path_and_query(u)
    if t and t not in seen_tails:
      seen_tails.add(t)
      tails.append(t)

  for p in extra_paths or []:
    p_clean = "/" + re.sub(r"/+", "/", (p or "").strip().lstrip("/"))
    if p_clean != "/" and p_clean not in seen_tails:
      seen_tails.add(p_clean)
      tails.append(p_clean)

  candidates = []
  seen_urls = set()
  for host in ALL_TVSEN_HOSTS:
    for tail in tails:
      full = normalize_stream_keep_token(f"https://{host}{tail}")
      if full and full not in seen_urls:
        seen_urls.add(full)
        candidates.append(full)

  for u in urls or []:
    clean_u = normalize_stream_keep_token(u)
    if clean_u and clean_u not in seen_urls:
      seen_urls.add(clean_u)
      candidates.append(clean_u)

  return candidates


def expand_tvsen_mirrors(url: str) -> list:
  u = normalize_stream_keep_token(url)
  if not u:
    return []
  parsed = urlparse(u)
  if not parsed.netloc.endswith(".aynaott.com"):
    return [u]
  return generate_all_mirror_candidates([u])


def extract_streams_and_tokens_from_blob(text: str, base_url: str = "") -> list:
  if not text:
    return []
  blob = text.replace("\\/", "/").replace("\\u0026", "&").replace("&amp;", "&")
  found = []

  for m in re.findall(
      r"""https?://[^\s"'<>\\`]+\.(?:m3u8|mpd)(?:\?[^\s"'<>\\`]*)?""",
      blob,
      re.IGNORECASE,
  ):
    found.append(normalize_stream_keep_token(m))

  for m in re.findall(
      r"""(?:^|["'(\s:])(/[^"'<>\\\s]+\.(?:m3u8|mpd)(?:\?[^"'<>\\\s]*)?)""",
      blob,
      re.IGNORECASE,
  ):
    if base_url:
      found.append(normalize_stream_keep_token(urljoin(base_url, m)))

  for url_m, tok_m in re.findall(
      r"""["']?(?:url|stream|manifest|hls|playback)["']?\s*[:=]\s*["']([^"']+\.(?:m3u8|mpd))["'][^}]{0,180}?["']?(?:token|auth|sig|hdnts)["']?\s*[:=]\s*["']([^"']+)["']""",
      blob,
      re.IGNORECASE,
  ):
    sep = "&" if "?" in url_m else "?"
    found.append(normalize_stream_keep_token(f"{url_m}{sep}token={tok_m}"))

  if "#EXTM3U" in blob and base_url:
    for ln in blob.splitlines():
      s = ln.strip()
      if not s or s.startswith("#"):
        continue
      full = normalize_stream_keep_token(urljoin(base_url, s))
      if ".m3u8" in full.lower() or any(k in full.lower() for k in TOKEN_QUERY_KEYS):
        found.append(full)

  return dedup_preserve_order(found)


def discover_streams_from_page_and_chunks(page_url: str, html: str, slug: str) -> list:
  found = extract_streams_and_tokens_from_blob(html, page_url)

  chunks = []
  for src in re.findall(r"""<script[^>]+src=["']([^"']+\.js(?:\?[^"']*)?)["']""", html or "", re.IGNORECASE):
    full = urljoin(page_url, src)
    if "aynaott" in full or src.startswith("/"):
      chunks.append(full)

  for chunk_url in chunks[:6]:
    c_html = fetch_text(chunk_url, timeout=6)
    if c_html:
      found.extend(extract_streams_and_tokens_from_blob(c_html, chunk_url))

  s = (slug or "").strip().lower()
  compact = re.sub(r"[^a-z0-9]+", "", s)
  dashed = s.replace("_", "-")
  bases = [b for b in {s, dashed, compact, f"{compact}-bkp", f"{dashed}-bkp", f"{compact}hd", f"{compact}tv"} if b]
  extra_paths = []
  for b in bases[:5]:
    for fn in ["mono.m3u8", "index.m3u8", "playlist.m3u8", "master.m3u8"]:
      extra_paths.append(f"{b}/{fn}")

  return generate_all_mirror_candidates(found, extra_paths)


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


def load_seed_urls_from_existing_m3u() -> dict:
  seeds = {}
  for path in [AYNA_M3U_OUT, PLAYLIST_PATH]:
    if not path or not os.path.exists(path):
      continue
    try:
      with open(path, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.read().splitlines()
      cur_name = ""
      for ln in lines:
        s = ln.strip()
        if not s:
          continue
        if s.startswith("#EXTINF:"):
          cur_name = s.split(",", 1)[1].strip() if "," in s else ""
        elif not s.startswith("#") and cur_name:
          norm = normalize_name(cur_name)
          for u in s.split():
            if u.startswith(("http://", "https://")):
              seeds.setdefault(norm, []).append(normalize_stream_keep_token(u))
          cur_name = ""
    except Exception:
      pass
  return seeds


def save_catalog_json(entries: list):
  os.makedirs(os.path.dirname(CATALOG_CACHE_PATH) or ".", exist_ok=True)
  clean_list = []
  for e in entries:
    s = (e.get("slug") or "").strip().lower()
    if not s:
      continue
    name = (e.get("name") or s.replace("-", " ").title()).strip()
    clean_list.append({
        "slug": s,
        "name": name,
        "group": guess_group(name, s),
        "stream_url": normalize_stream_keep_token(e.get("stream_url") or e.get("url") or ""),
    })
  with open(CATALOG_CACHE_PATH, "w", encoding="utf-8") as f:
    json.dump(clean_list, f, ensure_ascii=False, indent=2)


def build_base_catalog_and_streams() -> tuple:
  by_slug = {}
  urls_by_slug = {}
  m3u_seeds = load_seed_urls_from_existing_m3u()

  def register(slug: str, name: str, group: str, stream_url: str = ""):
    s = (slug or "").strip().lower()
    if not s or is_noise_source(name, s):
      return
    n = (name or s.replace("-", " ").title()).strip()
    g = guess_group(n, s) or (group or "").strip()
    u = normalize_stream_keep_token(stream_url)

    if s not in by_slug:
      by_slug[s] = {"slug": s, "name": n, "group": g, "stream_url": u}
      urls_by_slug[s] = [u] if u else []
    else:
      if n and by_slug[s]["name"] == s.replace("-", " ").title():
        by_slug[s]["name"] = n
      if g:
        by_slug[s]["group"] = g
      if u and u not in urls_by_slug[s]:
        urls_by_slug[s].append(u)
      if u and not by_slug[s]["stream_url"]:
        by_slug[s]["stream_url"] = u

  for item in INITIAL_SPORTS_CATALOG:
    register(item["slug"], item["name"], item["group"], item.get("stream_url", ""))

  for cached in load_cached_catalog():
    if isinstance(cached, dict):
      register(
          cached.get("slug", ""),
          cached.get("name", ""),
          cached.get("group", ""),
          cached.get("stream_url", ""),
      )

  for slug, name, grp in KNOWN_CHANNELS:
    register(slug, name, grp, "")

  for s_key, entry in by_slug.items():
    norm = normalize_name(entry["name"])
    seed_urls = list(m3u_seeds.get(norm, []))
    if not seed_urls:
      for alias_key, aliases in CHANNEL_ALIASES.items():
        if normalize_name(alias_key) == norm:
          for a in aliases:
            seed_urls.extend(m3u_seeds.get(normalize_name(a), []))
    if seed_urls:
      expanded = generate_all_mirror_candidates(seed_urls)
      bucket = urls_by_slug.setdefault(s_key, [])
      for eu in expanded:
        if eu not in bucket:
          bucket.append(eu)
      if not entry.get("stream_url"):
        entry["stream_url"] = seed_urls[0]

  discovered_streams = []
  seen_urls = set()
  new_slugs = 0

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
      if slug not in by_slug and not is_noise_source(label, slug):
        new_slugs += 1
        print(f"[NEW] Discovered slug -> [{guess_group(label, slug)}] {label} ({slug})", flush=True)
      register(slug, label, guess_group(label, slug), "")

    if page_slug and not is_noise_source(page_name, page_slug):
      cands = discover_streams_from_page_and_chunks(page_url, html, page_slug)
      cands.sort(key=server_rank)
      for cand in cands:
        if cand and cand not in seen_urls and is_alive_stream(cand):
          seen_urls.add(cand)
          discovered_streams.append({
              "name": page_name,
              "slug": page_slug,
              "group": guess_group(page_name, page_slug),
              "url": cand,
          })

  print(f"[INFO] Catalog ready: {len(by_slug)} unique channels ({new_slugs} newly found on pages)", flush=True)
  return by_slug, urls_by_slug, discovered_streams


def fetch_streams_for_channel(ch: dict) -> list:
  slug = ch["slug"]
  page_url = f"{AYNA_BASE}/live-tvs/{slug}"
  html = fetch_text(page_url, timeout=6)

  seed_urls = []
  if ch.get("stream_url"):
    seed_urls.append(ch["stream_url"])
  for u in ch.get("seed_urls") or []:
    seed_urls.append(u)

  candidates = discover_streams_from_page_and_chunks(page_url, html, slug)
  mirrored = generate_all_mirror_candidates(seed_urls, SPORTS_PATH_HINTS.get(slug, []))
  for u in mirrored:
    if u not in candidates:
      candidates.append(u)

  candidates.sort(key=server_rank)

  rows = []
  with ThreadPoolExecutor(max_workers=8) as sub_ex:
    futs = {sub_ex.submit(is_alive_stream, u): u for u in candidates}
    for fut in as_completed(futs):
      u = futs[fut]
      try:
        if fut.result():
          rows.append({
              "slug": slug,
              "name": ch["name"],
              "group": ch["group"],
              "url": u,
          })
      except Exception:
        pass
  rows.sort(key=lambda r: server_rank(r["url"]))
  return rows


def attach_new_links_to_catalog(incoming_links: list, by_slug: dict, urls_by_slug: dict) -> list:
  updated = 0
  created = 0

  for item in incoming_links:
    u = normalize_stream_keep_token(item.get("url") or item.get("stream_url") or "")
    if not u:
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
      bucket = urls_by_slug.setdefault(best_slug, [])
      if u not in bucket:
        bucket.append(u)
        updated += 1
      target["group"] = guess_group(target["name"], best_slug) or grp or target["group"]
    else:
      new_slug = slug or re.sub(r"[^a-z0-9]+", "-", normalize_name(name or infer_name_from_url(u))).strip("-")
      if not new_slug or is_noise_source(name, new_slug):
        continue
      new_name = name or new_slug.replace("-", " ").title()
      new_grp = guess_group(new_name, new_slug) or grp
      by_slug[new_slug] = {"slug": new_slug, "name": new_name, "group": new_grp, "stream_url": u}
      urls_by_slug[new_slug] = [u]
      created += 1

  print(f"[AUTO-SUMMARY] Updated/appended existing: {updated} | New channels added: {created}", flush=True)
  return list(by_slug.values())


def pick_best_stream_for_slug(slug: str, candidates: list, fallback_url: str = "") -> str:
  ordered = sorted(
      dedup_preserve_order(candidates),
      key=server_rank,
  )

  for u in ordered:
    if is_alive_stream(u):
      return u

  if fallback_url:
    return normalize_stream_keep_token(fallback_url)
  return ordered[0] if ordered else ""


def write_outputs(catalog_entries: list, urls_by_slug: dict) -> list:
  m3u_items = []
  clean_catalog = []
  used_urls = set()

  priority_order = {"willow-tv": 0, "willow-sports-2": 1, "somoy-tv": 2}
  ordered_entries = sorted(
      catalog_entries,
      key=lambda e: priority_order.get((e.get("slug") or "").lower(), 99),
  )

  for e in ordered_entries:
    s = (e.get("slug") or "").strip().lower()
    if not s:
      continue

    fallback_url = normalize_stream_keep_token(e.get("stream_url") or "")
    cands = dedup_preserve_order(
        (urls_by_slug.get(s) or []) + ([fallback_url] if fallback_url else [])
    )

    if s == "somoy-tv" and not cands:
      cands = generate_all_mirror_candidates([], SPORTS_PATH_HINTS.get("somoy-tv", []))

    chosen_url = pick_best_stream_for_slug(s, cands, fallback_url)

    if s in {"willow-tv", "willow-sports-2"} and chosen_url in used_urls:
      alt_cands = [u for u in dedup_preserve_order(cands) if u != chosen_url]
      chosen_url = pick_best_stream_for_slug(s, alt_cands, "")
      if s == "willow-sports-2" and (not chosen_url or chosen_url in used_urls):
        continue

    if not chosen_url:
      continue

    used_urls.add(chosen_url)
    grp = guess_group(e["name"], s) or e["group"]
    entry = {
        "slug": s,
        "name": e["name"],
        "group": grp,
        "stream_url": chosen_url,
    }
    clean_catalog.append(entry)
    m3u_items.append({
        "slug": s,
        "name": e["name"],
        "group": grp,
        "url": chosen_url,
        "urls": [chosen_url],
    })

  if not any(it["slug"] == "somoy-tv" for it in m3u_items):
    somoy_cands = generate_all_mirror_candidates([], SPORTS_PATH_HINTS.get("somoy-tv", []))
    somoy_url = pick_best_stream_for_slug(
        "somoy-tv",
        somoy_cands,
        "https://tvsen6.aynaott.com/4XcqdofghuAsdsdfS/index.m3u8",
    )
    if somoy_url:
      m3u_items.append({
          "slug": "somoy-tv",
          "name": "Somoy TV",
          "group": "BANGLA",
          "url": somoy_url,
          "urls": [somoy_url],
      })
      clean_catalog.append({
          "slug": "somoy-tv",
          "name": "Somoy TV",
          "group": "BANGLA",
          "stream_url": somoy_url,
      })

  save_catalog_json(clean_catalog)

  os.makedirs(os.path.dirname(M3U_EXPORT_JSON_PATH) or ".", exist_ok=True)
  with open(M3U_EXPORT_JSON_PATH, "w", encoding="utf-8") as f:
    json.dump(m3u_items, f, ensure_ascii=False, indent=2)

  os.makedirs(os.path.dirname(AYNA_M3U_OUT) or ".", exist_ok=True)
  m3u_lines = ["#EXTM3U"]
  for it in m3u_items:
    m3u_lines.append(f'#EXTINF:-1 group-title="{it["group"]}",{it["name"]}')
    m3u_lines.append(it["url"])
  with open(AYNA_M3U_OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(m3u_lines).strip() + "\n")

  print(f"[SYNC OK] Catalog JSON: {len(clean_catalog)} | M3U & Channels JSON: {len(m3u_items)}", flush=True)
  return m3u_items


def merge_into_playlist(items: list, playlist_path: str):
  if not playlist_path or not os.path.exists(playlist_path):
    print(f"[WARN] {playlist_path} not found; skipping merge.", flush=True)
    return

  with open(playlist_path, "r", encoding="utf-8", errors="ignore") as f:
    lines = f.read().splitlines()

  updated_count = 0
  group_fixed_count = 0
  i = 0
  while i < len(lines):
    line = lines[i].strip()
    if line.startswith("#EXTINF:"):
      ch_name = line.split(",", 1)[1].strip() if "," in line else ""
      j = i + 1
      while j < len(lines) and (not lines[j].strip() or lines[j].strip().startswith("#")):
        j += 1

      if j < len(lines):
        best_url = ""
        best_group = ""
        best_score = 0
        for it in items:
          cand_url = normalize_stream_keep_token(it.get("url") or (it.get("urls") or [""])[0])
          if not cand_url:
            continue
          score = smart_name_match_score(it.get("name", ""), it.get("slug", ""), cand_url, ch_name)
          if score >= 60 and score >= best_score:
            best_score = score
            best_url = cand_url
            best_group = (it.get("group") or "").strip()

        override_grp = GROUP_OVERRIDES.get(normalize_name(ch_name))
        target_group = override_grp or best_group
        if target_group and 'group-title="' in lines[i]:
          new_extinf = re.sub(r'group-title="[^"]*"', f'group-title="{target_group}"', lines[i], count=1)
          if new_extinf != lines[i]:
            lines[i] = new_extinf
            group_fixed_count += 1

        if best_url and lines[j].strip() != best_url:
          lines[j] = best_url
          updated_count += 1
          print(f"[REPLACED] {ch_name} -> {best_url}", flush=True)
        i = j + 1
        continue
    i += 1

  with open(playlist_path, "w", encoding="utf-8") as f:
    f.write("\n".join(lines).rstrip() + "\n")
  print(
      f"[DONE] Replaced: {updated_count} | Group fixed: {group_fixed_count} | Total lines kept intact in {playlist_path}",
      flush=True,
  )


if __name__ == "__main__":
  by_slug, urls_by_slug, page_streams = build_base_catalog_and_streams()
  incoming = list(page_streams)

  catalog_list = []
  for ch in by_slug.values():
    ch_copy = dict(ch)
    ch_copy["seed_urls"] = urls_by_slug.get(ch["slug"], [])
    catalog_list.append(ch_copy)

  with ThreadPoolExecutor(max_workers=20) as ex:
    fmap = {ex.submit(fetch_streams_for_channel, ch): ch for ch in catalog_list}
    for fut in as_completed(fmap):
      try:
        rows = fut.result() or []
        for res in rows:
          incoming.append(res)
          print(f"[ALIVE] [{res['group']}] {res['name']} -> {res['url']}", flush=True)
      except Exception:
        pass

  final_catalog = attach_new_links_to_catalog(incoming, by_slug, urls_by_slug)
  final_m3u_items = write_outputs(final_catalog, urls_by_slug)
  merge_into_playlist(final_m3u_items, PLAYLIST_PATH)
