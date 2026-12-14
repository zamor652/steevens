#!/usr/bin/env python3
"""Upload a video to TikTok with the Content Posting API (direct file upload).

usage: python scripts/publish_tiktok.py <video.mp4> <meta.json>

Required environment variables:
    TIKTOK_ACCESS_TOKEN
Optional (used to refresh an expired 24 h access token):
    TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, TIKTOK_REFRESH_TOKEN

The app must be approved for "Direct Post" and the account must be in the
app's sandbox or approved audience. Exits 0 with "SKIP" when no token.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

INIT = "https://open.tiktokapis.com/v2/post/publish/video/init/"
TOKEN = "https://open.tiktokapis.com/v2/oauth/token/"
SCOPES = "video.publish,video.upload"

def refresh_token():
    key = os.environ.get("TIKTOK_CLIENT_KEY", "").strip()
    secret = os.environ.get("TIKTOK_CLIENT_SECRET", "").strip()
    rt = os.environ.get("TIKTOK_REFRESH_TOKEN", "").strip()
    if not (key and secret and rt):
        return None
    body = urllib.parse.urlencode({
        "client_key": key,
        "client_secret": secret,
        "grant_type": "refresh_token",
        "refresh_token": rt,
    }).encode()
    req = urllib.request.Request(TOKEN, data=body, headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    return data.get("access_token")

def main():
    if len(sys.argv) < 3:
        sys.exit("usage: python scripts/publish_tiktok.py <video.mp4> <meta.json>")
    video, meta_path = sys.argv[1], sys.argv[2]
    token = os.environ.get("TIKTOK_ACCESS_TOKEN", "").strip()
    if not token:
        token = refresh_token()
    if not token:
        print("SKIP tiktok: TIKTOK_ACCESS_TOKEN (or client key/secret/refresh token) not set")
        return 0
    meta = json.load(open(meta_path, encoding="utf-8"))
    size = os.path.getsize(video)
    title = (meta.get("title") or "Daily Short")[:150]
    init = {
        "post_info": {
            "title": title,
            "privacy_level": meta.get("tiktok_privacy", "PUBLIC_TO_EVERYONE"),
            "disable_duet": False,
            "disable_comment": False,
            "disable_stitch": False,
            "video_cover_timestamp_ms": 1000,
        },
        "source_info": {
            "source": "FILE_UPLOAD",
            "video_size": size,
            "chunk_size": size,
            "total_chunk_count": 1,
        },
    }
    req = urllib.request.Request(
        INIT,
        data=json.dumps(init).encode(),
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json; charset=UTF-8"},
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            resp = json.load(r)
        if resp.get("error", {}).get("code") not in (None, "ok"):
            print("tiktok init error:", resp.get("error"))
            return 1
        data = resp["data"]
        upload_url, publish_id = data["upload_url"], data["publish_id"]
    except urllib.error.HTTPError as e:
        print("tiktok init HTTP %s: %s" % (e.code, e.read().decode("utf-8", "replace")[:500]))
        return 1

    with open(video, "rb") as f:
        blob = f.read()
    up = urllib.request.Request(
        upload_url,
        data=blob,
        headers={
            "Content-Type": "video/mp4",
            "Content-Length": str(size),
            "Content-Range": "bytes 0-%d/%d" % (size - 1, size),
        },
    )
    try:
        with urllib.request.urlopen(up, timeout=300) as r:
            r.read()
    except urllib.error.HTTPError as e:
        print("tiktok upload HTTP %s: %s" % (e.code, e.read().decode("utf-8", "replace")[:500]))
        return 1
    print("TikTok OK: publish_id", publish_id)
    return 0

if __name__ == "__main__":
    sys.exit(main())
