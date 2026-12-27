import json
import os
import re
import requests
from bs4 import BeautifulSoup

OUTPUT_DIR = "bioscope_folder"
M3U_FILE = os.path.join(OUTPUT_DIR, "bioscope.m3u")
JSON_FILE = os.path.join(OUTPUT_DIR, "bioscope.json")

CHANNELS = [
    {"name": "SRK TV", "group": "Entertainment", "url": "https://bioscopeplus.com/live-tvs/srk-tv"},
    {"name": "Deepto TV Live", "group": "Bangla", "url": "https://bioscopeplus.com/live-tvs/deepto-tv-live"},
    {"name": "Channel I Live TV", "group": "Bangla", "url": "https://bioscopeplus.com/live-tvs/channel-i-live-tv"},
    {"name": "Movie Bangla TV", "group": "Movies", "url": "https://bioscopeplus.com/live-tvs/movie-bangla-tv"},
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Referer": "https://bioscopeplus.com/",
}

M3U8_RE = re.compile(r'https?://[^\s"\'<>\\]+\.m3u8(?:\?[^\s"\'<>\\]*)?', re.IGNORECASE)


def run():
    session = requests.Session()
    results = []

    for ch in CHANNELS:
        stream_url = ""
        try:
            r = session.get(ch["url"], headers=HEADERS, timeout=20)
            if r.ok:
                matches = M3U8_RE.findall(r.text.replace("\\/", "/"))
                if matches:
                    stream_url = matches[0]
                else:
                    soup = BeautifulSoup(r.text, "html.parser")
                    next_data = soup.find("script", id="__NEXT_DATA__")
                    if next_data and next_data.string:
                        m = M3U8_RE.findall(next_data.string.replace("\\/", "/"))
                        if m:
                            stream_url = m[0]
        except Exception as e:
            print(f"Skipped {ch['name']}: {e}")

        results.append({
            "name": ch["name"],
            "group": ch["group"],
            "page_url": ch["url"],
            "stream_url": stream_url,
        })

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(JSON_FILE, "w", encoding="utf-8") as jf:
        json.dump(results, jf, indent=2, ensure_ascii=False)

    playable = [x for x in results if x["stream_url"]]
    print(f"Bioscope check | Total: {len(results)} | Direct .m3u8 found: {len(playable)}")

    if not playable:
        print("No direct .m3u8 in HTML; save page_url for web/iframe fallback.")
        return

    lines = ["#EXTM3U"]
    for item in playable:
        lines.append(f'#EXTINF:-1 group-title="{item["group"]}",{item["name"]}')
        lines.append(item["stream_url"])

    with open(M3U_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    run()
