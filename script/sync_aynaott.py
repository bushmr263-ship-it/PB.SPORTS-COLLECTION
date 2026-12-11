from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
import re
import threading
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import requests

AYNA_BASE = "https://web.aynaott.com"
AYNA_PAGES = [
    "https://web.aynaott.com/",
    "https://web.aynaott.com/live-tvs",
    "https://web.aynaott.com/live-tvs/willow-tv",
    "https://web.aynaott.com/live-tvs/sony-aath",
    "https://web.aynaott.com/home/blocks/019f0e23-752f-71ba-a0c7-ec33901e27aa",
]

PLAYLIST_PATH = "playlist.m3u"
AYNA_M3U_OUT = "ayna_folder/aynaott.m3u"
CATALOG_CACHE_PATH = "ayna_folder/ayna_catalog.json"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Origin": "https://web.aynaott.com",
    "Referer": "https://web.aynaott.com/",
}

KNOWN_CHANNELS = [
    # Sports
    ("tsn-1", "TSN 1", "SPORTS"),
    ("tsn-2", "TSN 2", "SPORTS"),
    ("tsn-3", "TSN 3", "SPORTS"),
    ("espn", "ESPN", "SPORTS"),
    ("willow-tv", "Willow TV", "SPORTS"),
    ("willow-sports-2", "Willow Sports 2", "SPORTS"),
    ("tnt-sport-1", "TNT Sport 1", "SPORTS"),
    ("t-sports-hd", "T Sports HD", "SPORTS"),
    ("ptv-sports", "PTV Sports", "SPORTS"),
    ("sportv", "Sportv", "SPORTS"),
    ("bein-sports-1", "Bein Sports 1", "SPORTS"),
    ("bleav-football", "Bleav Football", "SPORTS"),
    ("cricket-gold", "Cricket Gold", "SPORTS"),
    ("xtrem-sports", "Xtrem Sports", "SPORTS"),
    ("fox-sports-1", "Fox Sports 1", "SPORTS"),
    ("fox-sports-2", "Fox Sports 2", "SPORTS"),
    ("sports-first-tv", "Sports First TV", "SPORTS"),
    ("goal-tv", "Goal TV", "SPORTS"),
    ("dubai-sports-1", "Dubai Sports 1", "SPORTS"),
    ("dd-sports", "DD Sports", "SPORTS"),
    ("ifa", "IFA", "SPORTS"),
    ("nfl-network", "NFL Network", "SPORTS"),
    ("talksport", "talkSPORT", "SPORTS"),
    ("bahrain-sports", "Bahrain Sports", "SPORTS"),
    ("more-than-sports", "More Than Sports", "SPORTS"),
    ("arq-sports-network", "ARQ Sports Network", "SPORTS"),
    ("sharjah-sports", "Sharjah Sports", "SPORTS"),
    ("nbc-golf", "NBC Golf", "SPORTS"),
    # Bangla
    ("atn-bangla", "ATN Bangla", "BANGLA"),
    ("gtv", "Gazi TV", "BANGLA"),
    ("ekhon-tv", "Ekhon TV", "BANGLA"),
    ("btv-world", "BTV World", "BANGLA"),
    ("peace-tv-bangla-hd", "Peace TV Bangla HD", "BANGLA"),
    ("dhoom-music-bangla", "Dhoom Music Bangla", "BANGLA"),
    ("iqra-bangla", "IQRA Bangla", "BANGLA"),
    ("channel-i", "Channel I", "BANGLA"),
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
    # Indian Bangla
    ("sony-aath", "Sony AATH", "INDIAN BANGLA"),
    ("sangeet-bangla", "Sangeet Bangla", "INDIAN BANGLA"),
    ("colors-bangla", "Colors Bangla", "INDIAN BANGLA"),
    ("zee-24-ghanta", "Zee 24 Ghanta", "INDIAN BANGLA"),
    ("kolkata-tv", "kolkata TV", "INDIAN BANGLA"),
    ("zee-bangla-sonar", "Zee Bangla Sonar", "INDIAN BANGLA"),
    ("rupshi-bangla", "Rupshi Bangla", "INDIAN BANGLA"),
    ("rongon", "Rongon", "INDIAN BANGLA"),
    ("star-news", "Star News", "INDIAN BANGLA"),
    ("thikana", "Thikana", "INDIAN BANGLA"),
    ("khushboo", "Khushboo", "INDIAN BANGLA"),
    ("republic-bangla", "Republic Bangla", "INDIAN BANGLA"),
    ("tv9-bangla", "TV9 Bangla", "INDIAN BANGLA"),
    ("assam-talks", "ASSAM TALKS", "INDIAN BANGLA"),
    ("rplus", "RPLUS", "INDIAN BANGLA"),
    ("news-time-bangla", "NEWS TIME BANGLA", "INDIAN BANGLA"),
    ("enterr10-bangla", "Enterr10 Bangla", "INDIAN BANGLA"),
    # Hindi & Music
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
    ("hindi-khabar", "Hindi Khabar", "HINDI"),
    ("india-today", "India Today", "HINDI"),
    ("anb-news", "ANB News", "HINDI"),
    ("9x-tashan", "9X Tashan", "HINDI"),
    ("9x-jalwa", "9x Jalwa", "HINDI"),
    ("goldmines", "Goldmines", "HINDI"),
    ("goldmines-movies", "Goldmines Movies", "HINDI"),
    ("goldmines-bollywood", "Goldmines Bollywood", "HINDI"),
    ("news-india-24x7", "News India 24x7", "HINDI"),
    ("dangal-2", "Dangal 2", "HINDI"),
    ("dangal", "Dangal", "HINDI"),
    ("shemaroo-tv", "Shemaroo TV", "HINDI"),
    ("dhamaal", "Dhamaal", "HINDI"),
    ("hi-dost", "Hi Dost", "HINDI"),
    ("news-1-india", "News 1 India", "HINDI"),
    ("sadhna-prime-news", "Sadhna Prime News", "HINDI"),
    ("b4u-kadak", "B4U Kadak", "HINDI"),
    ("dabangg", "Dabangg", "HINDI"),
    ("taaza-tv", "Taaza TV", "HINDI"),
    ("dhinchak", "Dhinchak", "HINDI"),
    ("b4u-hitz", "B4U Hitz", "HINDI"),
    ("geo-ent", "Geo ENT", "HINDI"),
    ("and-tv", "And tv", "HINDI"),
    ("manoranjan-movies", "Manoranjan Movies", "HINDI"),
    ("manoranjan-tv", "Manoranjan TV", "HINDI"),
    # Cartoon & Documentary
    ("disney-xd", "Disney XD", "CARTOON"),
    ("teennick", "TeenNick", "CARTOON"),
    ("discovery-hd", "Discovery HD", "DOCUMENTARY"),
    ("national-geographic-channel", "National Geographic Channel", "DOCUMENTARY"),
    ("travelxp", "Travelxp", "DOCUMENTARY"),
    # Movies & International
    ("hbo", "HBO", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("sky-cinema-animation", "Sky Cinema Animation", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("ytv", "YTV", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("world-war-tv", "World War TV", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("bbc-news", "BBC News", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("dw-news", "DW News", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("cnn", "CNN", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("aljazeera-news", "Aljazeera News", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("bloomberg-tv", "Bloomberg TV", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("abc-news", "ABC News", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("cnbc-tv", "CNBC TV", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("cp-24", "CP 24", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("fox-news", "Fox News", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("sky-news", "Sky News", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("abc-7-bay", "ABC 7 Bay", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("msnbc-news", "MSNBC News", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("trt-world", "TRT World", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("mtv", "MTV", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("amc", "Amc", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("wion", "Wion", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("life-time", "LIFE TIME", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("afroturk-tv", "Afroturk TV", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    ("fox-business", "Fox business", "ENGLISH (MOVIES & ENTERTAINMENT)"),
]

CHANNEL_ALIASES = {
    "sony aath": ["sony aath", "sonyaath", "sony 8"],
    "espn": ["espn"],
    "willow tv": ["willow tv", "willow", "willow hd"],
    "willow sports 2": ["willow sports 2", "willow 2"],
    "tsn 1": ["tsn 1", "tsn1"],
    "tsn 2": ["tsn 2", "tsn2"],
    "tsn 3": ["tsn 3", "tsn3"],
    "tnt sport 1": ["tnt sport 1", "tnt sports 1"],
    "t sports": ["t sports", "t sports hd", "tsports"],
    "ptv sports": ["ptv sports", "ptvsports"],
    "bein sports 1": ["bein sports 1", "bein sports", "bein 1"],
    "bleav football": ["bleav football", "bleav"],
    "cricket gold": ["cricket gold"],
    "xtrem sports": ["xtrem sports", "extreme sports"],
    "fox sports 1": ["fox sports 1", "fs1", "fox sports1"],
    "fox sports 2": ["fox sports 2", "fs2", "fox sports2"],
    "sports first tv": ["sports first tv", "sports first"],
    "goal tv": ["goal tv"],
    "dubai sports 1": ["dubai sports 1", "dubai sports"],
    "dd sports": ["dd sports", "doordarshan sports"],
    "ifa": ["ifa"],
    "nfl network": ["nfl network", "nfl"],
    "talksport": ["talksport", "talk sport"],
    "bahrain sports": ["bahrain sports"],
    "more than sports": ["more than sports"],
    "arq sports network": ["arq sports network", "arq sports"],
    "sharjah sports": ["sharjah sports"],
    "nbc golf": ["nbc golf", "golf"],
    "atn bangla": ["atn bangla", "atnbangla"],
    "gtv": ["gtv", "gazi tv"],
    "ekhon tv": ["ekhon tv", "ekhon"],
    "btv world": ["btv world"],
    "peace tv bangla": ["peace tv bangla hd", "peace tv bangla", "peace tv"],
    "dhoom music bangla": ["dhoom music bangla", "dhoom music"],
    "iqra bangla": ["iqra bangla", "iqra"],
    "channel i": ["channel i", "channel-i"],
    "ntv": ["ntv"],
    "bangla vision": ["bangla vision", "banglavision"],
    "rtv": ["rtv"],
    "ekushey tv": ["etv", "ekushey tv"],
    "maasranga tv": ["maasranga tv", "maasranga"],
    "deepto tv": ["deepto tv", "deepto"],
    "ekattor tv": ["ekattor tv", "ekattor"],
    "jamuna tv": ["jamuna tv", "jamuna"],
    "news 24": ["news 24", "news 24 bd", "news24"],
    "channel 24": ["channel 24", "channel24"],
    "dbc news": ["dbc news", "dbc"],
    "atn news": ["atn news", "atnnews"],
    "independent tv": ["independent tv", "independent"],
    "satv": ["sa tv", "satv", "sa-tv"],
    "asian tv": ["asian tv", "asiantv"],
    "channel 9": ["channel 9", "channel9"],
    "bangla tv": ["bangla tv", "banglatv"],
    "desh tv": ["desh tv", "deshtv"],
    "boishakhi tv": ["boishakhi tv", "boishakhi"],
    "mohona tv": ["mohona tv", "mohona"],
    "nexus tv": ["nexus tv", "nexus"],
    "bijoy tv": ["bijoy tv", "bijoy"],
    "global tv": ["global tv", "globaltv"],
    "my tv": ["my tv", "mytv"],
    "ananda tv": ["ananda tv", "ananda"],
    "btv": ["btv", "btv national hd", "btv national"],
    "btv ctg": ["btv ctg", "btv chattogram"],
    "btv news": ["btv news"],
    "sangeet bangla": ["sangeet bangla"],
    "colors bangla": ["colors bangla"],
    "zee 24 ghanta": ["zee 24 ghanta"],
    "kolkata tv": ["kolkata tv"],
    "zee bangla sonar": ["zee bangla sonar"],
    "rupshi bangla": ["rupshi bangla", "rupsi bangla"],
    "rongon": ["rongon", "rongeon"],
    "republic bangla": ["republic bangla"],
    "tv9 bangla": ["tv9 bangla"],
    "enterr10 bangla": ["enterr10 bangla"],
    "and pictures hd": ["and pictures hd", "and pictures"],
    "music india": ["music india"],
    "hindi classic 24": ["hindi classic 24"],
    "9xm": ["9xm", "9x m"],
    "zoom tv": ["zoom tv", "zoom"],
    "mastiii": ["mastiii", "masti"],
    "disney xd": ["disney xd"],
    "teennick": ["teennick", "teen nick"],
    "discovery": ["discovery hd", "discovery"],
    "national geographic": ["national geographic channel", "national geographic"],
    "travelxp": ["travelxp", "travel xp"],
    "hbo": ["hbo"],
    "sky cinema": ["sky cinema animation", "sky cinema"],
    "ytv": ["ytv"],
    "world war tv": ["world war tv"],
    "bbc news": ["bbc news", "bbc world news"],
    "dw news": ["dw news", "dw"],
    "cnn": ["cnn"],
    "al jazeera": ["aljazeera news", "al jazeera"],
    "fox news": ["fox news"],
    "sky news": ["sky news"],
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


def fetch_text(url: str, timeout: int = 5) -> str:
  try:
    r = _SESSION.get(url, timeout=timeout)
    if r.status_code != 200:
      return ""
    return r.text or ""
  except Exception:
    return ""


def is_alive_stream(url: str) -> bool:
  with _CACHE_LOCK:
    if url in _URL_CACHE:
      return _URL_CACHE[url]

  alive = False
  try:
    r = _SESSION.get(url, timeout=4, stream=True)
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
    _URL_CACHE[url] = alive
  return alive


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
      ]
  ):
    return "HINDI"
  return "ENGLISH (MOVIES & ENTERTAINMENT)"


def load_cached_catalog() -> dict:
  if not os.path.exists(CATALOG_CACHE_PATH):
    return {}
  try:
    with open(CATALOG_CACHE_PATH, "r", encoding="utf-8") as f:
      data = json.load(f)
      if isinstance(data, dict):
        return data
  except Exception:
    pass
  return {}


def save_cached_catalog(entries: list):
  os.makedirs(os.path.dirname(CATALOG_CACHE_PATH) or ".", exist_ok=True)
  with open(CATALOG_CACHE_PATH, "w", encoding="utf-8") as f:
    json.dump(entries, f, ensure_ascii=False, indent=2)


def scrape_catalog() -> list:
  merged_map = {}

  for cached in load_cached_catalog():
    s = (cached.get("slug") or "").strip().lower()
    if s:
      merged_map[s] = {
          "slug": s,
          "name": cached.get("name") or s.replace("-", " ").title(),
          "group": cached.get("group") or guess_group(cached.get("name", ""), s),
          "stream_url": cached.get("stream_url") or "",
      }

  for slug, name, grp in KNOWN_CHANNELS:
    prev = merged_map.get(slug, {})
    merged_map[slug] = {
        "slug": slug,
        "name": name,
        "group": grp,
        "stream_url": prev.get("stream_url") or "",
    }

  new_count = 0
  for page_url in AYNA_PAGES:
    html = fetch_text(page_url, timeout=6)
    if not html:
      continue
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
      if slug not in merged_map:
        grp = guess_group(label, slug)
        merged_map[slug] = {
            "slug": slug,
            "name": label,
            "group": grp,
            "stream_url": "",
        }
        new_count += 1
        print(f"[NEW] Added channel -> [{grp}] {label} ({slug})", flush=True)
      elif label and merged_map[slug]["name"] == slug.replace("-", " ").title():
        merged_map[slug]["name"] = label

  catalog = list(merged_map.values())
  save_cached_catalog(catalog)
  print(
      f"[INFO] Catalog ready: {len(catalog)} total channels ({new_count} newly discovered)",
      flush=True,
  )
  return catalog


def fetch_stream_for_channel(ch: dict):
  page_url = f"{AYNA_BASE}/live-tvs/{ch['slug']}"
  html = fetch_text(page_url, timeout=5)
  if not html:
    return None

  stream_rx = re.compile(
      r'https?://[^\s"\'<>\\]+\.(?:m3u8|mpd)(?:\?[^\s"\'<>\\]*)?',
      re.IGNORECASE,
  )

  for raw_u in stream_rx.findall(html.replace("\\/", "/")):
    u = raw_u.strip()
    if is_alive_stream(u):
      ch["stream_url"] = u
      return {
          "slug": ch["slug"],
          "name": ch["name"],
          "group": ch["group"],
          "url": u,
      }

  return None


def save_ayna_m3u(items: list, out_path: str):
  os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
  lines = ["#EXTM3U"]
  for it in items:
    lines.append(f'#EXTINF:-1 group-title="{it["group"]}",{it["name"]}')
    lines.append(it["url"])
  with open(out_path, "w", encoding="utf-8") as f:
    f.write("\n".join(lines).strip() + "\n")
  print(f"[OK] Saved {len(items)} live stream(s) to {out_path}", flush=True)


def match_target_key(target_name: str, item: dict) -> bool:
  t_norm = normalize_name(target_name)
  i_norm = normalize_name(item["name"])
  s_norm = normalize_name(item["slug"])
  u_low = item["url"].lower()

  for key, aliases in CHANNEL_ALIASES.items():
    key_norm = normalize_name(key)
    alias_norms = [normalize_name(a) for a in aliases]
    if t_norm == key_norm or key_norm in t_norm:
      for an in alias_norms:
        if an and (
            an == i_norm
            or an == s_norm
            or an in i_norm
            or an.replace(" ", "") in u_low
            or an.replace(" ", "_") in u_low
        ):
          return True

  return bool(t_norm and i_norm and t_norm == i_norm)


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
      while j < len(lines) and (
          not lines[j].strip() or lines[j].strip().startswith("#")
      ):
        j += 1

      if j < len(lines):
        existing_urls = [u.strip() for u in lines[j].split("  ") if u.strip()]
        existing_set = set(existing_urls)
        new_for_ch = []

        for it in items:
          u = it["url"].strip()
          if u and u not in existing_set and match_target_key(ch_name, it):
            new_for_ch.append(u)
            existing_set.add(u)

        if new_for_ch:
          lines[j] = "  ".join(existing_urls + new_for_ch)
          added_count += len(new_for_ch)
          print(f"[MERGED] {ch_name}: +{len(new_for_ch)} link(s)", flush=True)
        i = j + 1
        continue
    i += 1

  with open(playlist_path, "w", encoding="utf-8") as f:
    f.write("\n".join(lines).rstrip() + "\n")
  print(
      f"[DONE] Total new AynaOTT links merged into {playlist_path}: {added_count}",
      flush=True,
  )


if __name__ == "__main__":
  catalog = scrape_catalog()

  live_items = []
  with ThreadPoolExecutor(max_workers=20) as ex:
    fmap = {ex.submit(fetch_stream_for_channel, ch): ch for ch in catalog}
    for fut in as_completed(fmap):
      try:
        res = fut.result()
        if res:
          live_items.append(res)
          print(
              f"[ALIVE] [{res['group']}] {res['name']} -> {res['url']}",
              flush=True,
          )
      except Exception:
        pass

  save_cached_catalog(catalog)
  order_map = {c["slug"]: idx for idx, c in enumerate(catalog)}
  live_items.sort(key=lambda x: order_map.get(x["slug"], 9999))

  save_ayna_m3u(live_items, AYNA_M3U_OUT)
  merge_into_playlist(live_items, PLAYLIST_PATH)
