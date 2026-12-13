#!/usr/bin/env python3
"""בניית אצוות ערכים לעיבוד בג'מיני בדפדפן והעלאתן לדרייב 5TB.
שימוש (בשרת oracle2): 04_make_batches.py articles_selected.jsonl --size 50 --exclude done_ids.txt"""
import argparse, json, os, re, sys, time, urllib.request, urllib.parse
sys.path.insert(0, "/home/ubuntu/bus-eta-ops"); import drive5 as G
A = "https://www.hamichlol.org.il/w/api.php"; UA = {"User-Agent": "Mozilla/5.0 (research, low rate)"}
ROOT = "1LvSGq2gznh10EurAWT6yQr4GomlRSV_J"  # "נתונים"
OUT = os.path.expanduser("~/haredi_llm/gen/batches"); os.makedirs(OUT, exist_ok=True)
def fetch(titles):
    p = dict(action="query", format="json", prop="extracts", explaintext=1, titles="|".join(titles), redirects=1, exlimit=1)
    for t in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(A + "?" + urllib.parse.urlencode(p), headers=UA), timeout=40))
        except Exception: time.sleep(3 * (t + 1))
    return {}
def text_of(title):
    r = fetch([title]); pg = list(r.get("query", {}).get("pages", {}).values())
    if not pg: return None, ""
    t = pg[0].get("extract", "") or ""
    t = re.split(r"\n==+ ?(ראו גם|קישורים חיצוניים|הערות שוליים|לקריאה נוספת|מקורות|הערות) ?==+", t)[0]
    return pg[0].get("pageid"), re.sub(r"\n{3,}", "\n\n", t).strip()[:7000]
ap = argparse.ArgumentParser(); ap.add_argument("articles"); ap.add_argument("--size", type=int, default=50); ap.add_argument("--exclude", default=""); ap.add_argument("--start", type=int, default=0)
a = ap.parse_args()
excl = set(open(a.exclude).read().split()) if a.exclude and os.path.exists(a.exclude) else set()
arts = [json.loads(l) for l in open(a.articles, encoding="utf8")]
arts = [x for x in arts if str(x["id"]) not in excl]
folder = G.mkdir("אצוות דפדפן", parent=ROOT)
try:
    G.api(f"https://www.googleapis.com/drive/v3/files/{folder}/permissions?sendNotificationEmail=false",
          data=json.dumps({"type": "user", "role": "writer", "emailAddress": "arish121548@gmail.com"}).encode(), method="POST", headers={"Content-Type": "application/json"})
except Exception as e: print("share:", e)
if not a.start: G.upload(os.path.expanduser("~/haredi_llm/gen/הנחיות.txt"), folder)
mf = f"{OUT}/manifest.json"
manifest = json.load(open(mf)) if a.start and os.path.exists(mf) else {}; cur = []; n = a.start
def flush():
    global cur, n
    if not cur: return
    n += 1; name = f"batch_{n:03d}.txt"
    open(f"{OUT}/{name}", "w", encoding="utf8").write("\n\n".join(c[2] for c in cur))
    G.upload(f"{OUT}/{name}", folder); manifest[name] = [c[0] for c in cur]
    json.dump(manifest, open(f"{OUT}/manifest.json", "w"), ensure_ascii=False)
    print(name, len(cur), flush=True); cur = []
for x in arts:
    pid, txt = text_of(x["title"]); time.sleep(0.3)
    if not pid or len(txt) < 800: continue
    cur.append((pid, x["title"], f"### מזהה: {pid}\n### כותרת: {x['title']}\n{txt}\n"))
    if len(cur) >= a.size: flush()
flush(); print("folder", folder, "batches", n)
