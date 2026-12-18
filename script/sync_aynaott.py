def check_stream_live(url: str, timeout: int = 5) -> dict:
    headers = {
        "User-Agent": HEADERS["User-Agent"],
        "Referer": "https://web.aynaott.com/",
        "Origin": "https://web.aynaott.com",
    }
    try:
        r = _SESSION.get(url, headers=headers, timeout=timeout, allow_redirects=True, stream=True)
        status = r.status_code
        if not (200 <= status < 400):
            r.close()
            return {"alive": False, "status": status, "reason": "http_error"}

        body = b""
        for part in r.iter_content(chunk_size=2048):
            if part:
                body += part
            if len(body) >= 4096:
                break
        r.close()

        text = body.decode("utf-8", errors="ignore")
        is_hls = ("#EXTM3U" in text) or ("#EXTINF" in text) or ("#EXT-X-STREAM-INF" in text)
        is_dash = ("<MPD" in text) or ("<Period" in text)

        if not (is_hls or is_dash):
            return {"alive": False, "status": status, "reason": "not_manifest"}

        # Master playlist হলে অন্তত একটি child variant/segment URL যাচাই
        if is_hls and "#EXT-X-STREAM-INF" in text:
            base = r.url
            variants = [
                line.strip() for line in text.splitlines()
                if line.strip() and not line.startswith("#")
            ]
            if variants:
                v_url = urljoin(base, variants[0])
                vr = _SESSION.get(v_url, headers=headers, timeout=timeout, stream=True)
                v_ok = 200 <= vr.status_code < 400
                vr.close()
                if not v_ok:
                    return {"alive": False, "status": vr.status_code, "reason": "variant_dead"}

        return {"alive": True, "status": status, "reason": "ok"}
    except Exception as e:
        return {"alive": False, "status": 0, "reason": type(e).__name__}
