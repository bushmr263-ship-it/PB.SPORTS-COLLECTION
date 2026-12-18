from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
import re
import subprocess
import threading
from urllib.parse import urljoin, urlparse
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

SEED_CHANNELS = [
    {
        "name": "Willow TV",
        "group": "Sports",
        "url": "https://tvsen7.aynaott.com/sdnrbyyyysdf/index.m3u8",
    },
    {
        "name": "Willow Sports 2",
        "group": "Sports",
        "url": "https://tvsen7.aynaott.com/sdruntsAFfgg/index.m3u8",
    },
    {
        "name": "Colors Bangla",
        "group": "Kolkata",
        "url": "https://tvsen5.aynaott.com/u3LkNQ7UHhFX/index.m3u8",
    },
    {
        "name": "HBO",
        "group": "Movies",
        "url": "https://tvsen7.aynaott.com/hbo/index.m3u8",
    },
    {
        "name": "HBO 2",
        "group": "Movies",
        "url": "https://tvsen7.aynaott.com/hbo2/index.m3u8",
    },
]

URL_OVERRIDES = {
    "gseriesdrama": ("G-Series Drama", "BANGLA"),
    "wpa56uk3": ("Sports Channel", "SPORTS"),
    "sportsone_all": ("Sports One", "SPORTS"),
    "wisem3u8_1": ("Wise TV", "SPORTS"),
    "beinsportssftjsfhh": ("beIN Sports", "SPORTS"),
    "z24qlsqv": ("Sports Live", "SPORTS"),
    "drtnsxursudrttnmnmftjtjk": ("Sports HD", "SPORTS"),
    "dzxhhhbsdgtuiolui": ("Live Sports", "SPORTS"),
    "tk2bndfsdfsdf": ("Live TV", "BANGLA"),
    "fbgzdfyjudjdj": ("Live TV", "BANGLA"),
    "ebbynsyhdbxcfgxfgj": ("Live TV", "BANGLA"),
    "wef2vaevlignobggyul": ("Live TV", "BANGLA"),
    "relxjlyufgulikbhbkdu": ("Live TV", "BANGLA"),
    "serrhsrhnhnmm5lsyd4t": ("Live TV", "BANGLA"),
    "y0q9efauquafgjxdfhdhh": ("Live TV", "BANGLA"),
    "tjgr1cgnhxfhxfgnfgnj": ("Live TV", "BANGLA"),
    "thikanatv": ("Thikana TV", "BANGLA"),
    "pub-iotv9banaen8yq": ("IO TV Bangla", "BANGLA"),
    "kolkatatv": ("Kolkata TV", "Kolkata"),
    "rongeentv": ("Rongeen TV", "BANGLA"),
    "index_3": ("Live Stream", "BANGLA"),
    "live-bangla": ("Bangla Live", "BANGLA"),
    "3cb2wlfz": ("Live TV", "BANGLA"),
    "master": ("India Today / Live", "NEWS"),
    "cipt1vtg8bvekeaziibd": ("Live TV", "BANGLA"),
    "5cgfpvgp": ("Live TV", "BANGLA"),
    "a2ckgqtb": ("Live TV", "BANGLA"),
    "hindimovies": ("Hindi Movies", "HINDI"),
    "cnndrhzdrhdhhbg": ("CNN", "NEWS"),
    "aje": ("Al Jazeera", "NEWS"),
    "qq3s5wr2": ("Live News", "NEWS"),
    "cp24zsdertdjuzsderjzj": ("CP24", "NEWS"),
    "bloombergtv": ("Bloomberg TV", "NEWS"),
    "abcxzdsdnews": ("ABC News", "NEWS"),
    "xdhsjujhxdjujzsrtu": ("Live News", "NEWS"),
    "skynews": ("Sky News", "NEWS"),
    "foxnewszsderh": ("Fox News", "NEWS"),
    "msnbcxfdsthsdth": ("MSNBC", "NEWS"),
    "mtv": ("MTV", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    "index_7": ("Live Feed", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    "foxbusinesszdhhdhd": ("Fox Business", "NEWS"),
    "asdfadsf": ("TNT Sport 1", "SPORTS"),
    "nflftrjxjkfykjk": ("NFL Network", "SPORTS"),
    "m2w2ur49dmeKbZnmdRzN".lower(): ("Cricket Gold", "SPORTS"),
    "abnurdu": ("ABN Urdu", "NEWS"),
    "amg00684-accuweather-accuweather-plex": ("AccuWeather", "NEWS"),
    "foxweather": ("Fox Weather", "NEWS"),
    "weatherspy": ("WeatherSpy", "NEWS"),
    "jtqkte8w": ("Live TV", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    "7mm4pwcy": ("Live TV", "ENGLISH (MOVIES & ENTERTAINMENT)"),
    "ntvuk00332211": ("NTV UK", "BANGLA"),
    "deeptotv": ("Deepto TV", "BANGLA"),
}

NAME_GROUP_FIX = {
    "somoy tv": "BANGLA",
    "atn news": "BANGLA",
    "bbc news": "NEWS",
    "aljazeera news": "NEWS",
    "usa tv": "ENGLISH (MOVIES & ENTERTAINMENT)",
    "fox 5": "NEWS",
    "talk sport": "SPORTS",
    "t sports hd": "SPORTS",
    "ptv sports": "SPORTS",
    "golf channel": "SPORTS",
    "xtrem sports": "SPORTS",
    "sports first tv": "SPORTS",
    "willow tv": "Sports",
    "willow sports 2": "Sports",
    "colors bangla": "Kolkata",
    "hbo": "Movies",
    "hbo 2": "Movies",
}

AYNA_M3U_OUT = "ayna_folder/aynaott.m3u"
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

_URL_CACHE = {}
_CACHE_LOCK = threading.Lock()
_SESSION = requests.Session()
_SESSION.headers.update(HEADERS)


def is_vod_url(url: str) -> bool:
  low = url.lower()
  return "/vod/" in low or ".mp4/" in low or "full_drama" in low


def infer_name_and_group(name: str, group: str, url: str) -> tuple[str, str]:
  clean_name = (name or "Live TV").strip()
  clean_group = (group or "BANGLA").strip()
  path_parts = [p for p in urlparse(url).path.split("/") if p]

  token = ""
  if len(path_parts) >= 2 and path_parts[-1].lower() in {
      "index.m3u8",
      "playlist.m3u8",
      "master.m3u8",
      "mono.m3u8",
  }:
    token = path_parts[-2].lower()
  elif path_parts:
    token = path_parts[-1].lower()

  if clean_name.lower() in {"tsn 1", "live tv", "channel"}:
    for key, (ov_name, ov_group) in URL_OVERRIDES.items():
      if key in url.lower() or token == key:
        clean_name, clean_group = ov_name, ov_group
        break
    else:
      if token:
        clean_name = token.replace("-", " ").replace("_", " ").title()

  mapped_group = NAME_GROUP_FIX.get(clean_name.lower())
  if mapped_group:
    clean_group = mapped_group

  return clean_name, clean_group


def check_stream_live(url: str, timeout: int = 5) -> dict:
  with _CACHE_LOCK:
    if url in _URL_CACHE:
      return _URL_CACHE[url]

  headers = {
      "User-Agent": HEADERS["User-Agent"],
      "Referer": "https://web.aynaott.com/",
      "Origin": "https://web.aynaott.com",
  }
  result = {"alive": False, "status": 0, "reason": "unknown"}
  try:
    r = _SESSION.get(
        url, headers=headers, timeout=timeout, allow_redirects=True, stream=True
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
          base = r.url
          variants = [
              line.strip()
              for line in text.splitlines()
              if line.strip() and not line.startswith("#")
          ]
          if variants:
            v_url = urljoin(base, variants[0])
            vr = _SESSION.get(
                v_url, headers=headers, timeout=timeout, stream=True
            )
            variant_ok = 200 <= vr.status_code < 400
            vr.close()
        if not variant_ok:
          result = {"alive": False, "status": status, "reason": "variant_dead"}
        else:
          result = {"alive": True, "status": status, "reason": "ok"}
  except Exception as e:
    result = {"alive": False, "status": 0, "reason": type(e).__name__}

  with _CACHE_LOCK:
    _URL_CACHE[url] = result
  return result


def normalize_m3u_text(text: str) -> str:
  text = re.sub(r"\s+(#EXTINF:)", r"\n\1", text)
  text = re.sub(r"\s+(#EXTVLCOPT:)", r"\n\1", text)
  return text


def parse_existing_m3u(m3u_path: str) -> list:
  if not os.path.exists(m3u_path):
    return []
  with open(m3u_path, "r", encoding="utf-8", errors="ignore") as f:
    raw_text = normalize_m3u_text(f.read())

  parsed = []
  cur_name = ""
  cur_group = "BANGLA"
  for raw in raw_text.splitlines():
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
      for u in urls:
        if is_vod_url(u):
          continue
        name, grp = infer_name_and_group(cur_name or "Live TV", cur_group, u)
        parsed.append({"name": name, "group": grp, "url": u})
      cur_name = ""
  return parsed


def fetch_text(url: str, timeout: int = 6) -> str:
  try:
    r = _SESSION.get(url, timeout=timeout)
    return r.text if r.status_code == 200 else ""
  except Exception:
    return ""


def discover_from_pages() -> list:
  stream_rx = re.compile(
      r'https?://[^\s"\'<>\\]+\.(?:m3u8|mpd)(?:\?[^\s"\'<>\\]*)?',
      re.IGNORECASE,
  )
  discovered = []
  seen = set()

  for page_url in AYNA_PAGES:
    html = fetch_text(page_url, timeout=6)
    if not html:
      continue
    page_m = re.search(r"/live-tvs/([a-zA-Z0-9_-]+)", page_url)
    slug = page_m.group(1).lower() if page_m else "live-tv"
    default_name = slug.replace("-", " ").title()
    soup = BeautifulSoup(html, "html.parser")
    for a in soup.find_all("a", href=True):
      m = re.search(r"/live-tvs/([a-zA-Z0-9_-]+)", a["href"])
      if m:
        s = m.group(1).lower()
        lbl = re.sub(r"\s+", " ", a.get_text(" ", strip=True)).strip()
        discovered.append({
            "name": lbl or s.replace("-", " ").title(),
            "group": "BANGLA",
            "url": "",
        })

    for raw_u in stream_rx.findall(html.replace("\\/", "/")):
      u = raw_u.strip()
      if not u or u in seen or is_vod_url(u):
        continue
      seen.add(u)
      name, grp = infer_name_and_group(default_name, "BANGLA", u)
      discovered.append({"name": name, "group": grp, "url": u})
  return discovered


def write_outputs(items: list, report: list):
  os.makedirs(os.path.dirname(AYNA_M3U_OUT) or ".", exist_ok=True)

  m3u_lines = ["#EXTM3U"]
  for it in items:
    m3u_lines.append(f'#EXTINF:-1 group-title="{it["group"]}",{it["name"]}')
    m3u_lines.append(it["url"])

  with open(AYNA_M3U_OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(m3u_lines).strip() + "\n")

  with open(M3U_EXPORT_JSON_PATH, "w", encoding="utf-8") as f:
    json.dump(items, f, ensure_ascii=False, indent=2)

  with open(LIVE_REPORT_PATH, "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

  print(
      f"[OUT] Wrote {os.path.abspath(AYNA_M3U_OUT)} ({len(items)} items)",
      flush=True,
  )


def print_git_status():
  try:
    out = subprocess.check_output(
        ["git", "status", "--short"], text=True
    ).strip()
    print(f"[GIT STATUS]\n{out or '(clean)'}", flush=True)
  except Exception as e:
    print(f"[GIT STATUS ERR] {e}", flush=True)


if __name__ == "__main__":
  candidates = []
  candidates.extend(SEED_CHANNELS)
  candidates.extend(parse_existing_m3u(AYNA_M3U_OUT))
  candidates.extend(discover_from_pages())

  unique_by_url = {}
  seed_urls = {it["url"].strip() for it in SEED_CHANNELS if it.get("url")}

  for item in candidates:
    u = (item.get("url") or "").strip()
    if not u or is_vod_url(u):
      continue
    name, grp = infer_name_and_group(
        item.get("name") or "Live TV", item.get("group") or "BANGLA", u
    )
    if u not in unique_by_url:
      unique_by_url[u] = {"name": name, "group": grp, "url": u}
    elif u in seed_urls:
      seed_item = next(x for x in SEED_CHANNELS if x["url"].strip() == u)
      unique_by_url[u]["name"] = seed_item["name"]
      unique_by_url[u]["group"] = seed_item["group"]

  print(f"[INFO] Checking {len(unique_by_url)} unique URLs...", flush=True)

  results_map = {}
  with ThreadPoolExecutor(max_workers=20) as ex:
    fmap = {ex.submit(check_stream_live, u): u for u in unique_by_url}
    for fut in as_completed(fmap):
      u = fmap[fut]
      results_map[u] = fut.result()

  output_items = []
  report = []

  for u, it in unique_by_url.items():
    chk = results_map.get(u, {"alive": False, "status": 0, "reason": "missing"})
    is_seed = u in seed_urls
    report.append({"name": it["name"], "url": u, "seed": is_seed, **chk})

    if chk["alive"] or is_seed:
      output_items.append({**it, "alive": chk["alive"], "status": chk["status"]})
      tag = "ALIVE" if chk["alive"] else "SEED-KEPT"
      print(
          f"[{tag}] {it['name']} ({chk['reason']} {chk['status']}) -> {u}",
          flush=True,
      )
    else:
      print(
          f"[DEAD]  {it['name']} ({chk['reason']} {chk['status']}) -> {u}",
          flush=True,
      )

  output_items.sort(
      key=lambda x: (0 if x["url"] in seed_urls else 1, x["name"].lower())
  )

  write_outputs(output_items, report)
  print_git_status()
