import os
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, unquote
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://sadid.ziboplay.info/server/"
SEED_URL = "https://sadid.ziboplay.info/server/A.SPORTS.HD.m3u8"
OUTPUT_FILE = "ziboplay_folder/ziboplay_all.m3u"

# বিভিন্ন ক্লায়েন্ট/হেডার প্রোফাইল দিয়ে চেষ্টা
PROFILES = [
    {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Referer": "https://sadid.ziboplay.info/",
        "Origin": "https://sadid.ziboplay.info",
    },
    {
        "User-Agent": "VLC/3.0.20 LibVLC/3.0.20",
        "Referer": BASE_URL,
    },
    {
        "User-Agent": "IPTVSmartersPro",
    },
]

# সম্ভাব্য প্লেলিস্ট পাথ ও সাব-ফোল্ডার
CANDIDATE_PATHS = [
    "",
    "playlist.m3u", "playlist.m3u8", "index.m3u", "index.m3u8",
    "channels.m3u", "channels.m3u8", "all.m3u", "all.m3u8",
    "tv.m3u", "tv.m3u8", "live.m3u", "live.m3u8", "iptv.m3u",
    "m3u/", "streams/", "hls/", "channels/", "list/",
    "get.php", "playlist.php", "api.php", "channels.json", "list.json",
]

KNOWN_CHANNELS = [
    ("A Sports HD", "Sports", SEED_URL),
]

def name_from_url(url: str) -> str:
    fname = unquote(url.split("?")[0].split("/")[-1])
    fname = re.sub(r"\.(m3u8|m3u)$", "", fname, flags=re.I)
    fname = re.sub(r"[._-]+", " ", fname).strip()
    return fname or "Live Channel"

def fetch_with_profiles(url: str):
    for headers in PROFILES:
        try:
            r = requests.get(url, headers=headers, timeout=12, allow_redirects=True)
            if r.status_code in (200, 206) and r.text.strip():
                return r.status_code, r.text
        except Exception:
            continue
    return None, ""

def parse_m3u(text: str, base_url: str):
    items = []
    name, group, logo = "", "Live TV", ""
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#EXTINF:"):
            logo_m = re.search(r'tvg-logo="([^"]*)"', line, re.I)
            grp_m = re.search(r'group-title="([^"]*)"', line, re.I)
            name_m = re.search(r",(.+)$", line)
            logo = logo_m.group(1).strip() if logo_m else ""
            group = grp_m.group(1).strip() if grp_m else "Live TV"
            name = name_m.group(1).strip() if name_m else ""
        elif not line.startswith("#"):
            full = urljoin(base_url, line)
            if ".m3u8" in full.lower() or ".m3u" in full.lower():
                items.append({
                    "name": name or name_from_url(full),
                    "group": group,
                    "logo": logo,
                    "url": full,
                })
            name, group, logo = "", "Live TV", ""
    return items

def extract_links_from_text(text: str, base_url: str):
    found = []
    if "#EXTM3U" in text or "#EXTINF:" in text:
        found.extend(parse_m3u(text, base_url))

    soup = BeautifulSoup(text, "html.parser")
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href in ("../", "./") or href.startswith(("?", "#")):
            continue
        full = urljoin(base_url, href)
        if re.search(r"\.(m3u8|m3u)(\?.*)?$", full, re.I):
            found.append({
                "name": name_from_url(full),
                "group": "Live TV",
                "logo": "",
                "url": full,
            })

    for m in re.findall(r'https?://[^\s"\'<>\\]+\.(?:m3u8|m3u)(?:\?[^\s"\'<>\\]*)?', text, re.I):
        clean = m.replace("\\/", "/")
        found.append({
            "name": name_from_url(clean),
            "group": "Live TV",
            "logo": "",
            "url": clean,
        })
    return found

def scan_path(path: str):
    url = urljoin(BASE_URL, path)
    status, text = fetch_with_profiles(url)
    if not status:
        return path, None, []
    links = extract_links_from_text(text, url)
    return path, status, links

def main():
    all_items = []
    seen = set()

    with ThreadPoolExecutor(max_workers=8) as pool:
        for path, status, links in pool.map(scan_path, CANDIDATE_PATHS):
            if status is not None:
                print(f"[{status}] {path or '/'} -> {len(links)} links")
            for ch in links:
                if ch["url"] not in seen:
                    seen.add(ch["url"])
                    all_items.append(ch)

    # অন্তত জানা/সিডেড লিংকগুলো যেন খালি না থাকে
    for name, group, url in KNOWN_CHANNELS:
        status, _ = fetch_with_profiles(url)
        if status == 200 and url not in seen:
            seen.add(url)
            all_items.append({"name": name, "group": group, "logo": "", "url": url})

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    lines = ["#EXTM3U"]
    for ch in all_items:
        lines.append(f'#EXTINF:-1 tvg-logo="{ch["logo"]}" group-title="{ch["group"]}",{ch["name"]}')
        lines.append(ch["url"])

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"Done! Saved {len(all_items)} links to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
