"""Fetch two citation layers above six foundation papers of large language models.

Layer 0: the six papers (OpenAlex records of the same paper are merged).
Layer 1: the N1 most-cited works citing each of them.
Layer 2: the N2 most-cited works citing each layer-1 work.
Links between any two fetched works are added from OpenAlex reference lists
(to a lower layer, or to an earlier paper in the same layer).
Raw responses are cached in data/raw/roots/. Output: data/roots_data.json.
"""
import hashlib, json, time, urllib.parse, urllib.request
from datetime import date
from pathlib import Path
DATA = Path(__file__).resolve().parent.parent / 'data'; RAW = DATA / 'raw' / 'roots'; RAW.mkdir(parents=True, exist_ok=True)
B = 'https://api.openalex.org/works'
SEL = 'id,display_name,publication_year,cited_by_count,primary_topic,referenced_works,primary_location'
N1, N2 = 15, 4
# key, short name, year of the first (arXiv) version, OpenAlex records of the paper
ROOTS = [('w2v', 'Word2vec', 2013, ['W2153579005']),
         ('att', 'Attention', 2014, ['W2133564696']),
         ('adam', 'Adam', 2014, ['W2964121744', 'W1522301498']),
         ('res', 'ResNet', 2015, ['W2194775991', 'W2949650786']),
         ('bpe', 'BPE', 2015, ['W1816313093']),
         ('ln', 'LayerNorm', 2016, ['W3037932933'])]
def get(params):
    f = RAW / (hashlib.sha1(json.dumps(params, sort_keys=True).encode()).hexdigest()[:16] + '.json')
    if f.exists(): return json.loads(f.read_text())
    u = B + '?' + urllib.parse.urlencode(params)
    for i in range(5):
        try: r = json.load(urllib.request.urlopen(u, timeout=60)); break
        except Exception: time.sleep(2 + 2 * i)
    else: raise SystemExit('failed: ' + u)
    r['_query'] = dict(params=params, date=str(date.today())); f.write_text(json.dumps(r)); time.sleep(0.15)
    return r
short = lambda w: w.split('/')[-1]
alias = {a: ids[0] for _, _, _, ids in ROOTS for a in ids}
nodes, edges = {}, set()
def add(r, layer):
    k = alias.get(short(r['id']), short(r['id']))
    if k in nodes: nodes[k]['layer'] = min(nodes[k]['layer'], layer); return k
    pt = r.get('primary_topic') or {}
    nodes[k] = dict(id=k, title=r['display_name'], year=r['publication_year'], cites=r['cited_by_count'],
                    field=(pt.get('field') or {}).get('display_name', 'Other'), topic=pt.get('display_name', ''),
                    venue=((r.get('primary_location') or {}).get('source') or {}).get('display_name'), layer=layer,
                    refs=[alias.get(short(x), short(x)) for x in r.get('referenced_works', [])])
    return k
for key, name, year, ids in ROOTS:
    r = get({'filter': 'openalex_id:' + ids[0], 'select': SEL})['results'][0]
    k = add(r, 0)
    n = get({'filter': 'cites:' + '|'.join(ids), 'per_page': 1, 'select': 'id'})['meta']['count']
    nodes[k].update(root=key, short=name, year=year, citers=n)
l1 = []
for key, name, year, ids in ROOTS:
    rs = get({'filter': 'cites:' + '|'.join(ids), 'sort': 'cited_by_count:desc', 'per_page': N1, 'select': SEL})['results']
    for r in rs:
        k = add(r, 1)
        if nodes[k]['layer'] == 1:
            edges.add((k, ids[0]))
            if k not in l1: l1.append(k)
    print(name, len(rs), flush=True)
for i, k in enumerate(l1):
    for r in get({'filter': 'cites:' + k, 'sort': 'cited_by_count:desc', 'per_page': N2, 'select': SEL})['results']:
        c = add(r, 2)
        if nodes[c]['layer'] == 2: edges.add((c, k))
ids = set(nodes)
for a, n in nodes.items():
    for r in n['refs']:
        if r not in ids or r == a: continue
        m = nodes[r]
        # a link goes to a lower layer, or to an earlier paper in the same layer (BERT -> Transformer)
        if m['layer'] < n['layer'] or (m['layer'] == n['layer'] >= 1 and (m['year'] or 0) < (n['year'] or 0)): edges.add((a, r))
for n in nodes.values(): del n['refs']
union = get({'filter': 'cites:' + '|'.join(a for _, _, _, i in ROOTS for a in i), 'per_page': 1, 'select': 'id'})['meta']['count']
json.dump(dict(nodes=list(nodes.values()), edges=sorted(edges), union=union, queried=str(date.today())), open(DATA / 'roots_data.json', 'w'))
print(len(nodes), 'nodes', len(edges), 'edges', 'L1', len(l1), 'union', union)
