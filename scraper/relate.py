#!/usr/bin/env python3
"""Daily: attach strong matches from NEW posts to timeline events (existing curated links are kept)."""
import json, math, re, collections, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
D = json.loads((ROOT / 'timeline-data.json').read_text())
P = json.loads((ROOT / 'data/posts.json').read_text()); P = P if isinstance(P, list) else P.get('posts', [])
STOP = set("""the a an and or of in on at to for from by with as is was were be been are this that these those it its into over under after before during about against between through his her their our your who whom which what when where why how not no but also than then there here new first one two three year years sikh sikhs singh kaur panjab punjab india indian guru sahib bhai baba part day days how why what week news""".split())
tok = lambda s: [w for w in re.findall(r"[a-z][a-z'\-]{2,}", (s or '').lower().replace('’', "'")) if w not in STOP]
docs = []
for p in P:
    if not p.get('url') or not p.get('title'): continue
    docs.append((p, set(tok(p['title'] + ' ' + (p.get('subtitle') or '') + ' ' + ' '.join(p.get('tags') or [])))))
df = collections.Counter(w for _, ts in docs for w in ts); N = len(docs)
idf = lambda w: math.log((N + 1) / (df.get(w, 0) + 1))
SRC = {'baaz': 1.15, 'sikhri': 1.15, 'ramblings': 1.1, 'livforum': 1.0, 'sdl': 1.0}
SEEN_F = ROOT / 'data/related_seen.json'
SEEN = set(json.loads(SEEN_F.read_text())) if SEEN_F.exists() else set()
docs = [(p, ts) for p, ts in docs if p['url'] not in SEEN]
for e in D['events']:
    head = set(tok(e['text']['headline'])); body = set(tok(e['text'].get('text') or ''))
    names = set(w for n in e.get('people', []) for w in tok(re.sub(r'\(.*\)', '', n)))
    q = head | body | names
    yr = (e.get('start_date') or {}).get('year')
    sc = []
    for p, ts in docs:
        hit = q & ts
        if not hit: continue
        s = sum(idf(w) * (2.2 if w in head else 1.5 if w in names else 1.0) for w in hit)
        if yr and str(yr) in (p['title'] + ' ' + (p.get('subtitle') or '')): s += 3
        strong = [w for w in hit if idf(w) > 3.6]
        hs = [w for w in strong if w in head or w in names]
        if not (len(strong) >= 3 or (len(strong) >= 2 and hs) or (hs and max(idf(w) for w in hs) > 5.8 and len(hit) >= 2)): continue
        sc.append((s * SRC.get(p.get('source'), 1.0), p))
    sc.sort(key=lambda x: -x[0]); out = list(e.get('related') or []); seen = set(x['u'] for x in out)
    for s, p in sc:
        if s < 17 or p['url'] in seen: continue
        seen.add(p['url']); out.append({'t': p['title'], 'u': p['url'], 's': p.get('source'), 'n': p.get('source_name'), 'd': (p.get('date') or '')[:10], 'i': p.get('image') or ''})
        if len(out) >= 4: break
    e['related'] = out
SEEN_F.write_text(json.dumps(sorted(SEEN | {p['url'] for p in P if p.get('url')})))
(ROOT / 'timeline-data.json').write_text(json.dumps(D, ensure_ascii=False, separators=(',', ':')))
print('related:', sum(1 for e in D['events'] if e['related']), '/', len(D['events']))
