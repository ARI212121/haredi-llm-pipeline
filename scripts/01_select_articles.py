#!/usr/bin/env python3
"""שלב 0: בחירת ערכי יסוד ביהדות מהמכלול ל"מכלול קטן".
1) סריקת עץ הקטגוריות מקטגוריות שורש (עומק עד 3), שמירת עומק מינימלי וקטגוריות לכל ערך.
2) גודל כל ערך (בתים) + מספר הפניות נכנסות (עד 500) לערכים שעברו סינון בסיסי.
3) סינון נושאים אסורים לפי שמות קטגוריות וכותרות, ודירוג.
פלט: data/articles_all.jsonl , data/articles_selected.jsonl"""
import json, urllib.request, urllib.parse, time, math, sys, os, re
A = "https://www.hamichlol.org.il/w/api.php"; UA = {"User-Agent": "Mozilla/5.0 (research crawler, low rate)"}
OUT = os.path.expanduser("~/haredi_llm/data"); os.makedirs(OUT, exist_ok=True)
N_SELECT = int(os.environ.get("N_SELECT", "4000"))
def get(p):
    p = dict(p, format="json")
    for t in range(6):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(A + "?" + urllib.parse.urlencode(p), headers=UA), timeout=40))
            time.sleep(0.25); return r
        except Exception as e:
            time.sleep(3 * (t + 1))
    raise RuntimeError("api failed")
ROOTS = ["קטגוריה:יהדות", "קטגוריה:תורה", "קטגוריה:הלכה", "קטגוריה:רבנים", 'קטגוריה:תנ"ך', "קטגוריה:ספרות תורנית",
         "קטגוריה:חגי ישראל", "קטגוריה:מצוות", "קטגוריה:תלמוד", "קטגוריה:משנה", "קטגוריה:תפילה", "קטגוריה:קבלה",
         "קטגוריה:חסידות", "קטגוריה:מועדי ישראל", "קטגוריה:מנהגים יהודיים", "קטגוריה:היסטוריה של עם ישראל"]
BAD_CAT = re.compile(r"נצר|נוצר|אסלאם|מוסלמ|ביקורת המקרא|רפורמ|קונסרבטיב|חילונ|קראי|שבתא|מיסיון|מומר|כת |כתות|דתות|"
                     r"ספורט|קולנוע|סרט|טלוויזי|מוזיק|זמר|שחקנ|אמנ|תיאטר|מין |מיניות|סקס|הומו|להט|פשע|רצח|מאפי|סמים|הימור|"
                     r"פוליטיק|מפלג|חברי הכנסת|קטגוריות תחזוקה|דפים|תבנית|ויקי|פירושונים|קצרמר|עריכה")
BAD_TITLE = re.compile(r"נצר|ישו|אסלאם|מוחמד|קוראן|בודה|הינדו|רפורמ|קונסרבטיב|ביקורת המקרא|השערת התעודות|אתאיז|(רשימת|פירושונים)")
MAXD = 3
seen_c = {r: 0 for r in ROOTS}; frontier = list(ROOTS); pages = {}
t0 = time.time()
while frontier:
    c = frontier.pop(0); d = seen_c[c]; cont = {}
    if BAD_CAT.search(c): continue
    while True:
        r = get(dict(action="query", list="categorymembers", cmtitle=c, cmlimit=500, cmtype="page|subcat", cmprop="ids|title|type", **cont))
        for m in r.get("query", {}).get("categorymembers", []):
            if m["ns"] == 14:
                if m["title"] not in seen_c and d + 1 <= MAXD and not BAD_CAT.search(m["title"]):
                    seen_c[m["title"]] = d + 1; frontier.append(m["title"])
            elif m["ns"] == 0:
                p = pages.setdefault(m["pageid"], {"id": m["pageid"], "title": m["title"], "depth": d, "cats": []})
                p["depth"] = min(p["depth"], d); p["cats"].append(c.split(":", 1)[1])
        if "continue" in r: cont = r["continue"]
        else: break
    if len(seen_c) % 200 == 0: print(f"cats {len(seen_c)} pages {len(pages)} left {len(frontier)} {int(time.time()-t0)}s", flush=True)
print("crawl done", len(seen_c), "cats", len(pages), "pages", flush=True)
# sizes + own categories (to catch forbidden ones), 50 per call
ids = list(pages)
for i in range(0, len(ids), 50):
    chunk = ids[i:i + 50]
    r = get(dict(action="query", pageids="|".join(map(str, chunk)), prop="info|categories", cllimit="max", clshow="!hidden"))
    for pid, v in r.get("query", {}).get("pages", {}).items():
        p = pages.get(int(pid))
        if p is None: continue
        p["bytes"] = v.get("length", 0); p["redirect"] = "redirect" in v
        p["own_cats"] = [x["title"].split(":", 1)[1] for x in v.get("categories", [])]
print("info done", flush=True)
def ok(p):
    if p.get("redirect") or p.get("bytes", 0) < 3000: return False
    if BAD_TITLE.search(p["title"]): return False
    if any(BAD_CAT.search(c) for c in p.get("own_cats", [])): return False
    return True
cand = sorted([p for p in pages.values() if ok(p)], key=lambda p: (p["depth"], -p["bytes"]))[:N_SELECT * 3]
print("candidates", len(cand), flush=True)
for n, p in enumerate(cand):
    r = get(dict(action="query", list="backlinks", bltitle=p["title"], bllimit=500, blnamespace=0, blfilterredir="nonredirects"))
    p["backlinks"] = len(r.get("query", {}).get("backlinks", []))
    if n % 500 == 0: print("backlinks", n, flush=True)
for p in cand:
    p["score"] = round(math.log1p(p.get("backlinks", 0)) * 2 + math.log1p(p["bytes"] / 1000) - 0.7 * p["depth"], 3)
with open(f"{OUT}/articles_all.jsonl", "w") as f:
    for p in pages.values(): f.write(json.dumps(p, ensure_ascii=False) + "\n")
sel = sorted(cand, key=lambda p: -p["score"])[:N_SELECT]
with open(f"{OUT}/articles_selected.jsonl", "w") as f:
    for p in sel: f.write(json.dumps(p, ensure_ascii=False) + "\n")
print("selected", len(sel), "top:", [p["title"] for p in sel[:40]], flush=True)
