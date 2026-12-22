import json
import os
import re
from urllib.parse import unquote, urljoin
import requests

DEFAULT_PLAYLIST_URLS = [
    "https://persailh.top/bypass/ziboplaylist.m3u",
]

SOURCES_FILE = "script/ziboplay_sources.json"
OUTPUT_FILE = "ziboplay_folder/ziboplay_all.m3u"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
}


def load_playlist_urls() -> list[str]:
    urls: list[str] = []

    env_urls = os.getenv("ZIBOPLAY_PLAYLIST_URLS", "")
    for part in re.split(r"[\n,]+", env_urls):
        u = part.strip()
        if u and u not in urls:
            urls.append(u)

    if os.path.exists(SOURCES_FILE):
        try:
            with open(SOURCES_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            file_urls = data.get("playlist_urls", []) if isinstance(data, dict) else data
            for u in file_urls:
                u = str(u).strip()
                if u and u not in urls:
                    urls.append(u)
        except Exception as e:
            print(f"[WARN] Could not read {SOURCES_FILE}: {e}")

    for u in DEFAULT_PLAYLIST_URLS:
        if u not in urls:
            urls.append(u)

    return urls


def name_from_url(url: str) -> str:
    fname = unquote(url.split("?")[0].split("/")[-1])
    fname = re.sub(r"\.(m3u8|m3u)$", "", fname, flags=re.IGNORECASE)
    fname = re.sub(r"[._-]+", " ", fname).strip()
    return fname or "Live Channel"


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
            if full.startswith(("http://", "https://")):
                items.append({
                    "name": name or name_from_url(full),
                    "group": group,
                    "logo": logo,
                    "url": full,
                })
            name, group, logo = "", "Live TV", ""
    return items


def fetch_playlist(url: str):
    try:
        r = requests.get(url, headers=HEADERS, timeout=20, allow_redirects=True)
        r.raise_for_status()
        text = r.text.strip()
        if "#EXTM3U" in text or "#EXTINF:" in text:
            items = parse_m3u(text, url)
            print(f"[OK] {url} -> {len(items)} channels")
            return items
        print(f"[WARN] {url} did not return M3U content")
    except Exception as e:
        print(f"[ERR] {url}: {e}")
    return []


def main():
    playlist_urls = load_playlist_urls()
    all_items = []
    seen_urls = set()

    for url in playlist_urls:
        for ch in fetch_playlist(url):
            if ch["url"] not in seen_urls:
                seen_urls.add(ch["url"])
                all_items.append(ch)

    if not all_items:
        print("[FAIL] No channels fetched from any source. Keeping existing file untouched.")
        raise SystemExit(1)

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    lines = ["#EXTM3U"]
    for ch in all_items:
        lines.append(f'#EXTINF:-1 tvg-logo="{ch["logo"]}" group-title="{ch["group"]}",{ch["name"]}')
        lines.append(ch["url"])

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"Done! Saved {len(all_items)} channels to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
