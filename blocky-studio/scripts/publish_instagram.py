#!/usr/bin/env python3
"""Publish a video as an Instagram Reel through the Meta Graph API.

usage: python scripts/publish_instagram.py <public_video_url> <meta.json>

Instagram requires a PUBLIC URL (a GitHub release asset works) and an
Instagram Business/Creator account linked to a Facebook page.

Required environment variables:
    IG_USER_ID, IG_ACCESS_TOKEN   (long-lived token, refresh it every ~60 days)
Exits 0 with "SKIP" when they are missing.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

GRAPH = "https://graph.facebook.com/v21.0"

def call(path, data):
    req = urllib.request.Request(GRAPH + path, data=urllib.parse.urlencode(data).encode())
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)

def main():
    if len(sys.argv) < 3:
        sys.exit("usage: python scripts/publish_instagram.py <public_video_url> <meta.json>")
    video_url, meta_path = sys.argv[1], sys.argv[2]
    uid = os.environ.get("IG_USER_ID", "").strip()
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not (uid and token):
        print("SKIP instagram: IG_USER_ID / IG_ACCESS_TOKEN not set")
        return 0
    meta = json.load(open(meta_path, encoding="utf-8"))
    caption = (meta.get("title") or "Daily Short") + "\n\n" + (meta.get("description") or "")
    if len(caption) > 2200:
        caption = caption[:2190] + "…"
    try:
        cont = call("/%s/media" % uid, {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "share_to_feed": "true",
            "access_token": token,
        })
        cid = cont["id"]
        print("instagram container", cid)
        for _ in range(40):
            with urllib.request.urlopen(
                GRAPH + "/%s?%s" % (cid, urllib.parse.urlencode({"fields": "status_code", "access_token": token})),
                timeout=60,
            ) as r:
                st = json.load(r).get("status_code", "")
            if st == "FINISHED":
                break
            if st == "ERROR":
                raise RuntimeError("instagram container processing failed")
            time.sleep(15)
        else:
            raise RuntimeError("instagram container not ready after 10 minutes")
        pub = call("/%s/media_publish" % uid, {"creation_id": cid, "access_token": token})
        print("Instagram OK:", pub.get("id"))
    except Exception as e:
        print("instagram FAILED:", e)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
