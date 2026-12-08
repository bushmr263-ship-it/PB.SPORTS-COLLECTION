import os
import re
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

OUTPUT_DIR = "jagobd_folder"
M3U_FILE = os.path.join(OUTPUT_DIR, "jagobd.m3u")

RAW_CHANNEL_NAMES = [
    "Al Jazeera",
    "Ananda TV",
    "Asian TV",
    "ATN Bangla",
    "ATN Bangla UK",
    "ATN Islamic TV",
    "ATN Music",
    "ATN News",
    "Ayna TV",
    "Azan TV Canada",
    "Banglar kontho 24",
    "Banglavision",
    "BARTOMAN TELEVISION",
    "BD-আমার বাংলা ২৪",
    "BiswaBangla 24",
    "Boishakhi TV",
    "Btv Chittagong",
    "BTV National",
    "BTV News",
    "CB24 TV",
    "CGTN",
    "CGTN Documentary",
    "Channel 1",
    "Channel 16",
    "Channel 24",
    "Channel 52 USA",
    "Channel 9",
    "Channel S BD",
    "Channel S UK",
    "Channeli",
    "DBC News",
    "Deen TV UK",
    "Desh Bangla TV",
    "Desh TV",
    "DesheBideshe TV | Canada",
    "DIM",
    "Discover Pakistan",
    "DW News",
    "Ekattor TV",
    "Ekhon TV",
    "Ekushey TV",
    "EP TV",
    "ESA WEB TV",
    "France 24",
    "Gazi Television – GTV",
    "Gbangla Tv",
    "Global TV Bangladesh",
    "Green TV",
    "IN – Aamar Bangla",
    "IN – Bprimebangla",
    "IN – Rana Cable Music",
    "IN – Rana Cable TV",
    "IN-Amar Digital",
    "IN-Ananda Barta",
    "IN-Express News",
    "IN-Zodiak TV",
    "Independent TV",
    "iON TV UK",
    "IPTV – Alpona TV",
    "IPTV Channel Z",
    "IPTV- Madhupur News 24",
    "IQRA Bangla TV UK",
    "Islam Ch Bangla",
    "Islamic TV",
    "Jago News 24",
    "Jamuna TV",
    "JaTV",
    "JonmoBhumi TV |Australia",
    "Madani Ch. Bangla",
    "Makkah Live",
    "Makkah TV",
    "Matri Bhumi TV",
    "Medina Live",
    "Millennium24 | USA",
    "MillenniumTV | USA",
    "Mohona TV",
    "Movie Bangla",
    "Music Bangla",
    "My TV",
    "NAN TV",
    "NEWS24 TV",
    "Nexus TV",
    "Noborup TV",
    "NRB TV | Canada",
    "Ntv Europe",
    "Open TV",
    "Peace TV Bangla",
    "Prime TV",
    "Quran TV Bangla",
    "RTV",
    "RTV Music",
    "Ruposhi Bangla TV",
    "SA TV",
    "Salaam Channel",
    "Samay Kolkata",
    "Sananda TV",
    "Shikor TV Canada",
    "Somoy News",
    "Songsad TV",
]

# যে চ্যানেলগুলোর লিংক সরাসরি পাওয়া যাবে বা বসাতে চাইবেন সেগুলো এখানে যুক্ত হবে
KNOWN_STREAMS = {}

START_URLS = [
    "https://jagobd.com/",
    "https://www.jagobd.com/",
    "https://tvz.jagobd.com/",
    "https://www.jagobd.com/banglavision",
    "https://jagobd.com/banglavision",
    "https://jagobd.com/biswabangla24",
    "https://jagobd.com/atn-bangla",
    "https://jagobd.com/nexus-tv",
    "https://jagobd.com/somoy-news",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36",
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9,bn;q=0.8",
    "Origin": "https://tvz.jagobd.com",
    "Referer": "https://tvz.jagobd.com/",
}

STREAM_REGEX = re.compile(
    r'https?://[^\s"\'<>\\]+\.(?:m3u8|mpd)(?:\?[^\s"\'<>\\]*)?',
    re.IGNORECASE,
)

M3U_REGEX = re.compile(
    r'https?://[^\s"\'<>\\]+\.m3u(?:\?[^\s"\'<>\\]*)?',
    re.IGNORECASE,
)

SKIP_SLUGS = {
    "bangla-radio", "news-paper", "search", "contact", "dmca", "privacy-policy", "terms"
}


