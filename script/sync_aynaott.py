from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
import re
import threading
from urllib.parse import urljoin, urlparse, urlunparse
from bs4 import BeautifulSoup
import requests

AYNA_BASE = "https://web.aynaott.com"
AYNA_PAGES = [
    "https://web.aynaott.com/",
    "https://web.aynaott.com/live-tvs/willow-tv",
    "https://web.aynaott.com/live-tvs/channel-i",
    "https://web.aynaott.com/live-tvs",
    "https://web.aynaott.com/home/blocks/019f0e23-752f-71ba-a0c7-ec33901e27aa",
]

AYNA_MIRRORS = [
    "tvsen7.aynaott.com",
    "tvsen6.aynaott.com",
    "tvsen5.aynaott.com",
    "tvsen3.aynaott.com",
]

_CANDIDATE_PLAYLISTS = [
    "playlist.m3u",
    "../playlist.m3u",
    os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "playlist.m3u",
    ),
]
PLAYLIST_PATH = next(
    (p for p in _CANDIDATE_PLAYLISTS if os.path.exists(p)), "playlist.m3u"
)
AYNA_M3U_OUT = "ayna_folder/aynaott.m3u"
CATALOG_CACHE_PATH = "ayna_folder/ayna_catalog.json"
M3U_EXPORT_JSON_PATH = "ayna_folder/ayna_channels.json"
LIVE_REPORT_PATH = "ayna_folder/ayna_live_report.json"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Origin": "https://web.aynaott.com",
    "Referer": "https://web.aynaott.com/",
}

