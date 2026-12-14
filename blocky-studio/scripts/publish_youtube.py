#!/usr/bin/env python3
"""Upload a video to YouTube (default: public Short).

usage: python scripts/publish_youtube.py <video.mp4> <meta.json>

Required environment variables:
    YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, YOUTUBE_REFRESH_TOKEN
Get the refresh token once with scripts/get_youtube_refresh_token.py.
Exits 0 with "SKIP" when the credentials are missing, so a daily run still
produces the video even before publishing is configured.
"""
import json
import os
import sys

def main():
    if len(sys.argv) < 3:
        sys.exit("usage: python scripts/publish_youtube.py <video.mp4> <meta.json>")
    video, meta_path = sys.argv[1], sys.argv[2]
    cid = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
    secret = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
    refresh = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()
    if not (cid and secret and refresh):
        print("SKIP youtube: YOUTUBE_CLIENT_ID / YOUTUBE_CLIENT_SECRET / YOUTUBE_REFRESH_TOKEN not set")
        return 0
    meta = json.load(open(meta_path, encoding="utf-8"))
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    creds = Credentials(
        None,
        refresh_token=refresh,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=cid,
        client_secret=secret,
    )
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    title = (meta.get("title") or "Daily Short")[:100]
    if "#shorts" not in title.lower():
        title = (title[:92] + " #Shorts")
    description = (meta.get("description") or "")[:4900]
    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": meta.get("tags", [])[:30],
            "categoryId": "27",
        },
        "status": {
            "privacyStatus": meta.get("privacy", "public"),
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(video, mimetype="video/mp4", resumable=True, chunksize=4 * 1024 * 1024)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        status, resp = req.next_chunk()
        if status:
            print("youtube upload %d%%" % int(status.progress() * 100))
    print("YouTube OK: https://youtu.be/%s" % resp["id"])
    return 0

if __name__ == "__main__":
    sys.exit(main())
