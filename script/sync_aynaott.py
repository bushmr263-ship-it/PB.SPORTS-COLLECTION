from concurrent.futures import ThreadPoolExecutor, as_completed
import os
import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import requests

AYNA_BASE = "https://web.aynaott.com"
AYNA_PAGES = [
    "https://web.aynaott.com/",
    "https://web.aynaott.com/live-tvs",
    "https://web.aynaott.com/home/blocks/019f0e23-752f-71ba-a0c7-ec33901e27aa",
]

PLAYLIST_PATH = "playlist.m3u"
AYNA_M3U_OUT = "ayna_folder/aynaott.m3u"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Origin": "https://web.aynaott.com",
    "Referer": "https://web.aynaott.com/",
}

# স্ক্রিনশটে দেখা সব চ্যানেলের স্লাগ + নাম + গ্রুপ ম্যাপ
KNOWN_CHANNELS = [
    # Sports
    ("willow-tv", "Willow TV", "SPORTS"),
    ("willow-sports-2", "Willow Sports 2", "SPORTS"),
    ("tsn-1", "TSN 1", "SPORTS"),
    ("tsn-2", "TSN 2", "SPORTS"),
    ("tsn-3", "TSN 3", "SPORTS"),
    ("tnt-sport-1", "TNT Sport 1", "SPORTS"),
    ("t-sports-hd", "T Sports HD", "SPORTS"),
    ("ptv-sports", "PTV Sports", "SPORTS"),
    ("sportv", "Sportv", "SPORTS"),
    ("bein-sports-1", "Bein Sports 1", "SPORTS"),
    # Bangla
    ("channel-i", "Channel I", "BANGLA"),
    ("ntv", "NTV", "BANGLA"),
    ("bangla-vision", "Bangla Vision", "BANGLA"),
    ("rtv", "RTV", "BANGLA"),
    ("atn-bangla", "ATN Bangla", "BANGLA"),
    ("etv", "ETV", "BANGLA"),
    ("maasranga-tv", "Maasranga TV", "BANGLA"),
    ("deepto-tv", "Deepto TV", "BANGLA"),
    ("ekhon-tv", "Ekhon TV", "BANGLA"),
    ("ekattor-tv", "Ekattor TV", "BANGLA"),
    ("jamuna-tv", "Jamuna TV", "BANGLA"),
    ("news-24-bd", "News 24 BD", "BANGLA"),
    ("channel-24", "Channel 24", "BANGLA"),
    ("dbc-news", "DBC News", "BANGLA"),
    ("atn-news", "ATN News", "BANGLA"),
    ("independent-tv", "Independent TV", "BANGLA"),
    ("sa-tv", "SA TV", "BANGLA"),
    ("asian-tv", "Asian TV", "BANGLA"),
    ("gtv", "Gazi TV", "BANGLA"),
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
    ("btv-world", "BTV World", "BANGLA"),
    ("btv-ctg", "BTV CTG", "BANGLA"),
    ("btv-news", "BTV News", "BANGLA"),
    # Indian Bangla
    ("star-news", "Star News", "INDIAN BANGLA"),
    ("thikana", "Thikana", "INDIAN BANGLA"),
    ("sangeet-bangla", "Sangeet Bangla", "INDIAN BANGLA"),
    ("khushboo", "Khushboo", "INDIAN BANGLA"),
    ("republic-bangla", "Republic Bangla", "INDIAN BANGLA"),
    ("tv9-bangla", "TV9 Bangla", "INDIAN BANGLA"),
    ("zee-24-ghanta", "Zee 24 Ghanta", "INDIAN BANGLA"),
    ("assam-talks", "ASSAM TALKS", "INDIAN BANGLA"),
    ("rplus", "RPLUS", "INDIAN BANGLA"),
    ("news-time-bangla", "NEWS TIME BANGLA", "INDIAN BANGLA"),
    ("enterr10-bangla", "Enterr10 Bangla", "INDIAN BANGLA"),
    # Hindi & Entertainment
    ("network-10", "Network 10", "HINDI"),
    ("republic-tv-bharat", "Republic TV Bharat", "HINDI"),
    ("hindi-khabar", "Hindi Khabar", "HINDI"),
    ("india-today", "India Today", "HINDI"),
    ("anb-news", "ANB News", "HINDI"),
    ("9x-tashan", "9X Tashan", "HINDI"),
    ("9x-jalwa", "9x Jalwa", "HINDI"),
    ("music-india", "Music India", "HINDI"),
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
    ("and-pictures", "& Pictures", "HINDI"),
    ("b4u-kadak", "B4U Kadak", "HINDI"),
    ("dabangg", "Dabangg", "HINDI"),
    ("zoom-tv", "Zoom TV", "HINDI"),
    ("taaza-tv", "Taaza TV", "HINDI"),
    ("dhinchak", "Dhinchak", "HINDI"),
    ("hindi-movie-classic-24", "Hindi Movie Classic 24", "HINDI"),
    ("b4u-hitz", "B4U Hitz", "HINDI"),
    ("geo-ent", "Geo ENT", "HINDI"),
    ("and-tv", "And tv", "HINDI"),
    ("manoranjan-movies", "Manoranjan Movies", "HINDI"),
    ("manoranjan-tv", "Manoranjan TV", "HINDI"),
    # International / News / Movies
    ("hbo", "HBO", "ENGLISH (MOVIES & ENTERTAINMENT)"),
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
    "willow tv": ["willow tv", "willow", "willow hd"],
    "willow sports 2": ["willow sports 2", "willow 2"],
    "tsn 1": ["tsn 1", "tsn1"],
    "tsn 2": ["tsn 2", "tsn2"],
    "tsn 3": ["tsn 3", "tsn3"],
    "tnt sport 1": ["tnt sport 1", "tnt sports 1"],
    "t sports": ["t sports", "t sports hd", "tsports"],
    "ptv sports": ["ptv sports", "ptvsports"],
    "bein sports 1": ["bein sports 1", "bein 1"],
    "channel i": ["channel i", "channel-i"],
    "ntv": ["ntv"],
    "bangla vision": ["bangla vision", "banglavision"],
    "rtv": ["rtv"],
    "atn bangla": ["atn bangla", "atnbangla"],
    "ekushey tv": ["etv", "ekushey tv"],
    "maasranga tv": ["maasranga tv", "maasranga"],
    "deepto tv": ["deepto tv", "deepto"],
    "ekhon tv": ["ekhon tv", "ekhon"],
    "ekattor tv": ["ekattor tv", "ekattor"],
    "jamuna tv": ["jamuna tv", "jamuna"],
    "news 24": ["news 24", "news 24 bd", "news24"],
    "channel 24": ["channel 24", "channel24"],
    "dbc news": ["dbc news", "dbc"],
    "atn news": ["atn news", "atnnews"],
    "independent tv": ["independent tv", "independent"],
    "satv": ["sa tv", "satv", "sa-tv"],
    "asian tv": ["asian tv", "asiantv"],
    "gtv": ["gtv", "gazi tv"],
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
    "btv world": ["btv world"],
    "btv ctg": ["btv ctg", "btv chattogram"],
    "btv news": ["btv news"],
    "sangeet bangla": ["sangeet bangla"],
    "republic bangla": ["republic bangla"],
    "tv9 bangla": ["tv9 bangla"],
    "zee 24 ghanta": ["zee 24 ghanta"],
    "enterr10 bangla": ["enterr10 bangla"],
    "hbo": ["hbo"],
    "bbc news": ["bbc news", "bbc world news"],
    "dw news": ["dw news", "dw"],
    "cnn": ["cnn"],
    "al jazeera": ["aljazeera news", "al jazeera"],
    "fox news": ["fox news"],
    "sky news": ["sky news"],
}


