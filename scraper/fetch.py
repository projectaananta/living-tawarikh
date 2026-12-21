#!/usr/bin/env python3
"""Living Tawarikh fetcher. Pulls every post from Baaz and Ramblings of a Sikh
(Substack archive API) and SikhRI articles (sitemap + page), merges into
data/posts.json, and lists posts that name historical years in data/review.json.
No API keys. Polite: one request at a time with pauses."""
import json, re, time, html, sys, pathlib, urllib.request, urllib.parse
ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
UA = "LivingTawarikhBot/1.0 (+https://projectaananta.github.io/living-tawarikh/)"
SUBSTACKS = {"baaz": ("Baaz", "https://www.baaznews.org"),
             "ramblings": ("Ramblings of a Sikh", "https://ramblingsofasikh.substack.com")}
MONTHS = "January February March April May June July August September October November December".split()

def get(url, tries=7):
    for t in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            code = getattr(e, "code", None)
            if code == 404: return None
            time.sleep(min(60, 8 * (t + 1)))
    print("giving up:", url, file=sys.stderr); return None

def substack(key):
    name, base = SUBSTACKS[key]; out = []; params = {"sort": "new", "limit": 12}
    while True:
        txt = get(base + "/api/v1/archive?" + urllib.parse.urlencode(params))
        if not txt: break
        j = json.loads(txt); posts = j.get("posts", []) if isinstance(j, dict) else j
        for p in posts:
            if p.get("audience") not in (None, "everyone", "only_free"): pass
            out.append({"source": key, "source_name": name,
                "url": p.get("canonical_url"), "title": (p.get("title") or "").strip(),
                "subtitle": (p.get("subtitle") or p.get("description") or "").strip(),
                "date": (p.get("post_date") or "")[:10], "type": p.get("type"),
                "paid": p.get("audience") == "only_paid", "image": p.get("cover_image") or "",
                "tags": sorted({t.get("name") for t in (p.get("postTags") or []) if t.get("name")}),
                "author": ", ".join(b.get("name", "") for b in (p.get("publishedBylines") or []) if b.get("name"))})
        nxt = j.get("nextCursor") if isinstance(j, dict) else None
        if not posts or not nxt: break
        params = {"sort": "new", "limit": 12, "cursor": nxt}; time.sleep(1)
    return out

def clean(s): return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s))).strip()

def sikhri_page(url):
    pg = get(url)
    if not pg: return None
    title = clean((re.search(r"<title>(.*?)</title>", pg, re.S) or [None, ""])[1]).split(" | ")[0]
    body = re.sub(r"<script.*?</script>|<style.*?</style>", " ", pg, flags=re.S)
    lines = [clean(l) for l in re.sub(r"<[^>]+>", "\n", body).splitlines()]
    lines = [l for l in lines if l and l != ","]
    date = ""
    for i in range(len(lines) - 3):
        if lines[i] in ("Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday") and lines[i+2] in MONTHS:
            try: date = "%s-%02d-%02d" % (int(lines[i+3]), MONTHS.index(lines[i+2]) + 1, int(lines[i+1]))
            except ValueError: pass
            j = i + 4; tag = lines[j] if j < len(lines) and lines[j] != "By" else ""
            author = ""
            if "By" in lines[j:j+3]:
                k = lines.index("By", j); author = lines[k+1] if k + 1 < len(lines) else ""
            break
    else:
        tag = author = ""
    m = re.search(r'name="description" content="([^"]*)"', pg)
    im = re.search(r'content="([^"]+)" property="og:image"', pg) or re.search(r'property="og:image" content="([^"]+)"', pg)
    text = " ".join(lines)
    return {"source": "sikhri", "source_name": "SikhRI", "url": url, "title": title,
            "subtitle": html.unescape(m.group(1)) if m else "", "date": date, "type": "article",
            "paid": False, "image": html.unescape(im.group(1)) if im else "", "tags": [tag] if tag and tag != "No items found." else [], "author": author, "_text": text}

def livforum_page(url):
    pg = get(url)
    if not pg: return None
    t = clean((re.search(r"<title>(.*?)</title>", pg, re.S) or [None, ""])[1])
    t = re.sub(r"^Liv Forum\s*-\s*(Digest:\s*)?", "", t); t = re.sub(r"\s*\([A-Z][a-z]{2} \d{1,2}, \d{4}\)\s*$", "", t)
    body = re.sub(r"<script.*?</script>|<style.*?</style>", " ", pg, flags=re.S)
    lines = [clean(l) for l in re.sub(r"<[^>]+>", "\n", body).splitlines()]
    lines = [l for l in lines if l]
    date, sub = "", ""
    for i in range(len(lines) - 2):
        if lines[i].isdigit() and lines[i+1] in MONTHS and lines[i+2].isdigit() and len(lines[i+2]) == 4:
            date = "%s-%02d-%02d" % (lines[i+2], MONTHS.index(lines[i+1]) + 1, int(lines[i]))
            sub = " ".join(lines[i+3:i+14]); sub = (sub[:220].rsplit(" ", 1)[0] + "...") if len(sub) > 220 else sub
            break
    im = re.search(r'content="([^"]+)" property="og:image"', pg) or re.search(r'property="og:image" content="([^"]+)"', pg)
    kind = "digest" if "/digest/" in url else "post"
    return {"source": "livforum", "source_name": "Liv Forum", "url": url, "title": t, "subtitle": sub[:300],
            "date": date, "type": kind, "paid": False, "image": html.unescape(im.group(1)) if im else "",
            "tags": ["Digest"] if kind == "digest" else [], "author": "", "_text": " ".join(lines)}

