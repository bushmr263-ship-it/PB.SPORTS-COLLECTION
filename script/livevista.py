import json
import os
import re
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

OUTPUT_DIR = "livevista_folder"
M3U_FILE = os.path.join(OUTPUT_DIR, "livevista.m3u")
JSON_FILE = os.path.join(OUTPUT_DIR, "livevista.json")

BASE_URL = "https://sourovstore.tech/"
SEED_URLS = [
    "https://sourovstore.tech/",
    "https://sourovstore.tech/watch/cc-star-gold",
    "https://sourovstore.tech/watch/cc-star-movies-select",
    "https://sourovstore.tech/watch/tsports-hd",
    "https://sourovstore.tech/watch/cc-gtv",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Referer": BASE_URL,
    "Accept": "application/json,text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

M3U8_RE = re.compile(r'https?://[^\s"\'<>\\]+\.m3u8(?:\?[^\s"\'<>\\]*)?', re.IGNORECASE)
WATCH_PATH_RE = re.compile(r'(/watch/[a-zA-Z0-9._-]+)')


def clean_url(u: str) -> str:
    return (u or "").replace("\\/", "/").strip()


def slug_to_name(slug: str) -> str:
    s = slug.strip("/").split("/")[-1]
    s = re.sub(r"^(?:cc|live)-", "", s, flags=re.IGNORECASE)
    return re.sub(r"[-_]+", " ", s).strip().title()


def guess_group(name: str) -> str:
    n = name.lower()
    if any(k in n for k in ("sport", "cricket", "ten", "euro", "tsports", "gtv")):
        return "Sports"
    if any(k in n for k in ("somoy", "jamuna", "24", "ekattor", "news", "bbc", "cnn", "aljazeera")):
        return "News"
    if any(k in n for k in ("movie", "cinema", "max", "pix", "pictures")):
        return "Movies"
    return "General"


def collect_watch_pages(session: requests.Session):
    pages = set(SEED_URLS)
    for url in list(SEED_URLS):
        try:
            r = session.get(url, headers=HEADERS, timeout=20)
            if not r.ok:
                continue
            soup = BeautifulSoup(r.text, "html.parser")
            for a in soup.find_all("a", href=True):
                href = a["href"].strip()
                if "/watch/" in href:
                    pages.add(urljoin(BASE_URL, href))
            for m in WATCH_PATH_RE.findall(r.text):
                pages.add(urljoin(BASE_URL, m))
        except Exception as e:
            print(f"Seed skipped ({url}): {e}")
    return sorted(pages)


def extract_streams_from_html(html: str, page_url: str):
    streams = set()
    for m in M3U8_RE.findall(html):
        u = clean_url(m)
        if ".m3u8" in u.lower():
            streams.add(u)

    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.find_all(["source", "video", "iframe"]):
        for attr in ("src", "data-src"):
            val = clean_url(tag.get(attr) or "")
            if ".m3u8" in val.lower():
                streams.add(urljoin(page_url, val))

    next_data = soup.find("script", id="__NEXT_DATA__")
    if next_data and next_data.string:
        for m in M3U8_RE.findall(next_data.string):
            streams.add(clean_url(m))

    return sorted(streams)


def run_scraper():
    session = requests.Session()
    watch_pages = collect_watch_pages(session)

    entries = []
    seen = set()

    for page_url in watch_pages:
        try:
            r = session.get(page_url, headers=HEADERS, timeout=20)
            if not r.ok:
                continue
            streams = extract_streams_from_html(r.text, page_url)
            ch_name = slug_to_name(page_url) or "LiveVista Channel"
            group = guess_group(ch_name)

            for s_url in streams:
                if s_url in seen:
                    continue
                seen.add(s_url)
                entries.append({
                    "name": ch_name,
                    "group": group,
                    "logo": "",
                    "url": s_url,
                })
        except Exception as e:
            print(f"Page skipped ({page_url}): {e}")

    print(f"LiveVista Check | Pages: {len(watch_pages)} | Streams: {len(entries)}")

    if not entries:
        print("No streams found; keeping existing M3U/JSON files untouched.")
        return

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    lines = ["#EXTM3U"]
    for item in entries:
        lines.append(f'#EXTINF:-1 tvg-logo="{item["logo"]}" group-title="{item["group"]}",{item["name"]}')
        lines.append(item["url"])

    with open(M3U_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    with open(JSON_FILE, "w", encoding="utf-8") as jf:
        json.dump(entries, jf, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    run_scraper()
