import json
import os
import re
from urllib.parse import quote, unquote, urljoin
import requests

PLAYLIST_URL = "https://s1z.live:443/playlist/qMk74z3m2n/VU7c5ESmZS/m3u"
OUTPUT_FILE = "ziboplay_folder/ziboplay_all.m3u"

# ঐচ্ছিক: proxy লাগলে GitHub Actions env-এ দিন
PROXY_URL = os.getenv("ZIBOPLAY_PROXY_URL", "").strip()
ALLOW_EMPTY_EXIT_ZERO = os.getenv("ALLOW_EMPTY_EXIT_ZERO", "1").strip() == "1"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "*/*",
}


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

            for m3u_key in ("m3u", "playlist", "content", "raw_m3u"):
                val = node.get(m3u_key)
                if isinstance(val, str) and ("#EXTM3U" in val or "#EXTINF:" in val):
                    items.extend(parse_m3u(val, base_url))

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


def extract_raw_stream_links(text: str, base_url: str):
    found = re.findall(r'https?://[^\s"\'<>]+', text)
    items = []
    for raw_url in found:
        full = urljoin(base_url, raw_url.strip())
        if is_stream_url(full):
            items.append({
                "name": name_from_url(full),
                "group": "Extracted",
                "logo": "",
                "url": full,
            })
    return items


def fetch_playlist(url: str):
    try:
        if PROXY_URL:
            if PROXY_URL.endswith(("?url=", "&url=")):
                r = requests.get(PROXY_URL + quote(url, safe=""), headers=HEADERS, timeout=25, allow_redirects=True)
            else:
                proxies = {"http": PROXY_URL, "https": PROXY_URL}
                r = requests.get(url, headers=HEADERS, proxies=proxies, timeout=25, allow_redirects=True)
        else:
            r = requests.get(url, headers=HEADERS, timeout=25, allow_redirects=True)

        r.raise_for_status()
        text = r.text.strip()
        content_type = (r.headers.get("Content-Type") or "").lower()

        if "#EXTM3U" in text or "#EXTINF:" in text:
            items = parse_m3u(text, url)
            print(f"[OK][M3U] {url} -> {len(items)} channels")
            return items

        if "json" in content_type or text.startswith(("{", "[")):
            data = json.loads(text)
            items = parse_json_channels(data, url)
            if items:
                print(f"[OK][JSON] {url} -> {len(items)} channels")
                return items

        if "mpegurl" in content_type or "mp2t" in content_type or "video/" in content_type:
            print(f"[OK][STREAM] {url} -> 1 channel")
            return [{
                "name": name_from_url(url),
                "group": "Live TV",
                "logo": "",
                "url": url,
            }]

        raw_items = extract_raw_stream_links(text, url)
        if raw_items:
            print(f"[OK][LINKS] {url} -> {len(raw_items)} stream links")
            return raw_items

        print(f"[WARN] {url} did not return M3U/JSON/TS or stream links")
    except Exception as e:
        print(f"[ERR] {url}: {e}")
    return []


def main():
    all_items = []
    seen_urls = set()

    for ch in fetch_playlist(PLAYLIST_URL):
        if ch["url"] not in seen_urls:
            seen_urls.add(ch["url"])
            all_items.append(ch)

    if not all_items:
        print("[WARN] No channels fetched. Keeping existing output file untouched.")
        if ALLOW_EMPTY_EXIT_ZERO:
            raise SystemExit(0)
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
