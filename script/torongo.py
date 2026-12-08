import json
import os
import re
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

OUTPUT_DIR = "trongo_folder"
M3U_FILE = os.path.join(OUTPUT_DIR, "trongo.m3u")

LIVE_SITE_URLS = [
    "https://torongoplus.vercel.app/",
    "https://torongoplus.vercel.app/channels",
    "https://torongoplus.vercel.app/live",
    "https://torongoplus.vercel.app/live-tv",
    "https://torongoplus.vercel.app/tv",
]

SOURCE_FEEDS = []

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json,text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Referer": "https://torongoplus.vercel.app/",
}

STREAM_URL_REGEX = re.compile(
    r'https?://[^\s"\'<>\\]+\.(?:m3u8|mpd)(?:\?[^\s"\'<>\\]*)?',
    re.IGNORECASE,
)

M3U_PLAYLIST_REGEX = re.compile(
    r'https?://[^\s"\'<>\\]+\.m3u(?:\?[^\s"\'<>\\]*)?',
    re.IGNORECASE,
)

JUNK_NAME_KEYWORDS = [
    "subtitles", ".vtt", "playstore", "app store", "android tv",
    "bottom-nav", "default ad", "campaign", "home", "search", "login"
]

JUNK_URL_KEYWORDS = [
    ".vtt", "/subtitles/", "/ads/", "campaigns/", "google-play", "apple-play"
]


