#!/usr/bin/env python3
"""Nightly digest for The Untold Truth. Python standard library only.
Reads feeds.json, writes docs/<section>.txt, docs/index.txt, docs/blindspots.txt, docs/status.txt.
Usage: python3 digest.py [--feeds feeds.json] [--out docs] [--now ISO]  (feed urls may be file:// for tests)"""
import json, re, sys, os, time, html, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

A = sys.argv[1:]
def arg(n, d):
    return A[A.index(n) + 1] if n in A else d
FEEDS, OUT = arg("--feeds", "feeds.json"), arg("--out", "docs")
NOW = datetime.fromisoformat(arg("--now", datetime.now(timezone.utc).isoformat()))
cfg = json.load(open(FEEDS, encoding="utf-8"))
os.makedirs(OUT, exist_ok=True)
STATE_P = os.path.join(OUT, "state.json")
state = json.load(open(STATE_P)) if os.path.exists(STATE_P) else {}
UA = {"User-Agent": "Mozilla/5.0 (compatible; untold-digest/1.0; personal news digest)"}
NS = {"a": "http://www.w3.org/2005/Atom", "c": "http://purl.org/rss/1.0/modules/content/", "d": "http://purl.org/dc/elements/1.1/"}

def clean(t, n=None):
    t = html.unescape(re.sub(r"<[^>]+>", " ", t or ""))
    t = re.sub(r"\s+", " ", t).strip()
    return t[:n].rsplit(" ", 1)[0] + "..." if n and len(t) > n else t

def when(s):
    if not s: return None
    try:
        d = parsedate_to_datetime(s)
    except Exception:
        try: d = datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
        except Exception: return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)

def load(raw):
    try: return ET.fromstring(raw)
    except ET.ParseError:
        s = raw.decode("utf-8", "replace")
        n = max(s.rfind("</item>"), s.rfind("</entry>"))
        if n < 0: raise
        end = "</entry>" if s.rfind("</entry>") > s.rfind("</item>") else "</item>"
        tail = "</feed>" if end == "</entry>" else "</channel></rss>"
        return ET.fromstring((s[: n + len(end)] + tail).encode("utf-8"))

def parse(raw):
    root = load(raw)
    out = []
    for it in root.iter():
        tag = it.tag.split("}")[-1]
        if tag not in ("item", "entry"): continue
        g = lambda n: next((e for e in it if e.tag.split("}")[-1] == n), None)
        t = g("title"); l = g("link")
        if tag == "entry":
            alts = [e for e in it if e.tag.split("}")[-1] == "link" and e.get("rel", "alternate") == "alternate"]
            l = alts[0] if alts else l
        link = (l.get("href") if l is not None and l.get("href") else (l.text if l is not None else "")) or ""
        first = lambda *ns: next((e for e in (g(n) for n in ns) if e is not None), None)
        d = first("pubDate", "published", "updated", "date")
        s = first("description", "summary", "encoded", "content")
        out.append({"title": clean(t.text if t is not None else ""), "link": link.strip(),
                    "date": when(d.text if d is not None else None), "summary": clean(s.text if s is not None else "", 220)})
    return out

def fetch(url):
    if url.startswith("file://"): return open(url[7:], "rb").read()
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25).read(3_000_000)

items, status = [], []
from concurrent.futures import ThreadPoolExecutor
fetched = state.setdefault("_fetched", {})
def run(f):
    if f.get("off"): return f, "OFF", "", None
    every = f.get("every_hours", 168 if f.get("max_age_hours", 48) >= 99999999 else 0)
    last = fetched.get(f["name"])
    if every and last and NOW - datetime.fromisoformat(last) < timedelta(hours=every - 1):
        return f, "SKIP", "slow feed, next check due later", None
    try: return f, None, "", parse(fetch(f["url"]))
    except Exception as e: return f, "FAIL", str(e)[:80], None
with ThreadPoolExecutor(12) as ex: results = list(ex.map(run, cfg["feeds"]))
for f, st, msg, got in results:
    if st: status.append((f["name"], st, msg)); continue
    fetched[f["name"]] = NOW.isoformat()
    age = timedelta(hours=f.get("max_age_hours", cfg["max_age_hours_default"]))
    dated = [i for i in got if i["date"]]
    newest = max((i["date"] for i in dated), default=None)
    fresh = [i for i in dated if NOW - i["date"] <= age and i["date"] <= NOW + timedelta(hours=6)]
    if not got: status.append((f["name"], "EMPTY", "")); continue
    if not fresh:
        status.append((f["name"], "STALE", "newest " + (newest.strftime("%Y-%m-%d") if newest else "undated"))); continue
    status.append((f["name"], "OK", f"{len(fresh)} of {len(got)} fresh; newest {newest.strftime('%Y-%m-%d %H:%M')}Z"))
    for i in fresh[:cfg.get("per_feed_take", 8)]:
        i.update(outlet=f["name"], rating=f.get("rating", "Not rated"), section=f["section"]); items.append(i)

def toks(t): return {w for w in re.findall(r"[a-z0-9']+", t.lower()) if len(w) > 3}
def same(a, b):
    if a["link"] and a["link"] == b["link"]: return True
    x, y = toks(a["title"]), toks(b["title"])
    return bool(x and y) and len(x & y) / len(x | y) >= 0.6