def normalize_name(name: str) -> str:
  s = (name or "").lower()
  s = re.sub(r"\[[^\]]*\]|\([^)]*\)", " ", s)
  s = re.sub(r"\b(hd|fhd|sd|4k|live|stream|official|tv|channel)\b", " ", s)
  s = re.sub(r"[^a-z0-9]+", " ", s).strip()
  return re.sub(r"\s+", " ", s)


def fetch_text(url: str) -> str:
  try:
    r = requests.get(url, headers=HEADERS, timeout=15)
    r.raise_for_status()
    return r.text or ""
  except Exception:
    return ""


def is_alive_stream(url: str) -> bool:
  try:
    r = requests.get(url, headers=HEADERS, timeout=10, stream=True)
    if r.status_code < 200 or r.status_code >= 400:
      r.close()
      return False
    chunk = b""
    for part in r.iter_content(chunk_size=2048):
      if part:
        chunk += part
      if len(chunk) >= 2048:
        break
    r.close()
    txt = chunk.decode("utf-8", errors="ignore")
    return (
        ("#EXTM3U" in txt)
        or ("#EXTINF" in txt)
        or ("#EXT-X-STREAM-INF" in txt)
        or ("<MPD" in txt)
    )
  except Exception:
    return False


def guess_group(name: str, slug: str) -> str:
  low = f"{name} {slug}".lower()
  if any(k in low for k in ["sport", "willow", "tsn", "ptv", "bein", "tnt"]):
    return "SPORTS"
  if any(k in low for k in ["bangla", "ghanta", "sangeet", "khushboo", "thikana", "rplus", "assam", "enterr10"]):
    if any(k in low for k in ["atn bangla", "bangla vision", "bangla tv"]):
      return "BANGLA"
    return "INDIAN BANGLA"
  if any(k in low for k in ["ntv", "rtv", "etv", "maasranga", "deepto", "ekhon", "ekattor", "jamuna", "news 24", "channel 24", "dbc", "independent", "sa tv", "asian tv", "gazi", "channel 9", "desh", "boishakhi", "mohona", "nexus", "bijoy", "global tv", "my tv", "ananda", "btv", "channel i"]):
    return "BANGLA"
  if any(k in low for k in ["hindi", "goldmines", "dangal", "shemaroo", "dhamaal", "b4u", "dabangg", "zoom", "manoranjan", "pictures", "and tv", "bharat", "india", "tashan", "jalwa", "taaza", "dhinchak"]):
    return "HINDI"
  return "ENGLISH (MOVIES & ENTERTAINMENT)"