def normalize_key(text: str) -> str:
    s = (text or "").strip().lower()
    s = re.sub(r"[^a-z0-9\u0980-\u09ff]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def clean_name(raw: str) -> str:
    return re.sub(r"\s+", " ", (raw or "").strip())


def is_valid_stream(url: str) -> bool:
    u = (url or "").strip().lower()
    if not u.startswith(("http://", "https://")):
        return False
    return (".m3u8" in u) or (".mpd" in u)


def slug_candidates(channel_name: str):
    base = re.sub(r"\|.*$", "", channel_name)
    base = re.sub(r"^(?:IN|IPTV)\s*[-–]\s*", "", base, flags=re.IGNORECASE)
    base = base.replace("–", "-").replace("—", "-")
    slug = re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")
    compact = re.sub(r"[^a-z0-9]+", "", base.lower())
    out = []
    for s in (slug, compact):
        if s and s not in out:
            out.append(s)
    return out


def collect_site_pages():
    found_pages = {}
    for seed in START_URLS:
        try:
            res = requests.get(seed, headers=HEADERS, timeout=20)
            if not res.ok:
                continue
            soup = BeautifulSoup(res.text, "html.parser")
            for a in soup.find_all("a", href=True):
                href = a["href"].strip()
                full_url = urljoin(seed, href)
                if "jagobd.com" not in full_url:
                    continue
                slug = full_url.split("://", 1)[-1].split("/", 1)[-1].strip("/").lower()
                if not slug or "/" in slug or slug in SKIP_SLUGS:
                    continue
                img = a.find("img")
                logo = urljoin(seed, img["src"].strip()) if (img and img.get("src")) else ""
                text_name = clean_name(a.get_text(" ", strip=True))
                found_pages[slug] = {
                    "url": full_url,
                    "logo": logo,
                    "text_name": text_name,
                }
        except Exception as e:
            print(f"Page scan error ({seed}): {e}")
    return found_pages


def extract_stream_from_url(page_url: str) -> str:
    try:
        res = requests.get(page_url, headers=HEADERS, timeout=18)
        if not res.ok:
            return ""
        html = res.text

        for m_url in list(dict.fromkeys(M3U_REGEX.findall(html))):
            clean_m = m_url.replace("\\/", "/")
            try:
                m_res = requests.get(clean_m, headers=HEADERS, timeout=12)
                if m_res.ok and "#EXTINF:" in m_res.text:
                    for line in m_res.text.splitlines():
                        line = line.strip()
                        if is_valid_stream(line):
                            return line
            except Exception:
                pass

        for s_url in list(dict.fromkeys(STREAM_REGEX.findall(html))):
            clean_s = s_url.replace("\\/", "/")
            if is_valid_stream(clean_s):
                return clean_s

        soup = BeautifulSoup(html, "html.parser")
        for tag in soup.find_all(["iframe", "source", "video"]):
            for attr in ("src", "data-src"):
                val = (tag.get(attr) or "").strip()
                if is_valid_stream(val):
                    return val
                if val.startswith("http"):
                    try:
                        sub_res = requests.get(val, headers={**HEADERS, "Referer": page_url}, timeout=12)
                        if sub_res.ok:
                            for found_u in STREAM_REGEX.findall(sub_res.text):
                                clean_f = found_u.replace("\\/", "/")
                                if is_valid_stream(clean_f):
                                    return clean_f
                    except Exception:
                        pass

        for sc in soup.find_all("script"):
            txt = sc.string or ""
            for found_u in STREAM_REGEX.findall(txt):
                clean_f = found_u.replace("\\/", "/")
                if is_valid_stream(clean_f):
                    return clean_f
    except Exception:
        pass
    return ""


def build_channels():
    site_pages = collect_site_pages()
    known_norm = {normalize_key(k): v for k, v in KNOWN_STREAMS.items() if is_valid_stream(v)}

    unique_names = []
    seen_keys = set()
    for raw in RAW_CHANNEL_NAMES:
        name = clean_name(raw)
        nk = normalize_key(name)
        if not nk or nk in seen_keys:
            continue
        seen_keys.add(nk)
        unique_names.append(name)

    channels = []
    seen_streams = set()

    for name in unique_names:
        nk = normalize_key(name)
        matched_page = None
        for cand in slug_candidates(name):
            if cand in site_pages:
                matched_page = site_pages[cand]
                break

        logo = matched_page["logo"] if matched_page else ""
        stream_url = known_norm.get(nk, "")

        if not stream_url and matched_page:
            stream_url = extract_stream_from_url(matched_page["url"])

        if not stream_url or not is_valid_stream(stream_url):
            continue
        if stream_url in seen_streams:
            continue
        seen_streams.add(stream_url)

        channels.append({
            "name": name,
            "group": "Bangla",
            "logo": logo,
            "url": stream_url,
        })

    return channels


def save_m3u_only(channels):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    lines = ["#EXTM3U"]
    for ch in channels:
        lines.append(f'#EXTINF:-1 tvg-logo="{ch["logo"]}" group-title="{ch["group"]}",{ch["name"]}')
        lines.append(ch["url"])

    with open(M3U_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"JagoBD Bangla M3U Ready | Total Real Streams: {len(channels)}")


if __name__ == "__main__":
    ch_list = build_channels()
    save_m3u_only(ch_list)
