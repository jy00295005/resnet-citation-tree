"""Clean, categorise and lay out the six-foundation tree. data/roots_data.json -> data/roots_tree.json.

Layout: the six foundations stand in a ring on the ground and rise in parallel. A layer-1
paper sits at the centre of the foundations it cites, so a paper citing one foundation is
in that pillar's own crown, and a paper citing several is pulled between them (the
Transformer cites five and lands near the middle). Layer-2 papers sit above their parents.
"""
import csv, json, math, random, re, sys
from collections import defaultdict
from pathlib import Path
random.seed(11)
DATA = Path(__file__).resolve().parent.parent / 'data'
d = json.load(open(DATA / 'roots_data.json'))
N = {n['id']: n for n in d['nodes']}
E = {tuple(e) for e in d['edges']}
tsv = lambda f: list(csv.DictReader(open(DATA / f, encoding='utf-8'), delimiter='\t'))
ok = lambda a, b: N[b]['layer'] < N[a]['layer'] or (N[b]['layer'] == N[a]['layer'] >= 1 and N[b]['year'] < N[a]['year'])
# links missing from OpenAlex but confirmed elsewhere (see scripts/verify_refs.py)
XE = {(r['citing'], r['cited']) for r in tsv('roots_extra_edges.tsv')}
XE = {(a, b) for a, b in XE if a in N and b in N and (a, b) not in E and ok(a, b)}
E |= XE
ROOTS = [n for n in d['nodes'] if n['layer'] == 0]
# reprints and records dated before the work they are said to cite
DROP = {'W2163605009', 'W2117539524', 'W2097117768', 'W1614298861'}
norm = lambda t: re.sub(r'[^a-z0-9]', '', t.lower())[:60]
best, remap = {}, {}
for k, n in sorted(N.items(), key=lambda kv: (kv[1]['layer'], -kv[1]['cites'])):
    if k in DROP: continue
    t = norm(n['title'])
    if t in best: remap[k] = best[t]; N[best[t]]['cites'] = max(N[best[t]]['cites'], n['cites'])
    else: best[t] = k
keep = set(best.values())
E2 = set()
for a, b in E:
    a, b = remap.get(a, a), remap.get(b, b)
    if a in keep and b in keep and a != b and ok(a, b): E2.add((a, b))
par = defaultdict(list)
for a, b in E2: par[a].append(b)
for _ in range(2):   # a paper must still hang from something in a lower layer
    keep = {k for k in keep if N[k]['layer'] == 0 or any(N[p]['layer'] < N[k]['layer'] and p in keep for p in par[k])}
E2 = {(a, b) for a, b in E2 if a in keep and b in keep}
par = defaultdict(list)
for a, b in E2: par[a].append(b)

cats = [('llm', 'Language models & NLP'), ('vl', 'Multimodal & robotics'), ('gen', 'Generative models'), ('ssl', 'Self-supervised'),
        ('bb', 'Vision architectures'), ('det', 'Object detection'), ('seg', 'Segmentation'), ('sci', 'Science & medicine'),
        ('graph', 'Graphs & 3D'), ('tool', 'Training, tools & trust')]
CUR = {r['id']: r for r in tsv('categories.tsv')}; CUR.update({r['id']: r for r in tsv('roots_categories.tsv')})
miss = [k for k in keep if k not in CUR]
if miss:
    for k in miss: print('UNCATEGORISED', k, N[k]['title'], file=sys.stderr)
    sys.exit('Add the papers above to data/roots_categories.tsv')
STAR = {'W2626778328', 'W2963341956', 'W3030163527', 'W4327810158', 'W4401306886', 'W3135367836', 'W3094502228', 'W3177828909', 'W4312933868', 'W2981852735'}
for k in keep:
    N[k]['cat'] = CUR[k]['cat']; N[k]['short'] = N[k].get('short') or CUR[k]['short']
    N[k]['star'] = int(N[k]['layer'] == 0 or k in STAR)

# ring order keeps the pairs with most shared citers next to each other
ORDER = ['w2v', 'att', 'bpe', 'ln', 'res', 'adam']; RING = 36
lo = min(r['citers'] for r in ROOTS); pos = {}; rxz = {}
for r in ROOTS:
    t = ORDER.index(r['root']) / 6 * 2 * math.pi
    rxz[r['id']] = (RING * math.cos(t), RING * math.sin(t), t); pos[r['id']] = (rxz[r['id']][0], 0, rxz[r['id']][1])
    r['w'] = round(math.sqrt(r['citers'] / lo), 2)      # pillar thickness: square root of citing works
xz = {}
for k in keep:
    n = N[k]
    if n['layer'] != 1: continue
    rs = [p for p in par[k] if p in rxz]
    if len(rs) == 1:   # this pillar's own crown: fanned out beyond the ring
        t = rxz[rs[0]][2] + random.uniform(-0.42, 0.42); r = RING + random.uniform(8, 30)
        x, z = r * math.cos(t), r * math.sin(t)
    else:
        x = sum(rxz[p][0] for p in rs) / len(rs) + random.uniform(-5, 5); z = sum(rxz[p][1] for p in rs) / len(rs) + random.uniform(-5, 5)
    xz[k] = (x, z); pos[k] = (x, 60 + (n['year'] - 2014) * 2.0 + random.uniform(-2, 2), z)
for k in keep:
    n = N[k]
    if n['layer'] != 2: continue
    ps = [p for p in par[k] if p in xz]
    mx = sum(xz[p][0] for p in ps) / len(ps); mz = sum(xz[p][1] for p in ps) / len(ps)
    t = random.uniform(0, 2 * math.pi); r = random.uniform(5, 15)
    pos[k] = (mx * 1.35 + r * math.cos(t), 108 + (n['year'] - 2016) * 2.6 + random.uniform(-3, 3), mz * 1.35 + r * math.sin(t))
out = []
for k in keep:
    n = N[k]; o = dict(id=k, t=n['title'], y=n['year'], c=n['cites'], v=n.get('venue') or '', l=n['layer'], k=n['cat'], s=n['short'], st=n['star'],
                       p=[round(x, 2) for x in pos[k]], np=len(par[k]))
    if n['layer'] == 0: o.update(w=n['w'], n=n['citers'])
    out.append(o)
json.dump(dict(nodes=out, edges=sorted(E2), cats=[list(c) for c in cats], union=d['union'], queried=d['queried'],
               extra=len([e for e in XE if e in E2]), top=48), open(DATA / 'roots_tree.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print(len(out), 'nodes', len(E2), 'edges', 'extra', len([e for e in XE if e in E2]))
for r in sorted(ROOTS, key=lambda r: r['year']): print(' ', r['short'], r['year'], r['citers'], 'w', r['w'], 'L1', sum(1 for k in keep if r['id'] in par[k]))
T = 'W2626778328'; print('Transformer cites roots:', [N[p]['short'] for p in par[T] if p in rxz], 'at', [round(v) for v in pos[T]])
print('papers citing the Transformer:', sum(1 for k in keep if T in par[k]))