def normalize_key(text: str) -> str:
    s = (text or "").strip().lower()
    s = re.sub(r"[^a-z0-9\u0980-\u09ff]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def clean_channel_name(raw_name: str) -> str:
    return re.sub(r"\s+", " ", (raw_name or "").strip())


def is_valid_stream_url(url: str) -> bool:
    u = (url or "").strip().lower()
    if not u.startswith(("http://", "https://")):
        return False
    if any(k in u for k in JUNK_URL_KEYWORDS):
        return False
    return (".m3u8" in u) or (".mpd" in u)


def is_junk_name(name: str) -> bool:
    n = (name or "").strip().lower()
    if not n or len(n) < 2:
        return True
    if n.isdigit():
        return True
    return any(k in n for k in JUNK_NAME_KEYWORDS)


def guess_name_from_url(url: str) -> str:
    clean_path = url.split("?")[0].split("/")[-1]
    base = re.sub(r"\.(?:m3u8|mpd)$", "", clean_path, flags=re.IGNORECASE)
    base = re.sub(r"_[a-z0-9]{6,}$", "", base, flags=re.IGNORECASE)
    base = base.replace("_", " ").replace("-", " ").strip()
    return clean_channel_name(base.title()) if base else ""


def parse_m3u_text(m3u_text: str):
    items = []
    meta = None
    for raw_line in (m3u_text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#EXTINF:"):
            logo_m = re.search(r'tvg-logo="([^"]*)"', line, re.IGNORECASE)
            group_m = re.search(r'group-title="([^"]*)"', line, re.IGNORECASE)
            name_m = re.search(r",(.+)$", line)
            raw_name = clean_channel_name(name_m.group(1)) if name_m else ""
            meta = {
                "name": raw_name,
                "group": (group_m.group(1).strip() if group_m else "") or "General",
                "logo": logo_m.group(1).strip() if logo_m else "",
                "url": "",
                "license_url": "",
                "clear_key": "",
            }
        elif line.startswith("#KODIPROP:") or line.startswith("#EXTVLCOPT:"):
            if meta is not None:
                lic_m = re.search(r"license_key=([^\s]+)", line, re.IGNORECASE)
                if lic_m:
                    val = lic_m.group(1).strip()
                    if val.startswith("http"):
                        meta["license_url"] = val
                    elif ":" in val:
                        meta["clear_key"] = val
        elif line.startswith("#"):
            continue
        else:
            if meta is not None and is_valid_stream_url(line):
                ch_name = meta["name"] or guess_name_from_url(line)
                if ch_name and not is_junk_name(ch_name):
                    meta["name"] = ch_name
                    meta["url"] = line
                    items.append(meta)
            meta = None
    return items


def extract_from_json(obj, found, base_url="https://torongoplus.vercel.app/"):
    if isinstance(obj, list):
        for el in obj:
            extract_from_json(el, found, base_url)
    elif isinstance(obj, dict):
        raw_name = clean_channel_name(
            str(
                obj.get("name")
                or obj.get("title")
                or obj.get("channel_name")
                or obj.get("channelName")
                or obj.get("tv_name")
                or ""
            )
        )
        stream_url = str(
            obj.get("url")
            or obj.get("stream_url")
            or obj.get("streamUrl")
            or obj.get("hls_url")
            or obj.get("hlsUrl")
            or obj.get("mpd_url")
            or obj.get("mpdUrl")
            or obj.get("dash_url")
            or obj.get("dashUrl")
            or obj.get("m3u8")
            or obj.get("mpd")
            or obj.get("link")
            or obj.get("stream")
            or ""
        ).strip()
        logo = str(
            obj.get("logo")
            or obj.get("tvg-logo")
            or obj.get("tvg_logo")
            or obj.get("image")
            or obj.get("poster")
            or obj.get("icon")
            or ""
        ).strip()
        if logo:
            logo = urljoin(base_url, logo)

        group = (
            str(
                obj.get("group")
                or obj.get("group-title")
                or obj.get("group_title")
                or obj.get("category")
                or obj.get("cat")
                or ""
            ).strip()
            or "General"
        )

        license_url = str(
            obj.get("license_url")
            or obj.get("licenseUrl")
            or obj.get("drm_url")
            or obj.get("la_url")
            or ""
        ).strip()

        kid = str(obj.get("kid") or obj.get("key_id") or "").strip()
        key_val = str(obj.get("key") or obj.get("clear_key") or obj.get("clearKey") or "").strip()
        clear_key = f"{kid}:{key_val}" if (kid and key_val) else (key_val if ":" in key_val else "")

        if is_valid_stream_url(stream_url):
            ch_name = raw_name or guess_name_from_url(stream_url)
            if ch_name and not is_junk_name(ch_name):
                found.append({
                    "name": ch_name,
                    "group": group,
                    "logo": logo,
                    "url": stream_url,
                    "license_url": license_url,
                    "clear_key": clear_key,
                })

        for v in obj.values():
            if isinstance(v, (list, dict)):
                extract_from_json(v, found, base_url)


def scrape_torongo_sites():
    discovered = []

    for site_url in LIVE_SITE_URLS:
        try:
            res = requests.get(site_url, headers=HEADERS, timeout=20)
            if not res.ok:
                continue
            html = res.text

            for m_url in list(dict.fromkeys(M3U_PLAYLIST_REGEX.findall(html))):
                clean_m = urljoin(site_url, m_url.replace("\\/", "/"))
                try:
                    m_res = requests.get(clean_m, headers=HEADERS, timeout=15)
                    if m_res.ok and "#EXTINF:" in m_res.text:
                        discovered.extend(parse_m3u_text(m_res.text))
                except Exception:
                    pass

            for s_url in list(dict.fromkeys(STREAM_URL_REGEX.findall(html))):
                clean_s = urljoin(site_url, s_url.replace("\\/", "/"))
                if is_valid_stream_url(clean_s):
                    ch_name = guess_name_from_url(clean_s)
                    if ch_name and not is_junk_name(ch_name):
                        discovered.append({
                            "name": ch_name,
                            "group": "General",
                            "logo": "",
                            "url": clean_s,
                            "license_url": "",
                            "clear_key": "",
                        })

            soup = BeautifulSoup(html, "html.parser")

            next_data = soup.find("script", id="__NEXT_DATA__")
            if next_data and next_data.string:
                try:
                    extract_from_json(json.loads(next_data.string), discovered, site_url)
                except Exception:
                    pass

            api_candidates = re.findall(
                r'(?:https?://[^\s"\'<>\\]+|/[^\s"\'<>\\]+)\.(?:json|m3u8?|mpd|php)(?:\?[^\s"\'<>\\]*)?',
                html,
                re.IGNORECASE,
            )
            extra_api = re.findall(
                r'(?:https?://[^\s"\'<>\\]+|/api/[^\s"\'<>\\]+)',
                html,
                re.IGNORECASE,
            )
            for raw_u in list(dict.fromkeys(api_candidates + extra_api))[:30]:
                full_u = urljoin(site_url, raw_u.replace("\\/", "/"))
                if "torongoplus.vercel.app" not in full_u and not is_valid_stream_url(full_u):
                    continue
                if any(k in full_u.lower() for k in JUNK_URL_KEYWORDS):
                    continue
                try:
                    if is_valid_stream_url(full_u):
                        ch_name = guess_name_from_url(full_u)
                        if ch_name and not is_junk_name(ch_name):
                            discovered.append({
                                "name": ch_name,
                                "group": "General",
                                "logo": "",
                                "url": full_u,
                                "license_url": "",
                                "clear_key": "",
                            })
                        continue

                    a_res = requests.get(full_u, headers=HEADERS, timeout=12)
                    if not a_res.ok:
                        continue
                    txt = a_res.text.strip()
                    if "#EXTINF:" in txt:
                        discovered.extend(parse_m3u_text(txt))
                    elif txt.startswith("{") or txt.startswith("["):
                        extract_from_json(a_res.json(), discovered, site_url)
                except Exception:
                    pass

        except Exception as e:
            print(f"Scrape skipped ({site_url}): {e}")

    return discovered


def fetch_external_feeds():
    collected = []
    for feed_url in SOURCE_FEEDS:
        feed_url = (feed_url or "").strip()
        if not feed_url:
            continue
        try:
            res = requests.get(feed_url, headers=HEADERS, timeout=20)
            res.raise_for_status()
            txt = res.text.strip()
            if txt.startswith("#EXTM3U") or "#EXTINF:" in txt:
                collected.extend(parse_m3u_text(txt))
            else:
                extract_from_json(res.json(), collected)
        except Exception as e:
            print(f"Feed skipped ({feed_url}): {e}")
    return collected


def build_m3u_entries(incoming_list):
    channel_map = {}
    order_keys = []

    for item in incoming_list:
        name = clean_channel_name(item.get("name") or "")
        url = (item.get("url") or "").strip()
        logo = (item.get("logo") or "").strip()
        group = (item.get("group") or "").strip() or "General"
        license_url = (item.get("license_url") or "").strip()
        clear_key = (item.get("clear_key") or "").strip()

        if not is_valid_stream_url(url):
            continue
        if not name or is_junk_name(name):
            name = guess_name_from_url(url)
        if not name or is_junk_name(name):
            continue

        key = f"{normalize_key(name)}::{url}"
        if key not in channel_map:
            channel_map[key] = {
                "name": name,
                "group": group,
                "logo": logo,
                "url": url,
                "license_url": license_url,
                "clear_key": clear_key,
            }
            order_keys.append(key)
        else:
            if logo and not channel_map[key]["logo"]:
                channel_map[key]["logo"] = logo
            if group != "General" and channel_map[key]["group"] == "General":
                channel_map[key]["group"] = group
            if license_url and not channel_map[key]["license_url"]:
                channel_map[key]["license_url"] = license_url
            if clear_key and not channel_map[key]["clear_key"]:
                channel_map[key]["clear_key"] = clear_key

    return [channel_map[k] for k in order_keys]


def save_trongo_m3u(entries):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    lines = ["#EXTM3U"]
    seen_urls = set()

    for ch in entries:
        url = ch["url"]
        if url in seen_urls:
            continue
        seen_urls.add(url)
        name = ch["name"]
        group = ch["group"] or "General"
        logo = ch["logo"] or ""

        lines.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{group}",{name}')
        if ch.get("clear_key"):
            lines.append(f'#KODIPROP:inputstream.adaptive.license_type=clearkey')
            lines.append(f'#KODIPROP:inputstream.adaptive.license_key={ch["clear_key"]}')
        elif ch.get("license_url"):
            lines.append(f'#KODIPROP:inputstream.adaptive.license_type=com.widevine.alpha')
            lines.append(f'#KODIPROP:inputstream.adaptive.license_key={ch["license_url"]}')
        lines.append(url)

    with open(M3U_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"Trongo M3U Ready | Total Channels: {len(seen_urls)}")


if __name__ == "__main__":
    incoming = scrape_torongo_sites() + fetch_external_feeds()
    entries = build_m3u_entries(incoming)
    save_trongo_m3u(entries)