INITIAL_SPORTS_CATALOG = [
    {"slug": "tsn-1", "name": "TSN 1", "group": "SPORTS", "stream_url": ""},
    {"slug": "tsn-2", "name": "TSN 2", "group": "SPORTS", "stream_url": ""},
    {"slug": "tsn-3", "name": "TSN 3", "group": "SPORTS", "stream_url": ""},
    {"slug": "espn", "name": "ESPN", "group": "SPORTS", "stream_url": ""},
    {
        "slug": "willow-tv",
        "name": "Willow TV",
        "group": "SPORTS",
        "stream_url": "https://tvsen7.aynaott.com/sdnrbyyyysdf/index.m3u8",
    },
    {
        "slug": "willow-sports-2",
        "name": "Willow Sports 2",
        "group": "SPORTS",
        "stream_url": "https://tvsen7.aynaott.com/sdruntsAFfgg/index.m3u8",
    },
    {
        "slug": "tnt-sport-1",
        "name": "TNT Sport 1",
        "group": "SPORTS",
        "stream_url": "https://tvsen5.aynaott.com/asdfadsf/index.m3u8",
    },
    {
        "slug": "t-sports-hd",
        "name": "T Sports HD",
        "group": "SPORTS",
        "stream_url": "https://tvsen5.aynaott.com/Tndtrtnudrnurtmu/index.m3u8",
    },
    {
        "slug": "ptv-sports",
        "name": "PTV Sports",
        "group": "SPORTS",
        "stream_url": "https://tvsen5.aynaott.com/kP9vX2mZ7qL5wN3t/index.m3u8",
    },
    {"slug": "sportv", "name": "Sportv", "group": "SPORTS", "stream_url": ""},
    {
        "slug": "bein-sports-1",
        "name": "Bein Sports 1",
        "group": "SPORTS",
        "stream_url": "",
    },
    {
        "slug": "bleav-football",
        "name": "Bleav Football",
        "group": "SPORTS",
        "stream_url": "",
    },
    {
        "slug": "cricket-gold",
        "name": "Cricket Gold",
        "group": "SPORTS",
        "stream_url": "https://tvsen6.aynaott.com/M2W2UR49dmeKbZnmdRzN/index.m3u8",
    },
    {
        "slug": "xtrem-sports",
        "name": "Xtrem Sports",
        "group": "SPORTS",
        "stream_url": (
            "https://streams2.sofast.tv/v1/master/611d79b11b77e2f571934fd80ca1413453772ac7/e0b81a5c-6ab5-48cd-aaa9-f82de4ab5bf9/manifest.m3u8"
        ),
    },
    {
        "slug": "fox-sports-1",
        "name": "Fox Sports 1",
        "group": "SPORTS",
        "stream_url": "",
    },
    {
        "slug": "fox-sports-2",
        "name": "Fox Sports 2",
        "group": "SPORTS",
        "stream_url": "",
    },
    {
        "slug": "sports-first-tv",
        "name": "Sports First TV",
        "group": "SPORTS",
        "stream_url": (
            "https://d4ddgdmj1cvnm.cloudfront.net/scheduler/scheduleMaster/409.m3u8"
        ),
    },
    {
        "slug": "goal-tv",
        "name": "Goal TV",
        "group": "SPORTS",
        "stream_url": (
            "https://streams2.sofast.tv/sofastplayout/WiseM3U8_1/master.m3u8"
        ),
    },
    {
        "slug": "dubai-sports-1",
        "name": "Dubai Sports 1",
        "group": "SPORTS",
        "stream_url": "",
    },
    {
        "slug": "dd-sports",
        "name": "DD Sports",
        "group": "SPORTS",
        "stream_url": "",
    },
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
    ("hbo-2", "HBO 2", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    (
        "sky-cinema-animation",
        "Sky Cinema Animation",
        "ENGLISH (MOVIES & ENTERTAINMENT)",
    ),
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
    "willow tv": ["willow tv", "willow", "willow hd", "sdnrbyyyysdf"],
    "willow sports 2": ["willow sports 2", "willow 2", "sdruntsaffgg"],
    "tnt sport 1": ["tnt sport 1", "tnt sports 1", "asdfadsf"],
    "t sports hd": ["t sports hd", "t sports", "tsports", "tndtrtnudrnurtmu"],
    "ptv sports": ["ptv sports", "ptvsports", "kp9vx2mz7ql5wn3t"],
    "sportv": ["sportv"],
    "bein sports 1": ["bein sports 1", "bein sports", "bein 1"],
    "bleav football": ["bleav football", "bleav"],
    "cricket gold": ["cricket gold", "m2w2ur49dmekbznmdrzn"],
    "xtrem sports": [
        "xtrem sports",
        "extreme sports",
        "e0b81a5c-6ab5-48cd-aaa9-f82de4ab5bf9",
    ],
    "fox sports 1": ["fox sports 1", "fs1", "fox sports1"],
    "fox sports 2": ["fox sports 2", "fs2", "fox sports2"],
    "sports first tv": [
        "sports first tv",
        "sports first",
        "schedulemaster/409",
    ],
    "goal tv": ["goal tv", "wisem3u8_1"],
    "dubai sports 1": ["dubai sports 1", "dubai sports"],
    "dd sports": ["dd sports", "doordarshan sports"],
    "channel i": ["channel i", "channel-i", "channel 1"],
    "sony aath": ["sony aath", "sonyaath", "sony 8"],
    "colors bangla": ["colors bangla", "u3lknq7uhhfx"],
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
    "hbo": ["hbo", "/hbo/"],
    "hbo 2": ["hbo 2", "hbo2", "/hbo2/"],
    "sky cinema animation": ["sky cinema animation", "sky cinema"],
    "life time": ["life time", "lifetime"],
}

STOP_WORDS = {
    "hd",
    "fhd",
    "sd",
    "4k",
    "live",
    "stream",
    "official",
    "tv",
    "channel",
    "bd",
    "bangla",
    "bengali",
    "hindi",
    "english",
    "sports",
    "sport",
    "news",
    "plus",
    "max",
    "world",
    "intl",
    "international",
}

NOISE_SOURCE_NAMES = {
    "aynaott",
    "live tv",
    "live tvs",
    "home",
    "drama",
    "movies",
    "series",
    "subscribe",
    "login",
    "search",
    "more like this",
    "sort recommended",
}

_CHECK_CACHE = {}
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
  if n_low in NOISE_SOURCE_NAMES or s_low in {
      "live-tvs",
      "home",
      "drama",
      "movies",
      "series",
  }:
    return True
  return False


def is_vod_url(url: str) -> bool:
  low = (url or "").lower()
  return "/vod/" in low or ".mp4/" in low or "full_drama" in low


def expand_mirror_urls(url: str) -> list:
  u = (url or "").strip()
  if not u:
    return []
  parsed = urlparse(u)
  host = (parsed.netloc or "").lower()
  if not host.endswith(".aynaott.com") or host.startswith("vods"):
    return [u]

  out = [u]
  for m_host in AYNA_MIRRORS:
    cand = urlunparse(parsed._replace(netloc=m_host))
    if cand not in out:
      out.append(cand)
  return out


def extract_name_tokens(text: str) -> set:
  norm = normalize_name(text)
  if not norm:
    return set()
  tokens = {
      tok for tok in norm.split() if len(tok) > 1 and tok not in STOP_WORDS
  }
  return tokens if tokens else set(norm.split())


def infer_name_from_url(url: str) -> str:
  cleaned = re.sub(r"https?://", "", (url or "").lower())
  cleaned = cleaned.split("?", 1)[0]
  parts = re.split(r"[/._-]+", cleaned)
  meaningful = [
      p
      for p in parts
      if p
      and len(p) > 2
      and p
      not in {
          "http",
          "https",
          "www",
          "m3u8",
          "mpd",
          "ts",
          "index",
          "playlist",
          "master",
          "live",
          "stream",
          "hls",
          "dash",
          "chunklist",
          "manifest",
          "com",
          "net",
          "org",
          "in",
      }
      and not p.isdigit()
  ]
  if not meaningful:
    return "Live Channel"
  return " ".join(meaningful[:3]).title()


def guess_group(name: str, slug: str) -> str:
  low = f"{name} {slug}".lower()
  if any(
      k in low
      for k in [
          "sport",
          "willow",
          "tsn",
          "ptv",
          "bein",
          "tnt",
          "espn",
          "bleav",
          "cricket gold",
          "ifa",
          "nfl",
          "talksport",
          "bahrain",
          "sharjah",
          "golf",
          "arq",
          "goal",
      ]
  ):
    return "SPORTS"
  if any(k in low for k in ["disney", "teennick", "cartoon", "nick"]):
    return "CARTOON"
  if any(
      k in low
      for k in [
          "discovery",
          "national geographic",
          "nat geo",
          "travelxp",
          "history",
      ]
  ):
    return "DOCUMENTARY"
  if any(
      k in low
      for k in [
          "sony aath",
          "kolkata",
          "sonar",
          "rupshi",
          "rupsi",
          "ghanta",
          "sangeet",
          "khushboo",
          "thikana",
          "rplus",
          "assam",
          "enterr10",
          "colors",
          "rongon",
          "rongeon",
      ]
  ):
    return "INDIAN BANGLA"
  if any(
      k in low
      for k in [
          "bangla",
          "peace tv",
          "dhoom",
          "iqra",
          "ntv",
          "rtv",
          "etv",
          "maasranga",
          "deepto",
          "ekhon",
          "ekattor",
          "jamuna",
          "news 24",
          "channel 24",
          "dbc",
          "independent",
          "sa tv",
          "asian tv",
          "gazi",
          "channel 9",
          "desh",
          "boishakhi",
          "mohona",
          "nexus",
          "bijoy",
          "global tv",
          "my tv",
          "ananda",
          "btv",
          "channel i",
      ]
  ):
    return "BANGLA"
  if any(
      k in low
      for k in [
          "hindi",
          "goldmines",
          "dangal",
          "shemaroo",
          "dhamaal",
          "b4u",
          "dabangg",
          "zoom",
          "manoranjan",
          "pictures",
          "and tv",
          "bharat",
          "india",
          "tashan",
          "jalwa",
          "taaza",
          "dhinchak",
          "9xm",
          "mastiii",
          "samachar",
          "network 10",
      ]
  ):
    return "HINDI"
  return "ENGLISH (MOVIES & ENTERTAINMENT)"


def smart_name_match_score(
    source_name: str, source_slug: str, source_url: str, target_name: str
) -> int:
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
    t_hit = (t_norm == key_norm) or any(
        a and (a == t_norm or f" {a} " in f" {t_norm} ") for a in alias_norms
    )
    s_hit = any(
        a
        and (
            a == s_norm
            or a == sl_norm
            or (s_norm and a in s_norm)
            or a.replace(" ", "") in u_low
            or a.replace(" ", "_") in u_low
        )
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


def fetch_text(url: str, timeout: int = 5) -> str:
  try:
    r = _SESSION.get(url, timeout=timeout)
    if r.status_code != 200:
      return ""
    return r.text or ""
  except Exception:
    return ""


def check_stream_live(url: str, timeout: int = 5) -> dict:
  with _CACHE_LOCK:
    if url in _CHECK_CACHE:
      return _CHECK_CACHE[url]

  result = {"alive": False, "status": 0, "reason": "unknown"}
  try:
    r = _SESSION.get(
        url, timeout=timeout, allow_redirects=True, stream=True
    )
    status = r.status_code
    if not (200 <= status < 400):
      r.close()
      result = {"alive": False, "status": status, "reason": "http_error"}
    else:
      body = b""
      for part in r.iter_content(chunk_size=2048):
        if part:
          body += part
        if len(body) >= 4096:
          break
      r.close()

      text = body.decode("utf-8", errors="ignore")
      is_hls = (
          ("#EXTM3U" in text)
          or ("#EXTINF" in text)
          or ("#EXT-X-STREAM-INF" in text)
      )
      is_dash = ("<MPD" in text) or ("<Period" in text)

      if not (is_hls or is_dash):
        result = {"alive": False, "status": status, "reason": "not_manifest"}
      else:
        variant_ok = True
        if is_hls and "#EXT-X-STREAM-INF" in text:
          variants = [
              ln.strip()
              for ln in text.splitlines()
              if ln.strip() and not ln.startswith("#")
          ]
          if variants:
            v_url = urljoin(r.url, variants[0])
            vr = _SESSION.get(v_url, timeout=timeout, stream=True)
            variant_ok = 200 <= vr.status_code < 400
            vr.close()
        if not variant_ok:
          result = {"alive": False, "status": status, "reason": "variant_dead"}
        else:
          result = {"alive": True, "status": status, "reason": "ok"}
  except Exception as e:
    result = {"alive": False, "status": 0, "reason": type(e).__name__}

  with _CACHE_LOCK:
    _CHECK_CACHE[url] = result
  return result


def is_alive_stream(url: str) -> bool:
  return check_stream_live(url)["alive"]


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


def build_base_catalog_and_streams() -> tuple:
  by_slug = {}
  urls_by_slug = {}

  def register(slug: str, name: str, group: str, stream_url: str = ""):
    s = (slug or "").strip().lower()
    if not s or is_noise_source(name, s):
      return
    n = (name or s.replace("-", " ").title()).strip()
    g = (group or guess_group(n, s)).strip()
    u = (stream_url or "").strip()

    if s not in by_slug:
      by_slug[s] = {"slug": s, "name": n, "group": g, "stream_url": u}
      urls_by_slug[s] = []
    else:
      if n and by_slug[s]["name"] == s.replace("-", " ").title():
        by_slug[s]["name"] = n
      if g:
        by_slug[s]["group"] = g
      if u and not by_slug[s]["stream_url"]:
        by_slug[s]["stream_url"] = u

    if u and not is_vod_url(u) and u not in urls_by_slug[s]:
      urls_by_slug[s].append(u)

  for item in INITIAL_SPORTS_CATALOG:
    register(
        item["slug"], item["name"], item["group"], item.get("stream_url", "")
    )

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

  stream_rx = re.compile(
      r'https?://[^\s"\'<>\\]+\.(?:m3u8|mpd)(?:\?[^\s"\'<>\\]*)?',
      re.IGNORECASE,
  )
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
      label = re.sub(r"\s+", " ", a.get_text(" ", strip=True)).strip()
      if not label:
        label = slug.replace("-", " ").title()
      if slug not in by_slug and not is_noise_source(label, slug):
        new_slugs += 1
        print(
            f"[NEW] Discovered slug -> [{guess_group(label, slug)}] {label} ({slug})",
            flush=True,
        )
      register(slug, label, guess_group(label, slug), "")

    if page_slug and not is_noise_source(page_name, page_slug):
      for raw_u in stream_rx.findall(html.replace("\\/", "/")):
        u = raw_u.strip()
        if u and not is_vod_url(u) and u not in seen_urls:
          seen_urls.add(u)
          discovered_streams.append({
              "name": page_name,
              "slug": page_slug,
              "group": guess_group(page_name, page_slug),
              "url": u,
          })

  print(
      f"[INFO] Catalog ready: {len(by_slug)} unique channels ({new_slugs} newly found on pages)",
      flush=True,
  )
  return by_slug, urls_by_slug, discovered_streams


def fetch_stream_for_channel(ch: dict) -> list:
  page_url = f"{AYNA_BASE}/live-tvs/{ch['slug']}"
  html = fetch_text(page_url, timeout=5)
  if not html:
    return []

  stream_rx = re.compile(
      r'https?://[^\s"\'<>\\]+\.(?:m3u8|mpd)(?:\?[^\s"\'<>\\]*)?',
      re.IGNORECASE,
  )
  found = []
  for raw_u in stream_rx.findall(html.replace("\\/", "/")):
    u = raw_u.strip()
    if u and not is_vod_url(u):
      found.append({
          "slug": ch["slug"],
          "name": ch["name"],
          "group": ch["group"],
          "url": u,
      })
  return found


def parse_existing_m3u(m3u_path: str) -> list:
  if not os.path.exists(m3u_path):
    return []
  with open(m3u_path, "r", encoding="utf-8", errors="ignore") as f:
    raw_text = re.sub(r"\s+(#EXTINF:)", r"\n\1", f.read())
    lines = raw_text.splitlines()

  parsed = []
  cur_name = ""
  cur_group = "BANGLA"
  for raw in lines:
    line = raw.strip()
    if not line:
      continue
    if line.startswith("#EXTINF:"):
      m_grp = re.search(
          r'group-title=["\']([^"\']*)["\']', line, re.IGNORECASE
      )
      cur_group = m_grp.group(1).strip() if m_grp else "BANGLA"
      cur_name = line.split(",", 1)[1].strip() if "," in line else "Channel"
    elif not line.startswith("#"):
      urls = [u.strip() for u in re.split(r"\s{2,}", line) if u.strip()]
      slug = re.sub(r"[^a-z0-9]+", "-", normalize_name(cur_name)).strip("-")
      for u in urls:
        if is_vod_url(u):
          continue
        parsed.append({
            "slug": slug or "channel",
            "name": cur_name or "Channel",
            "group": cur_group or guess_group(cur_name, slug),
            "url": u,
        })
      cur_name = ""
  return parsed


def attach_new_links_to_catalog(
    incoming_links: list, by_slug: dict, urls_by_slug: dict, live_map: dict
) -> list:
  attached = 0
  created = 0

  for item in incoming_links:
    u = (item.get("url") or item.get("stream_url") or "").strip()
    if not u or is_vod_url(u):
      continue
    if not live_map.get(u, {}).get("alive", False):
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
      urls_by_slug.setdefault(best_slug, [])
      if u not in urls_by_slug[best_slug]:
        urls_by_slug[best_slug].append(u)
        attached += 1
        print(
            f"[AUTO-ATTACH] {target['name']} ({best_slug}) <- '{name or infer_name_from_url(u)}' [score={best_score}]",
            flush=True,
        )
      target["stream_url"] = u
      if grp:
        target["group"] = grp
    else:
      new_slug = (
          slug
          or re.sub(
              r"[^a-z0-9]+",
              "-",
              normalize_name(name or infer_name_from_url(u)),
          ).strip("-")
      )
      if not new_slug or is_noise_source(name, new_slug):
        continue
      new_name = name or new_slug.replace("-", " ").title()
      new_grp = grp or guess_group(new_name, new_slug)
      by_slug[new_slug] = {
          "slug": new_slug,
          "name": new_name,
          "group": new_grp,
          "stream_url": u,
      }
      urls_by_slug[new_slug] = [u]
      created += 1
      print(
          f"[AUTO-NEW] {new_name} ({new_slug}) [{new_grp}] -> {u}", flush=True
      )

  print(
      f"[AUTO-SUMMARY] Attached live: {attached} | New live channels: {created}",
      flush=True,
  )
  return list(by_slug.values())


def write_outputs(
    catalog_entries: list, urls_by_slug: dict, live_map: dict, report: list
) -> list:
  save_catalog_json(catalog_entries)

  m3u_items = []
  for e in catalog_entries:
    s = e["slug"]
    live_urls = [
        u
        for u in (urls_by_slug.get(s) or [])
        if live_map.get(u, {}).get("alive", False)
    ]
    if live_urls:
      m3u_items.append({
          "slug": s,
          "name": e["name"],
          "group": e["group"],
          "url": live_urls[0],
          "urls": live_urls,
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

  with open(LIVE_REPORT_PATH, "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

  print(
      f"[SYNC OK] Catalog JSON: {len(catalog_entries)} | Live M3U & JSON: {len(m3u_items)}",
      flush=True,
  )
  return m3u_items


def merge_into_playlist(items: list, playlist_path: str, live_map: dict):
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
      while j < len(lines) and (
          not lines[j].strip() or lines[j].strip().startswith("#")
      ):
        j += 1

      if j < len(lines):
        existing_urls = [u.strip() for u in lines[j].split("  ") if u.strip()]
        alive_existing = [
            u for u in existing_urls if live_map.get(u, {}).get("alive", False)
        ]
        existing_set = set(alive_existing)
        new_for_ch = []

        for it in items:
          cand_urls = it.get("urls") or ([it["url"]] if it.get("url") else [])
          for u in cand_urls:
            u = u.strip()
            if (
                u
                and live_map.get(u, {}).get("alive", False)
                and u not in existing_set
                and smart_name_match_score(
                    it.get("name", ""), it.get("slug", ""), u, ch_name
                )
                >= 60
            ):
              new_for_ch.append(u)
              existing_set.add(u)

        merged_urls = alive_existing + new_for_ch
        if merged_urls and merged_urls != existing_urls:
          lines[j] = "  ".join(merged_urls)
          added_count += len(new_for_ch)
          print(
              f"[MERGED] {ch_name}: {len(merged_urls)} live link(s) (+{len(new_for_ch)} new)",
              flush=True,
          )
        i = j + 1
        continue
    i += 1

  with open(playlist_path, "w", encoding="utf-8") as f:
    f.write("\n".join(lines).rstrip() + "\n")
  print(
      f"[DONE] Playlist updated ({playlist_path}): +{added_count} new live link(s)",
      flush=True,
  )


if __name__ == "__main__":
  by_slug, urls_by_slug, page_streams = build_base_catalog_and_streams()

  incoming = list(page_streams)
  incoming.extend(parse_existing_m3u(AYNA_M3U_OUT))

  for item in INITIAL_SPORTS_CATALOG:
    if item.get("stream_url"):
      incoming.append({
          "slug": item["slug"],
          "name": item["name"],
          "group": item["group"],
          "url": item["stream_url"],
      })

  catalog_list = list(by_slug.values())
  with ThreadPoolExecutor(max_workers=20) as ex:
    fmap = {
        ex.submit(fetch_stream_for_channel, ch): ch for ch in catalog_list
    }
    for fut in as_completed(fmap):
      try:
        res_list = fut.result() or []
        incoming.extend(res_list)
      except Exception:
        pass

  # প্রতিটি URL-এর mirror candidate (tvsen7/6/5/3) তৈরি করে একসাথে live check
  candidate_urls = set()
  expanded_incoming = []
  for it in incoming:
    u = (it.get("url") or "").strip()
    if not u or is_vod_url(u):
      continue
    for m_url in expand_mirror_urls(u):
      candidate_urls.add(m_url)
      expanded_incoming.append({**it, "url": m_url})

  print(f"[INFO] Checking {len(candidate_urls)} candidate URLs...", flush=True)

  live_map = {}
  report = []
  with ThreadPoolExecutor(max_workers=24) as ex:
    fmap = {ex.submit(check_stream_live, u): u for u in candidate_urls}
    for fut in as_completed(fmap):
      u = fmap[fut]
      chk = fut.result()
      live_map[u] = chk
      report.append({"url": u, **chk})
      if chk["alive"]:
        print(f"[ALIVE] ({chk['reason']} {chk['status']}) -> {u}", flush=True)

  # পুরোনো urls_by_slug-এর ভেতরেও mirror expand করে রাখা
  for s_key, u_list in list(urls_by_slug.items()):
    exp = []
    for u in u_list:
      for m_url in expand_mirror_urls(u):
        if m_url not in exp:
          exp.append(m_url)
    urls_by_slug[s_key] = exp

  final_catalog = attach_new_links_to_catalog(
      expanded_incoming, by_slug, urls_by_slug, live_map
  )
  final_m3u_items = write_outputs(final_catalog, urls_by_slug, live_map, report)
  merge_into_playlist(final_m3u_items, PLAYLIST_PATH, live_map)
