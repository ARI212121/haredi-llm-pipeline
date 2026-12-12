#!/usr/bin/env python3
"""איסוף קובצי התוצאות מהדרייב, בדיקה לכל ערך, ודיווח מה חסר. שימוש (בשרת): 05_collect.py FOLDER_ID"""
import json, os, re, sys
sys.path.insert(0, "/home/ubuntu/bus-eta-ops"); import drive5 as G
B = os.path.expanduser("~/haredi_llm/gen/batches"); V = os.path.expanduser("~/haredi_llm/gen/browser_valid"); os.makedirs(V, exist_ok=True)
BAD = re.compile(r"הערך|המכלול|הטקסט שלפני|לפי המקור|לפניי|נטפרי|netfree", re.I)
man = json.load(open(f"{B}/manifest.json")); folder = sys.argv[1]
files = {f["name"]: f for f in G.ls(folder)}
summary = {}
for bname, ids in man.items():
    out = bname.replace(".txt", "_out.jsonl")
    if out not in files: summary[bname] = "pending"; continue
    f = files[out]; loc = f"{B}/{out}"
    if not os.path.exists(loc) or os.path.getsize(loc) != int(f.get("size", 0)):
        b = G.api(f"https://www.googleapis.com/drive/v3/files/{f['id']}?alt=media", raw=True)
        open(loc, "wb").write(b if isinstance(b, bytes) else b.read())
    good = 0; skip = 0; bad = []
    for l in open(loc, encoding="utf8"):
        if not l.strip(): continue
        try: r = json.loads(l)
        except Exception: continue
        rid = int(str(r.get("id", "0")).strip() or 0)
        if rid not in ids: continue
        if r.get("skip"): skip += 1; json.dump(r, open(f"{V}/{rid}.json", "w"), ensure_ascii=False); continue
        qa = r.get("qa") or []; ex = r.get("explain") or {}
        items = qa + ([ex] if ex else [])
        ok = len(qa) >= 5 and all(isinstance(x, dict) and len(x.get("assistant", "")) > 20 and not BAD.search(x["assistant"]) and not re.search(r"[a-zA-Z]{4,}", x["assistant"]) for x in items)
        if ok: good += 1; json.dump(r, open(f"{V}/{rid}.json", "w"), ensure_ascii=False)
        else: bad.append(rid)
    done = {int(x[:-5]) for x in os.listdir(V)}
    summary[bname] = {"ok": good, "skip": skip, "bad": len(bad), "missing": [i for i in ids if i not in done]}
json.dump(summary, open(f"{B}/collect_summary.json", "w"), ensure_ascii=False)
tot = sum(v["ok"] for v in summary.values() if isinstance(v, dict))
print("valid articles:", len(os.listdir(V)), "| batches done:", sum(isinstance(v, dict) for v in summary.values()), "/", len(man))
for k, v in summary.items():
    if isinstance(v, dict) and (v["missing"] or v["bad"]): print(k, "ok", v["ok"], "bad", v["bad"], "missing", len(v["missing"]))
