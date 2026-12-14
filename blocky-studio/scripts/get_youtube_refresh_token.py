#!/usr/bin/env python3
"""Get a YouTube refresh token, once, on your own computer.

1. Google Cloud Console -> create a project -> enable "YouTube Data API v3".
2. OAuth consent screen: External, add yourself as a test user, then set the
   publishing status to "In production" (otherwise the token expires in 7 days).
3. Credentials -> Create credentials -> OAuth client ID -> Desktop app ->
   download the JSON as client_secret.json next to this script.
4. pip install google-auth-oauthlib
5. python scripts/get_youtube_refresh_token.py
   A browser opens, sign in, allow. The refresh token is printed: copy it into
   the GitHub secret YOUTUBE_REFRESH_TOKEN together with YOUTUBE_CLIENT_ID and
   YOUTUBE_CLIENT_SECRET from the same JSON file.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SECRET = os.path.join(HERE, "client_secret.json")
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

def main():
    if not os.path.exists(SECRET):
        sys.exit("missing %s (download it from Google Cloud Console -> OAuth client, Desktop app)" % SECRET)
    from google_auth_oauthlib.flow import InstalledAppFlow

    flow = InstalledAppFlow.from_client_secrets_file(SECRET, SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
    info = json.load(open(SECRET, encoding="utf-8"))
    client = info.get("installed") or info.get("web") or {}
    print()
    print("YOUTUBE_CLIENT_ID     =", client.get("client_id"))
    print("YOUTUBE_CLIENT_SECRET =", client.get("client_secret"))
    print("YOUTUBE_REFRESH_TOKEN =", creds.refresh_token)
    print()
    print("Copy these three values into the repository secrets.")

if __name__ == "__main__":
    main()