groups = []
for i in sorted(items, key=lambda i: i["date"], reverse=True):
    for g in groups:
        if same(g["main"], i):
            g["also"].append(i); break
    else: groups.append({"main": i, "also": []})

MIN=cfg.get('min_score',{})
def score(g):
    sec = g["main"]["section"]
    text = (g["main"]["title"] + " " + g["main"]["summary"]).lower()
    kws = cfg["keywords"].get("reader", []) + cfg["keywords"].get(sec, [])
    return sum(2 if k in g["main"]["title"].lower() else 1 for k in kws if k in text) + 0.5 * len(g["also"])

today = NOW.strftime("%Y-%m-%d")
by = {}
for g in groups:
    key = g["main"]["link"] or g["main"]["title"]
    first = state.setdefault(key, today)
    g["tag"] = "NEW" if first == today else "SEEN SINCE " + first
    if score(g) < MIN.get(g["main"]["section"], 0) and not g["also"]: continue
    by.setdefault(g["main"]["section"], []).append(g)

SUMN = cfg.get('summary_chars', 140)
def short(g):
    m = g["main"]; extra = f" +{len(g['also'])}" if g["also"] else ""
    return f"- [{g['tag'][0] if g['tag']=='NEW' else 'S'}] {m['title']} | {m['outlet']}{extra} | {m['date'].strftime('%m-%d')} | {m['link']}"
def line(g):
    m = g["main"]
    outs = [f"{m['outlet']} ({m['rating']})"] + [f"{a['outlet']} ({a['rating']})" for a in g["also"]]
    urls = [m["link"]] + [a["link"] for a in g["also"]]
    return (f"[{g['tag']}] {m['title']}\n  {m['date'].strftime('%Y-%m-%d %H:%M')}Z | " + "; ".join(outs) +
            f"\n  {m['summary'][:SUMN]}\n  " + "\n  ".join(urls) + "\n")

files = {}
for sec, gs in by.items():
    gs.sort(key=lambda g: (g["tag"] != "NEW", -score(g)))
    keep, per = [], {}
    for g in gs:
        o = g["main"]["outlet"]
        if per.get(o, 0) >= cfg["per_outlet_cap"]: continue
        per[o] = per.get(o, 0) + 1; keep.append(g)
        if len(keep) >= cfg["per_section_cap"]: break
    files[sec] = keep
    for g in keep: g['sec'] = sec
    for g in keep: g["sec"] = sec
FILES = cfg.get("files", {})
placed = {x for v in FILES.values() for x in v}
for sec in files:
    if sec not in placed: FILES.setdefault("other", []).append(sec)
SI = cfg.get("summary_items", 4)
for fn, secs in FILES.items():
    body = []
    for sec in secs:
        keep = files.get(sec, [])
        body.append(f"## {sec} ({len(keep)})")
        body += [line(g).rstrip() if k < SI else short(g) for k, g in enumerate(keep)]
        body.append("")
    open(os.path.join(OUT, fn + ".txt"), "w", encoding="utf-8").write(
        f"Untold digest file: {fn}. Built {NOW.strftime('%Y-%m-%d %H:%MZ')}. Sections: {', '.join(secs)}. First {SI} items per section have summaries and all links; the rest are one-line headlines ([N]=new today, [S]=seen on an earlier day; +n = also run by n other outlets). Open the original page before using any fact.\n\n" + "\n".join(body))
allk = [g for v in files.values() for g in v]
top = sorted(allk, key=lambda g: (g["tag"] != "NEW", -score(g)))[:cfg.get("top_n", 25)]
open(os.path.join(OUT, "top.txt"), "w", encoding="utf-8").write(
    "Top items across all sections, best first. Read this and index.txt first; open a section file only if its desk needs more.\n\n" + "\n".join(f"({g['sec']}) " + line(g) for g in top))
multi = sorted([g for g in groups if g["also"]], key=lambda g: -len(g["also"]))[:10]
open(os.path.join(OUT, "blindspots.txt"), "w", encoding="utf-8").write(
    "Stories covered by more than one outlet today (ratings are AllSides where known; '?' = guess; check before printing).\n\n" + "\n".join(line(g) for g in multi))
open(os.path.join(OUT, "status.txt"), "w", encoding="utf-8").write(
    f"Feed status, {NOW.strftime('%Y-%m-%d %H:%MZ')}\n" + "\n".join(f"{s:6} {n}  {d}" for n, s, d in status) + "\n")
open(os.path.join(OUT, "index.txt"), "w", encoding="utf-8").write(
    f"Untold digest {today}. Read top.txt first (best items from every desk), then only the group files a desk needs; status.txt shows broken or stale feeds.\n" +
    "top.txt\n" + "\n".join(f"{fn}.txt  " + ", ".join(f"{x} {len(files.get(x, []))}" for x in secs) for fn, secs in FILES.items()) + "\nblindspots.txt\nstatus.txt\n")
cut = (NOW - timedelta(days=21)).strftime("%Y-%m-%d")
json.dump({k: v for k, v in state.items() if k == "_fetched" or v >= cut}, open(STATE_P, "w"))
print("sections:", {s: len(v) for s, v in files.items()}); print("\n".join(f"{s:6} {n} {d}" for n, s, d in status))
exec(open("watch.py").read())
