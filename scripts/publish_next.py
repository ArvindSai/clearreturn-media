"""Publish the next due post from queue.json (one per run) and record it in posted.json."""
import datetime as dt
import glob
import json
import os
import sys
import time
from zoneinfo import ZoneInfo

import requests

API = "https://graph.facebook.com"
TOKEN, UID = os.environ["IG_TOKEN"], os.environ["IG_USER_ID"]
BASE = os.environ["PAGES_BASE"].rstrip("/")


def call(method, path, **p):
    p["access_token"] = TOKEN
    r = requests.request(method, f"{API}/{path}", params=p if method == "GET" else None,
                         data=p if method == "POST" else None, timeout=60)
    if not r.ok:
        sys.exit(f"API error: {r.json().get('error', {}).get('message', r.text)}")
    return r.json()


def wait(cid):
    for _ in range(40):
        s = call("GET", cid, fields="status_code").get("status_code")
        if s == "FINISHED":
            return
        if s == "ERROR":
            sys.exit(f"Instagram could not process {cid}")
        time.sleep(3)
    sys.exit("Timed out waiting for media processing")


def main():
    now_dt = dt.datetime.now(ZoneInfo("America/Toronto"))
    today = now_dt.date().isoformat()
    now = now_dt.strftime("%Y-%m-%dT%H:%M")
    queue = json.load(open("queue.json"))
    posted = json.load(open("posted.json"))
    done = {p["slug"] for p in posted}
    due = sorted([q for q in queue if q["slug"] not in done and q.get("at", q.get("date", "") + "T00:00") <= now],
                 key=lambda q: q.get("at", q.get("date", "") + "T00:00"))
    if not due:
        print("Nothing due today.")
        return
    q = due[0]
    n = len(glob.glob(f"posts/{q['slug']}/*.jpg"))
    urls = [f"{BASE}/posts/{q['slug']}/{i}.jpg" for i in range(1, n + 1)]
    for u in urls:  # make sure GitHub Pages is serving every image first
        if requests.head(u, timeout=30).status_code != 200:
            sys.exit(f"Image not live yet: {u}")
    caption = open(f"posts/{q['slug']}/caption.txt").read().strip()
    if n == 1:
        c = call("POST", f"{UID}/media", image_url=urls[0], caption=caption)["id"]
    else:
        kids = []
        for u in urls:
            k = call("POST", f"{UID}/media", image_url=u, is_carousel_item="true")["id"]
            wait(k)
            kids.append(k)
        c = call("POST", f"{UID}/media", media_type="CAROUSEL", children=",".join(kids), caption=caption)["id"]
    wait(c)
    mid = call("POST", f"{UID}/media_publish", creation_id=c)["id"]
    posted.append({"slug": q["slug"], "media_id": mid, "posted": today})
    json.dump(posted, open("posted.json", "w"), indent=2)
    print(f"Published {q['slug']} ({n} slides) -> {mid}")


if __name__ == "__main__":
    main()
