#!/usr/bin/env python3
"""שלב 0ג: ערכי הווי חרדי (ישיבות, חצרות, מוסדות, מנהגים, שכונות, ספרות ומוזיקה חסידית, מעגל החיים).
סורק קטגוריות שורש עד עומק 2, מסנן נושאים אסורים, מוציא ערכים שכבר נשקלו, ומדרג.
שימוש: 01c_haredi_life.py exclude.jsonl out.jsonl"""
import json, urllib.request, urllib.parse, time, math, sys, re
A = "https://www.hamichlol.org.il/w/api.php"; UA = {"User-Agent": "Mozilla/5.0 (research crawler, low rate)"}
def get(p):
    p = dict(p, format="json")
    for t in range(6):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(A + "?" + urllib.parse.urlencode(p), headers=UA), timeout=40))
            time.sleep(0.25); return r
        except Exception: time.sleep(3 * (t + 1))
    raise RuntimeError("api failed")
ROOTS = ["יהדות חרדית", "חרדים", "ישיבות", "חינוך חרדי", "תלמודי תורה", "מוסדות לימוד תורניים", "תארים ותפקידים בישיבות",
         "ארגונים תורניים חרדיים", "תקשורת חרדית", "שכונות חרדיות בישראל", "ערים חרדיות בישראל", "ספרות חרדית",
         "ספרי סיפורת חרדיים", "צניעות (יהדות חרדית)", "לבוש חרדי", "חצרות", "העדה החרדית", "מוזיקה חסידית",
         "ניגונים חסידיים", "שירים חסידיים", "חזנות", "חתונה", "מעגל החיים", "טקסי מעבר", "מוסר", "תנועת המוסר",
         "ספרי מוסר", "לימוד תורה מחזורי", "מאה שערים", "בני ברק", "מירון", "אגודת ישראל", "מועצת גדולי התורה",
         "משגיחים", "ראשי ישיבה", "מייסדי ישיבות", "בית יעקב", "סמינרים חרדיים לבנות", "ראשי כולל אברכים",
         "חצרות חסידיות: בתי כנסת מרכזיים", "נשות אדמו\"רים", "רבניות חרדיות"]
ROOTS = ["קטגוריה:" + r for r in ROOTS]
OKMUS = re.compile(r"חסיד|חזנ|ניגונ|יהודי")
BAD_CAT = re.compile(r"נצר|נוצר|אסלאם|מוסלמ|ביקורת המקרא|רפורמ|קונסרבטיב|חילונ|קראי|שבתא|מיסיון|מומר|כת |כתות|דתות|"
                     r"ספורט|קולנוע|סרט|טלוויזי|שחקנ|תיאטר|מין |מיניות|סקס|הומו|להט|פשע|רצח|מאפי|סמים|הימור|"
                     r"פוליטיק|מפלג|חברי הכנסת|חברי כנסת|חברי מועצה|ראשי עיריות|ראשי עיריית|סגני ראש|תוכניות מציאות|מלכותיות|"
                     r"ציונ|קיבוץ|הסדר|תיכוני|אולפנ|אוניברסיט|מכלל|קורונה|טבח|אסון|מחיקה|קטגוריות תחזוקה|דפים|תבנית|ויקי|פירושונים|קצרמר|עריכה|שכתוב|מוות|המתת")
def bad(c): return bool(BAD_CAT.search(c) or (re.search(r"מוזיק|זמר|אמנ|להק", c) and not OKMUS.search(c)))
BAD_TITLE = re.compile(r"נצר|ישו|אסלאם|מוחמד|קוראן|בודה|הינדו|רפורמ|קונסרבטיב|ביקורת המקרא|אתאיז|(רשימת|פירושונים)|בחירות|הפגנ|פרשת |שערוריי|טבח|רצח")
excl = set()
for fn in sys.argv[1].split(","):
    for l in open(fn, encoding="utf8"): excl.add(json.loads(l)["id"])
MAXD = 2; seen = {r: 0 for r in ROOTS}; fr = list(ROOTS); pages = {}
while fr:
    c = fr.pop(0); d = seen[c]; cont = {}
    if bad(c): continue
    while True:
        r = get(dict(action="query", list="categorymembers", cmtitle=c, cmlimit=500, cmtype="page|subcat", cmprop="ids|title|type", **cont))
        for m in r.get("query", {}).get("categorymembers", []):
            if m["ns"] == 14:
                if m["title"] not in seen and d + 1 <= MAXD and not bad(m["title"]): seen[m["title"]] = d + 1; fr.append(m["title"])
            elif m["ns"] == 0 and m["pageid"] not in excl:
                p = pages.setdefault(m["pageid"], {"id": m["pageid"], "title": m["title"], "depth": d, "cats": []})
                p["depth"] = min(p["depth"], d); p["cats"].append(c.split(":", 1)[1])
        if "continue" in r: cont = r["continue"]
        else: break
print("crawl", len(seen), "cats", len(pages), "pages", flush=True)
ids = list(pages)
for i in range(0, len(ids), 50):
    r = get(dict(action="query", pageids="|".join(map(str, ids[i:i + 50])), prop="info|categories", cllimit="max", clshow="!hidden"))
    for pid, v in r.get("query", {}).get("pages", {}).items():
        p = pages.get(int(pid))
        if p: p["bytes"] = v.get("length", 0); p["redirect"] = "redirect" in v; p["own_cats"] = [x["title"].split(":", 1)[1] for x in v.get("categories", [])]
def ok(p):
    return not p.get("redirect") and p.get("bytes", 0) >= 2500 and not BAD_TITLE.search(p["title"]) and not any(bad(c) for c in p.get("own_cats", []))
cand = [p for p in pages.values() if ok(p)]
print("candidates", len(cand), flush=True)
for n, p in enumerate(cand):
    r = get(dict(action="query", list="backlinks", bltitle=p["title"], bllimit=500, blnamespace=0, blfilterredir="nonredirects"))
    p["backlinks"] = len(r.get("query", {}).get("backlinks", []))
    p["score"] = round(math.log1p(p["backlinks"]) * 2 + math.log1p(p["bytes"] / 1000) - 0.5 * p["depth"], 3)
    if n % 500 == 0: print("backlinks", n, flush=True)
cand.sort(key=lambda p: -p["score"])
with open(sys.argv[2], "w", encoding="utf8") as f:
    for p in cand: f.write(json.dumps(p, ensure_ascii=False) + "\n")
print("done", len(cand), [p["title"] for p in cand[:60]], flush=True)
