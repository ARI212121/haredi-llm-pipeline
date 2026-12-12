#!/usr/bin/env python3
"""יצירת שיחות שאלה-תשובה מערכי המכלול בעזרת ג'מיני CLI (agy -p), עם המשך מנקודת עצירה.
שימוש: 02_gen_hamichlol.py ARTICLES.jsonl OUTDIR [--workers 2] [--model gemini-4-carbon-low] [--limit N]"""
import argparse, json, os, re, subprocess, time, urllib.request, urllib.parse, threading, queue, glob, random
HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT = open(os.path.join(HERE, "..", "prompts", "hamichlol_qa.txt"), encoding="utf8").read()
A = "https://www.hamichlol.org.il/w/api.php"; UA = {"User-Agent": "Mozilla/5.0 (research, low rate)"}
AGY_DIR = os.path.expanduser("~/.gemini/antigravity-cli")
def fetch_text(title):
    p = dict(action="query", format="json", prop="extracts", explaintext=1, titles=title, redirects=1)
    for t in range(5):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(A + "?" + urllib.parse.urlencode(p), headers=UA), timeout=40))
            return list(r["query"]["pages"].values())[0].get("extract", "")
        except Exception: time.sleep(3 * (t + 1))
    return ""
def clean_text(t, limit=7000):
    t = re.split(r"\n==+ ?(ראו גם|קישורים חיצוניים|הערות שוליים|לקריאה נוספת|מקורות|הערות) ?==+", t)[0]
    t = re.sub(r"\n{3,}", "\n\n", t).strip()
    return t[:limit]
BAD = re.compile(r"הערך|המכלול|הטקסט שלפני|לפי המקור|לפניי|נטפרי|netfree", re.I)
def validate(d):
    if d.get("skip"): return True, "skip"
    qa = d.get("qa")
    if not isinstance(qa, list) or len(qa) < 5: return False, "few qa"
    ex = d.get("explain") or {}
    items = qa + ([ex] if ex else [])
    for x in items:
        if not isinstance(x, dict) or len(x.get("user", "")) < 4 or len(x.get("assistant", "")) < 20: return False, "short item"
        if BAD.search(x["assistant"]): return False, "mentions source"
        if re.search(r"[a-zA-Z]{4,}", x["assistant"]): return False, "english"
    return True, "ok"
def run_agy(prompt, model, timeout=900):
    r = subprocess.run(["agy", "-p", prompt, "--model", model, "--print-timeout", f"{timeout-30}s"], stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, timeout=timeout)
    m = re.search(r"\{.*\}", r.stdout, re.S)
    if not m: raise ValueError("no json: " + (r.stdout[-300:] or r.stderr[-300:]))
    return json.loads(m.group(0))
def cleanup_agy():
    now = time.time()
    for sub in ("conversations", "brain"):
        for p in glob.glob(f"{AGY_DIR}/{sub}/*"):
            try:
                if now - os.path.getmtime(p) > 3600:
                    if os.path.isdir(p): subprocess.run(["rm", "-rf", p])
                    else: os.remove(p)
            except Exception: pass
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("articles"); ap.add_argument("outdir")
    ap.add_argument("--workers", type=int, default=2); ap.add_argument("--model", default="gemini-4-carbon-low")
    ap.add_argument("--fallback", default="gemini-4-neon-low"); ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(); os.makedirs(a.outdir, exist_ok=True)
    arts = [json.loads(l) for l in open(a.articles, encoding="utf8")]
    if a.limit: arts = arts[:a.limit]
    todo = [x for x in arts if not os.path.exists(f"{a.outdir}/{x['id']}.json")]
    print(f"{len(arts)} articles, {len(todo)} to do", flush=True)
    q = queue.Queue(); [q.put(x) for x in todo]; lock = threading.Lock(); stats = {"ok": 0, "skip": 0, "fail": 0}; t0 = time.time()
    def worker():
        while True:
            try: art = q.get_nowait()
            except queue.Empty: return
            text = clean_text(fetch_text(art["title"]))
            rec = {"id": art["id"], "title": art["title"]}
            if len(text) < 800: rec.update(status="short"); res = rec
            else:
                prompt = PROMPT.replace("{TITLE}", art["title"]).replace("{TEXT}", text)
                res = None
                for model in (a.model, a.model, a.fallback):
                    t = time.time()
                    try:
                        d = run_agy(prompt, model); good, why = validate(d)
                        if good: res = dict(rec, status="skip" if d.get("skip") else "ok", model=model, secs=round(time.time() - t), data=d); break
                        last = why
                    except Exception as e: last = str(e)[:200]
                if res is None: res = dict(rec, status="fail", error=last)
            with open(f"{a.outdir}/{art['id']}.json", "w", encoding="utf8") as f: json.dump(res, f, ensure_ascii=False)
            with lock:
                k = {"ok": "ok", "skip": "skip"}.get(res["status"], "fail"); stats[k] += 1
                n = sum(stats.values())
                if n % 5 == 0 or n == len(todo):
                    el = time.time() - t0; print(f"{n}/{len(todo)} {stats} {el/n:.0f}s/article eta {el/n*(len(todo)-n)/3600:.1f}h", flush=True)
                if n % 20 == 0: cleanup_agy()
    ts = [threading.Thread(target=worker) for _ in range(a.workers)]; [t.start() for t in ts]; [t.join() for t in ts]
    print("done", stats, flush=True)
if __name__ == "__main__": main()