def scrape_catalog() -> list:
  catalog = []
  seen_slugs = set()

  for slug, name, grp in KNOWN_CHANNELS:
    seen_slugs.add(slug)
    catalog.append({"slug": slug, "name": name, "group": grp})

  for page_url in AYNA_PAGES:
    html = fetch_text(page_url)
    if not html:
      continue
    soup = BeautifulSoup(html, "html.parser")
    for a in soup.find_all("a", href=True):
      href = a["href"].strip()
      m = re.search(r"/live-tvs/([a-zA-Z0-9_-]+)", href)
      if not m:
        continue
      slug = m.group(1).lower()
      if slug in seen_slugs:
        continue
      seen_slugs.add(slug)
      label = re.sub(r"\s+", " ", a.get_text(" ", strip=True)).strip()
      if not label:
        label = slug.replace("-", " ").title()
      catalog.append({
          "slug": slug,
          "name": label,
          "group": guess_group(label, slug),
      })

  return catalog


def fetch_stream_for_channel(ch: dict):
  page_url = f"{AYNA_BASE}/live-tvs/{ch['slug']}"
  html = fetch_text(page_url)
  if not html:
    return None

  blobs = [html]
  for src in re.findall(r'<script[^>]+src=["\']([^"\']+)["\']', html, re.IGNORECASE):
    full_js = urljoin(page_url, src)
    if "aynaott" in full_js or src.startswith("/"):
      js_txt = fetch_text(full_js)
      if js_txt:
        blobs.append(js_txt)

  stream_rx = re.compile(
      r'https?://[^\s"\'<>\\]+\.(?:m3u8|mpd)(?:\?[^\s"\'<>\\]*)?',
      re.IGNORECASE,
  )
  for blob in blobs:
    for raw_u in stream_rx.findall(blob.replace("\\/", "/")):
      u = raw_u.strip()
      if is_alive_stream(u):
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
  print(f"[OK] Saved {len(items)} live channel(s) to {out_path}")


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
    print(f"[WARN] {playlist_path} not found; skipping merge.")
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
          print(f"[MERGED] {ch_name}: +{len(new_for_ch)} link(s)")
        i = j + 1
        continue
    i += 1

  with open(playlist_path, "w", encoding="utf-8") as f:
    f.write("\n".join(lines).rstrip() + "\n")
  print(f"[DONE] Total new AynaOTT links merged into {playlist_path}: {added_count}")


if __name__ == "__main__":
  catalog = scrape_catalog()
  print(f"[INFO] Total catalog channels discovered: {len(catalog)}")

  live_items = []
  with ThreadPoolExecutor(max_workers=12) as ex:
    fmap = {ex.submit(fetch_stream_for_channel, ch): ch for ch in catalog}
    for fut in as_completed(fmap):
      try:
        res = fut.result()
        if res:
          live_items.append(res)
          print(f"[ALIVE] [{res['group']}] {res['name']} -> {res['url']}")
      except Exception:
        pass

  order_map = {c["slug"]: idx for idx, c in enumerate(catalog)}
  live_items.sort(key=lambda x: order_map.get(x["slug"], 9999))

  save_ayna_m3u(live_items, AYNA_M3U_OUT)
  merge_into_playlist(live_items, PLAYLIST_PATH)
