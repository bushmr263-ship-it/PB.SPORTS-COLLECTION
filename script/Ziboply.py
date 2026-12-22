import os
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin, unquote
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://sadid.ziboplay.info/server/"
OUTPUT_FILE = "ziboplay_folder/ziboplay_all.m3u"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Referer": BASE_URL,
}

COMMON_PLAYLISTS = [
    "playlist.m3u",
    "playlist.m3u8",
    "index.m3u",
    "index.m3u8",
    "tv.m3u",
    "live.m3u",
    "channels.m3u",
    "all.m3u",
    "list.m3u",
    "iptv.m3u",
]

def name_from_url(url: str) -> str:
    fname = unquote(url.split("?")[0].split("/")[-1])
    fname = re.sub(r"\.(m3u8|m3u)$", "", fname, flags=re.IGNORECASE)
    fname = re.sub(r"[._-]+", " ", fname).strip()
    return fname or "Live Channel"

def parse_m3u(text: str, base_url: str):
    found = []
    current_name = ""
    current_logo = ""
    current_group = "Live TV"
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#EXTINF:"):
            logo_m = re.search(r'tvg-logo="([^"]*)"', line, re.I)
            grp_m = re.search(r'group-title="([^"]*)"', line, re.I)
            name_m = re.search(r",(.+)$", line)
            current_logo = logo_m.group(1).strip() if logo_m else ""
            current_group = grp_m.group(1).strip() if grp_m else "Live TV"
            current_name = name_m.group(1).strip() if name_m else ""
        elif not line.startswith("#"):
            full_url = urljoin(base_url, line)
            if ".m3u8" in full_url.lower() or ".m3u" in full_url.lower():
                found.append({
                    "name": current_name or name_from_url(full_url),
                    "group": current_group,
                    "logo": current_logo,
                    "url": full_url,
                })
            current_name, current_logo, current_group = "", "", "Live TV"
    return found

def fetch_from_directory(url: str):
    channels = []
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        if not r.ok:
            print(f"[Directory] Status {r.status_code}: {url}")
            return channels

        text = r.text
        # ১. যদি সরাসরি HTML ডিরেক্টরি লিস্টিং হয়
        soup = BeautifulSoup(text, "html.parser")
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if href.startswith(("?", "#")) or href == "../":
                continue
            full_url = urljoin(url, href)
            if re.search(r"\.(m3u8|m3u)(\?.*)?$", full_url, re.I):
                label = a.get_text(" ", strip=True)
                channels.append({
                    "name": label if label and not label.endswith(".m3u8") else name_from_url(full_url),
                    "group": "Live TV",
                    "logo": "",
                    "url": full_url,
                })

        # ২. যদি টেক্সট/JS-এর ভেতর লিংক লুকানো থাকে
        for m in re.findall(r'https?://[^\s"\'<>\\]+\.(?:m3u8|m3u)(?:\?[^\s"\'<>\\]*)?', text, re.I):
            clean = m.replace("\\/", "/")
            channels.append({
                "name": name_from_url(clean),
                "group": "Live TV",
                "logo": "",
                "url": clean,
            })
    except Exception as e:
        print(f"[Error] {url}: {e}")
    return channels

def check_common_playlists():
    found = []
    def _try(fname):
        u = urljoin(BASE_URL, fname)
        try:
            r = requests.get(u, headers=HEADERS, timeout=10)
            if r.ok and ("#EXTINF:" in r.text or "#EXTM3U" in r.text):
                print(f"[Found Playlist] {u}")
                return parse_m3u(r.text, u)
        except Exception:
            pass
        return []

    with ThreadPoolExecutor(max_workers=8) as pool:
        for res in pool.map(_try, COMMON_PLAYLISTS):
            found.extend(res)
    return found

def main():
    all_channels = []
    seen = set()

    print("1) Scanning directory listing...")
    for ch in fetch_from_directory(BASE_URL):
        if ch["url"] not in seen:
            seen.add(ch["url"])
            all_channels.append(ch)

    print("2) Checking common M3U playlist files...")
    for ch in check_common_playlists():
        if ch["url"] not in seen:
            seen.add(ch["url"])
            all_channels.append(ch)

    # সেভ করা
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    lines = ["#EXTM3U"]
    for ch in all_channels:
        lines.append(f'#EXTINF:-1 tvg-logo="{ch["logo"]}" group-title="{ch["group"]}",{ch["name"]}')
        lines.append(ch["url"])

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"\nDone! Total M3U/M3U8 links saved: {len(all_channels)}")
    print(f"File: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
