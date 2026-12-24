import json
import os
import re
from urllib.parse import unquote, urljoin
import requests

DEFAULT_PLAYLIST_URLS = [
    "https://s1z.live:443/playlist/qMk74z3m2n/VU7c5ESmZS/m3u",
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
    fname = re.sub(r"\.(m3u8|m3u|ts|mpd|json)$", "", fname, flags=re.IGNORECASE)
    fname = re.sub(r"[._-]+", " ", fname).strip()
    return fname or "Live Channel"


def is_stream_url(url: str) -> bool:
    u = url.strip()
    if not u.startswith(("http://", "https://")):
        return False
    low = u.lower().split("?")[0]
    if low.endswith((".m3u8", ".m3u", ".ts", ".mpd", ".mp4", ".mkv", ".aac")):
        return True
    return any(k in low for k in ("/live/", "/play/", "/stream/", "chunklist", "playlist", ".ts", ".m3u8"))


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


def parse_json_channels(data, base_url: str):
    items = []

    def walk(node, current_group="Live TV"):
        if isinstance(node, list):
            for entry in node:
                walk(entry, current_group)
            return

        if isinstance(node, dict):
            grp = str(
                node.get("group-title")
                or node.get("group")
                or node.get("category_name")
                or node.get("category")
                or current_group
                or "Live TV"
            ).strip()

            # JSON-এর ভেতর M3U স্ট্রিং থাকলে
            for m3u_key in ("m3u", "playlist", "content", "raw_m3u"):
                val = node.get(m3u_key)
                if isinstance(val, str) and ("#EXTM3U" in val or "#EXTINF:" in val):
                    items.extend(parse_m3u(val, base_url))

            # সরাসরি চ্যানেল অবজেক্ট হলে
            url_val = (
                node.get("url")
                or node.get("stream_url")
                or node.get("link")
                or node.get("m3u8")
                or node.get("ts")
                or node.get("src")
            )
            if isinstance(url_val, str) and url_val.strip():
                full = urljoin(base_url, url_val.strip())
                if is_stream_url(full):
                    name_val = str(
                        node.get("name")
                        or node.get("title")
                        or node.get("tvg-name")
                        or node.get("channel_name")
                        or name_from_url(full)
                    ).strip()
                    logo_val = str(
                        node.get("tvg-logo")
                        or node.get("logo")
                        or node.get("stream_icon")
                        or node.get("icon")
                        or ""
                    ).strip()
                    items.append({
                        "name": name_val or name_from_url(full),
                        "group": grp,
                        "logo": logo_val,
                        "url": full,
                    })

            for key in ("channels", "streams", "items", "data", "result", "results", "list"):
                if key in node:
                    walk(node[key], grp)

    walk(data)
    return items


def fetch_playlist(url: str):
    try:
        r = requests.get(url, headers=HEADERS, timeout=25, allow_redirects=True)
        r.raise_for_status()
        text = r.text.strip()
        content_type = (r.headers.get("Content-Type") or "").lower()

        # 1) M3U / M3U8 / TS লিস্ট
        if "#EXTM3U" in text or "#EXTINF:" in text:
            items = parse_m3u(text, url)
            print(f"[OK][M3U] {url} -> {len(items)} channels")
            return items

        # 2) JSON ফরম্যাট
        if "json" in content_type or text.startswith(("{", "[")):
            try:
                data = json.loads(text)
                items = parse_json_channels(data, url)
                if items:
                    print(f"[OK][JSON] {url} -> {len(items)} channels")
                    return items
            except Exception as je:
                print(f"[WARN] JSON parse failed for {url}: {je}")

        # 3) Raw TS / direct stream URL fallback
        if "mpegurl" in content_type or "mp2t" in content_type or "video/" in content_type:
            items = [{
                "name": name_from_url(url),
                "group": "Live TV",
                "logo": "",
                "url": url,
            }]
            print(f"[OK][STREAM] {url} -> 1 channel")
            return items

        print(f"[WARN] {url} did not return M3U/JSON/TS content")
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
