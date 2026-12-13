#!/usr/bin/env python3
"""סיווג רלוונטיות של ערכים מועמדים בעזרת ג'מיני (agy -p, הידרוג'ן): להשאיר רק נושאי תורה ויהדות מרכזיים.
שימוש: 01b_classify.py candidates.jsonl out.jsonl"""
import json, re, subprocess, sys, os
P = """לפניך רשימת כותרות ערכים מאנציקלופדיה חרדית, כל אחת עם מספר. אנחנו בוחרים ערכים ללימוד מודל שפה לקהל חרדי, כדי שירגיש ויבין את העולם החרדי מבפנים.
סמן "keep" לערך שמכניס לעולם החרדי: ישיבות וכוללים, ראשי ישיבות, משגיחים ורבנים, חצרות חסידיות ואדמו"רים, מוסדות חינוך (תלמודי תורה, בית יעקב, סמינרים), ארגוני חסד ועזרה, שכונות וערים חרדיות, בתי כנסת, מנהגים ולבוש, מעגל החיים (שידוכים, חתונה, ברית, בר מצווה), ספרות וסיפורים חרדיים, ניגונים וחזנות, עיתונות חרדית, ספרי מוסר ותנועת המוסר, לימוד תורה ודרכי לימוד.
סמן "drop" לכל השאר: פוליטיקה, בחירות וחברי כנסת, מחלוקות ופרשות ציבוריות, שערוריות ופשעים, אסונות, נושאים לא חרדיים (ציונות, צבא, אקדמיה, חילונים), אישים שאינם רבנים או אנשי חינוך ותורה, וכל דבר שספק אם מתאים לקורא חרדי.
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
