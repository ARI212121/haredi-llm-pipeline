#!/usr/bin/env python3
"""סיווג רלוונטיות של ערכים מועמדים בעזרת ג'מיני (agy -p, הידרוג'ן): להשאיר רק נושאי תורה ויהדות מרכזיים.
שימוש: 01b_classify.py candidates.jsonl out.jsonl"""
import json, re, subprocess, sys, os
P = """לפניך רשימת כותרות ערכים מאנציקלופדיה, כל אחת עם מספר. אנחנו בוחרים ערכים ללימוד מודל שפה לקהל חרדי, בנושא תורה ויהדות בלבד.
סמן "keep" רק לערך שעיקרו תורה ויהדות: ספרי קודש ופרשנות, הלכה ומצוות, חגים ומועדים, תפילה ומנהגים, גדולי ישראל ורבנים, חז"ל ותקופות בתורה, דמויות ואירועים בתנ"ך, חסידויות וקהילות, מושגי אמונה ומחשבה, היסטוריה של עם ישראל מנקודת מבט יהודית (גלויות, גזירות, חורבן).
סמן "drop" לכל השאר: פוליטיקה ומדינת ישראל המודרנית, מלחמות וצבא מודרניים, מקומות וערים כלליים, מדע, רפואה, מזון, בעלי חיים, ארגונים ותנועות נוער חילוניות, אישים לא רבניים (חוקרים, אנשי ציבור, סופרים), אלימות וטבח, אנטישמיות מודרנית, דתות אחרות, כפירה וחילון, וכל דבר שספק אם עיקרו תורני.
אל תשתמש בכלים. החזר JSON בלבד: {"keep": [מספרים], "drop": [מספרים]}
הרשימה:
"""
arts = [json.loads(l) for l in open(sys.argv[1], encoding="utf8")]
out = sys.argv[2]; done = {}
if os.path.exists(out):
    for l in open(out, encoding="utf8"): r = json.loads(l); done[r["id"]] = r
f = open(out, "a", encoding="utf8")
CH = 350
for s in range(0, len(arts), CH):
    chunk = arts[s:s + CH]
    if all(a["id"] in done for a in chunk): continue
    lst = "\n".join(f"{i}. {a['title']}" for i, a in enumerate(chunk))
    for model in ("gemini-4-hydrogen-medium", "gemini-4-hydrogen-medium", "gemini-4-carbon-low"):
        r = subprocess.run(["agy", "-p", P + lst, "--model", model, "--print-timeout", "800s"], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=850)
        m = re.search(r"\{.*\}", r.stdout, re.S)
        try: d = json.loads(m.group(0)); keep = set(int(x) for x in d["keep"]); break
        except Exception: keep = None
    if keep is None: print("FAIL chunk", s, flush=True); continue
    for i, a in enumerate(chunk):
        f.write(json.dumps({"id": a["id"], "title": a["title"], "keep": i in keep, "score": a["score"]}, ensure_ascii=False) + "\n")
    f.flush(); print(s, "kept", len(keep), "/", len(chunk), flush=True)
