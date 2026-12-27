import json
import os
import re
from urllib.parse import quote, urljoin
import requests
from bs4 import BeautifulSoup

OUTPUT_DIR = "bioscope_folder"
M3U_FILE = os.path.join(OUTPUT_DIR, "bioscope.m3u")
JSON_FILE = os.path.join(OUTPUT_DIR, "bioscope.json")

# আপনার Cloudflare Worker URL (খালি রাখলে raw stream_url বসবে)
WORKER_BASE = ""  # উদাহরণ: "https://shawon-proxy.boddj24.workers.dev/?url="

DEFAULT_REFERER = "https://bioscopeplus.com/"
DEFAULT_ORIGIN = "https://bioscopeplus.com"
DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

CHANNELS = [
    {
        "name": "SRK TV",
        "group": "Entertainment",
        "url": "https://bioscopeplus.com/live-tvs/srk-tv",
        "referer": DEFAULT_REFERER,
        "origin": DEFAULT_ORIGIN,
    },
    {
        "name": "Deepto TV Live",
        "group": "Bangla",
        "url": "https://bioscopeplus.com/live-tvs/deepto-tv-live",
        "referer": DEFAULT_REFERER,
        "origin": DEFAULT_ORIGIN,
    },
    {
        "name": "Channel I Live TV",
        "group": "Bangla",
        "url": "https://bioscopeplus.com/live-tvs/channel-i-live-tv",
        "referer": DEFAULT_REFERER,
        "origin": DEFAULT_ORIGIN,
    },
    {
        "name": "Movie Bangla TV",
        "group": "Movies",
        "url": "https://bioscopeplus.com/live-tvs/movie-bangla-tv",
        "referer": DEFAULT_REFERER,
        "origin": DEFAULT_ORIGIN,
    },
]

M3U8_RE = re.compile(r'https?://[^\s"\'<>\\]+\.m3u8(?:\?[^\s"\'<>\\]*)?', re.IGNORECASE)


def encode_stream_url(raw_url: str) -> str:
    clean = (raw_url or "").replace("\\/", "/").strip()
    return quote(clean, safe=":/?&=%#")


def build_proxy_url(stream_url: str, referer: str) -> str:
    encoded = encode_stream_url(stream_url)
    if not WORKER_BASE:
        return encoded
    sep = "&" if "?" in WORKER_BASE else "?"
    return f"{WORKER_BASE}{quote(encoded, safe='')}{sep}ref={quote(referer, safe='')}"


def run():
    session = requests.Session()
    results = []

    for ch in CHANNELS:
        referer = ch.get("referer", DEFAULT_REFERER)
        origin = ch.get("origin", DEFAULT_ORIGIN)
        headers = {
            "User-Agent": DEFAULT_UA,
            "Referer": referer,
            "Origin": origin,
        }

        stream_url = ""
        try:
            r = session.get(ch["url"], headers=headers, timeout=20)
            if r.ok:
                raw_html = r.text.replace("\\/", "/")
                matches = M3U8_RE.findall(raw_html)
                if matches:
                    stream_url = urljoin(ch["url"], matches[0])
                else:
                    soup = BeautifulSoup(r.text, "html.parser")
                    next_data = soup.find("script", id="__NEXT_DATA__")
                    if next_data and next_data.string:
                        m = M3U8_RE.findall(next_data.string.replace("\\/", "/"))
                        if m:
                            stream_url = urljoin(ch["url"], m[0])
        except Exception as e:
            print(f"Skipped {ch['name']}: {e}")

        encoded_url = encode_stream_url(stream_url) if stream_url else ""
        proxy_url = build_proxy_url(stream_url, referer) if stream_url else ""

        results.append({
            "name": ch["name"],
            "group": ch["group"],
            "page_url": ch["url"],
            "stream_url": encoded_url,
            "proxy_url": proxy_url,
            "referer": referer,
            "origin": origin,
            "user_agent": DEFAULT_UA,
        })

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(JSON_FILE, "w", encoding="utf-8") as jf:
        json.dump(results, jf, indent=2, ensure_ascii=False)

    playable = [x for x in results if x["stream_url"]]
    print(f"Bioscope check | Total: {len(results)} | Direct .m3u8 found: {len(playable)}")

    if not playable:
        print("No direct .m3u8 in HTML; keeping existing M3U untouched.")
        return

    lines = ["#EXTM3U"]
    for item in playable:
        ref = item["referer"]
        orig = item["origin"]
        ua = item["user_agent"]
        play_link = item["proxy_url"] or item["stream_url"]

        lines.append(
            f'#EXTINF:-1 group-title="{item["group"]}" '
            f'http-referrer="{ref}" http-origin="{orig}" http-user-agent="{ua}",{item["name"]}'
        )
        lines.append(f"#EXTVLCOPT:http-referrer={ref}")
        lines.append(f"#EXTVLCOPT:http-origin={orig}")
        lines.append(f"#EXTVLCOPT:http-user-agent={ua}")
        lines.append(play_link)

    with open(M3U_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    run()