def sdl_page(url):
    pg = get(url)
    if not pg: return None
    t = clean((re.search(r"<title>(.*?)</title>", pg, re.S) or [None, ""])[1]).split(" | ")[0]
    ds = re.search(r'name="description" content="([^"]*)"', pg)
    desc = html.unescape(ds.group(1)) if ds else ""
    body = re.sub(r"<script.*?</script>|<style.*?</style>", " ", pg, flags=re.S)
    lines = [clean(l) for l in re.sub(r"<[^>]+>", "\n", body).splitlines()]
    date = ""
    for l in lines:
        m = re.fullmatch(r"(\d{1,2}) ([A-Z][a-z]+) (\d{4})", l or "")
        if m and m.group(2) in MONTHS:
            date = "%s-%02d-%02d" % (m.group(3), MONTHS.index(m.group(2)) + 1, int(m.group(1))); break
    v = re.search(r"\b(Misleading|Weaponized|False|Unsupported|Verified|Accurate)\b", desc)
    im = re.search(r'property="og:image" content="([^"]+)"', pg)
    return {"source": "sdl", "source_name": "Sikh Disinformation Lab", "url": url, "title": t, "subtitle": desc,
            "date": date, "type": "investigation", "paid": False, "image": "" if (not im or im.group(1).endswith("/opengraph-image")) else im.group(1),
            "tags": [v.group(1)] if v else [], "author": "", "_text": desc}

YEAR = re.compile(r"\b(1[4-9]\d\d|20[0-2]\d)\b")

def main():
    DATA.mkdir(exist_ok=True)
    pf = DATA / "posts.json"
    old = {p["url"]: p for p in json.loads(pf.read_text())} if pf.exists() else {}
    seen_review = {r["url"] for r in json.loads((DATA / "review.json").read_text())} if (DATA / "review.json").exists() else set()
    posts = dict(old)
    for key in SUBSTACKS:
        got = substack(key); print(key, len(got)); time.sleep(15)
        for p in got:
            if p["url"]: posts[p["url"]] = {**old.get(p["url"], {}), **p}
    sm = get("https://sikhri.org/sitemap.xml") or ""
    urls = sorted(set(re.findall(r"<loc>(https://sikhri\.org/articles/[^<]+)</loc>", sm)))
    new = [u for u in urls if u not in old or not old[u].get("image")]
    print("sikhri", len(urls), "new", len(new))
    texts = {}
    for u in new:
        p = sikhri_page(u); time.sleep(1)
        if p:
            texts[u] = p.pop("_text"); posts[u] = p
    lsm = get("https://livforum.org/sitemap.xml") or ""
    lurls = sorted(set(re.findall(r"<loc>(https://livforum\.org/(?:digest|posts)/[^<]+)</loc>", lsm)))
    lnew = [u for u in lurls if u not in old]
    print("livforum", len(lurls), "new", len(lnew))
    for u in lnew:
        p = livforum_page(u); time.sleep(0.5)
        if p and p["title"]:
            texts[u] = p.pop("_text"); posts[u] = p
    ssm = get("https://sikhdisinfolab.ca/sitemap.xml") or ""
    surls = sorted(set(re.findall(r"<loc>(https://sikhdisinfolab\.ca/(?:investigations|reports)/[^<]+)</loc>", ssm)))
    snew = [u for u in surls if u not in old]
    print("sdl", len(surls), "new", len(snew))
    for u in snew:
        p = sdl_page(u); time.sleep(0.5)
        if p and p["title"]:
            texts[u] = p.pop("_text"); posts[u] = p
    review = json.loads((DATA / "review.json").read_text()) if (DATA / "review.json").exists() else []
    first_run = not old
    for u, p in posts.items():
        if u in old or u in seen_review: continue
        hay = " ".join([p["title"], p["subtitle"], texts.get(u, "")])
        yrs = sorted({int(y) for y in YEAR.findall(hay)} - {int((p["date"] or "0")[:4] or 0)})
        if yrs and not first_run:
            review.append({"url": u, "title": p["title"], "source": p["source_name"], "date": p["date"], "years": yrs[:12], "status": "new"})
    out = sorted(posts.values(), key=lambda p: (p.get("date") or "", p["url"]), reverse=True)
    pf.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    (DATA / "review.json").write_text(json.dumps(review, ensure_ascii=False, indent=1))
    (DATA / "meta.json").write_text(json.dumps({"updated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "counts": {k: sum(1 for p in out if p["source"] == k) for k in ("baaz", "ramblings", "sikhri", "livforum", "sdl")}}, indent=1))
    print("total", len(out), "review", len(review))

if __name__ == "__main__":
    main()
