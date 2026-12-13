#!/usr/bin/env python3
"""העברה זורמת של קבצים גדולים מ-Hugging Face לגוגל דרייב, בלי לכתוב לדיסק.
משתני סביבה: DRIVE5_CLIENT, DRIVE5_TOKEN (JSON). שימוש: hf2drive.py FOLDER_ID URL [URL...]"""
import json, os, sys, time, urllib.request, urllib.parse, urllib.error
CH = 64 << 20
_t = {"a": None, "exp": 0}
def tok():
    if _t["a"] and time.time() < _t["exp"] - 120: return _t["a"]
    c = json.loads(os.environ["DRIVE5_CLIENT"])["installed"]; t = json.loads(os.environ["DRIVE5_TOKEN"])
    b = urllib.parse.urlencode(dict(client_id=c["client_id"], client_secret=c["client_secret"], refresh_token=t["refresh_token"], grant_type="refresh_token")).encode()
    r = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", b, timeout=60))
    _t["a"] = r["access_token"]; _t["exp"] = time.time() + int(r.get("expires_in", 3600)); return _t["a"]
def size_of(url):
    r = urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60)
    return int(r.headers["Content-Length"])
def src(url, pos):
    for i in range(20):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={"Range": f"bytes={pos}-"}), timeout=120)
        except Exception as e: print("src retry", e, flush=True); time.sleep(10)
    raise RuntimeError("source failed")
def read_n(url, state, n):
    buf = b""
    while len(buf) < n:
        try: b = state["r"].read(n - len(buf))
        except Exception as e: b = None; print("read err", e, flush=True)
        if not b:
            if state["pos"] + len(buf) >= state["size"]: break
            state["r"] = src(url, state["pos"] + len(buf)); continue
        buf += b
    state["pos"] += len(buf); return buf
def put(sess, buf, start, size):
    end = start + len(buf) - 1
    for i in range(20):
        try:
            rr = urllib.request.urlopen(urllib.request.Request(sess, data=buf, method="PUT", headers={"Content-Length": str(len(buf)), "Content-Range": f"bytes {start}-{end}/{size}"}), timeout=600)
            return json.load(rr)
        except urllib.error.HTTPError as e:
            if e.code == 308: return None
            print("put http", e.code, flush=True); time.sleep(10)
        except Exception as e: print("put err", e, flush=True); time.sleep(10)
    raise RuntimeError("upload failed")
def one(folder, url):
    name = urllib.parse.unquote(url.split("?")[0].rsplit("/", 1)[1]); size = size_of(url)
    meta = json.dumps({"name": name, "parents": [folder]}).encode()
    r = urllib.request.urlopen(urllib.request.Request("https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&fields=id,size,md5Checksum&supportsAllDrives=true", data=meta,
        headers={"Authorization": "Bearer " + tok(), "Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Length": str(size)}), timeout=60)
    sess = r.headers["Location"]; st = {"r": src(url, 0), "pos": 0, "size": size}; t0 = time.time(); res = None
    while st["pos"] < size:
        start = st["pos"]; buf = read_n(url, st, CH)
        res = put(sess, buf, start, size)
        if start // (1 << 30) != st["pos"] // (1 << 30): print(f"{name}: {st['pos']/1e9:.1f}/{size/1e9:.1f} GB, {st['pos']/1e6/(time.time()-t0):.0f} MB/s", flush=True)
    print("DONE", name, res, flush=True)
    if not res or int(res.get("size", 0)) != size: raise SystemExit("size mismatch " + name)
folder = sys.argv[1]
for u in sys.argv[2:]: one(folder, u)
