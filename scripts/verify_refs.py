"""Check which LLM papers in the tree cite "Attention Is All You Need" according to
Semantic Scholar, for the links OpenAlex's reference lists leave out.

For every layer-2 paper in the 'llm' category that has no link to the Transformer in
data/data.json, fetch its reference list from the Semantic Scholar Graph API and look
for the Transformer paper. Where Semantic Scholar holds no reference list for a paper, the reference list in the
paper's own arXiv HTML page is searched instead. Confirmed links go to data/extra_edges.tsv, which prep.py
merges. Raw responses are cached in data/raw/.
"""
import csv, html, json, re, sys, time, urllib.request, urllib.error
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'; RAW = DATA / 'raw'; RAW.mkdir(exist_ok=True)
ATT = 'W2626778328'
# OpenAlex id -> identifier Semantic Scholar understands (arXiv id or DOI of the same paper)
S2ID = {
 'W3030163527': 'arXiv:2005.14165',  # GPT-3
 'W4327810158': 'arXiv:2303.08774',  # GPT-4 Technical Report
 'W7133224126': 'arXiv:2201.11903',  # Chain-of-Thought
 'W4401306886': 'arXiv:2407.21783',  # The Llama 3 Herd of Models
 'W3098425262': 'arXiv:2005.11401',  # RAG
 'W3177813494': 'arXiv:2107.03374',  # Codex
 'W3001279689': 'arXiv:2001.08361',  # Scaling Laws
 'W3083410900': 'arXiv:2009.03300',  # MMLU
 'W4223908421': 'arXiv:2204.05862',  # RLHF assistant
 'W2789541106': 'arXiv:1803.02155',  # Relative position
 'W4389326242': 'arXiv:2312.00752',  # Mamba
 'W4310416691': 'arXiv:2211.14730',  # PatchTST
 'W3176923149': 'DOI:10.1186/s40537-021-00492-0',  # Text data augmentation
}
def get(pid):
    f = RAW / ('s2_refs_' + re.sub(r'[^A-Za-z0-9.]', '_', pid) + '.json')
    if f.exists(): return json.loads(f.read_text())
    out, off = [], 0
    while True:
        u = f'https://api.semanticscholar.org/graph/v1/paper/{pid}/references?fields=title,year,externalIds&limit=1000&offset={off}'
        for i in range(8):
            try:
                r = json.load(urllib.request.urlopen(u, timeout=60)); break
            except urllib.error.HTTPError as e:
                if e.code == 404: r = {'error': 404}; break
                time.sleep(4 + 4 * i)
        else: sys.exit('gave up on ' + pid)
        if 'error' in r: out = None; break
        out += r.get('data') or []
        if r.get('next') is None: break
        off = r['next']
    res = dict(id=pid, fetched=str(date.today()), refs=out)
    f.write_text(json.dumps(res)); time.sleep(1.5)
    return res
def arxiv_ref(aid):
    """The Transformer entry in the reference list of the paper's arXiv HTML page, or None."""
    f = RAW / f'arxiv_html_{aid}.html'
    if not f.exists() or not f.stat().st_size:
        rq = urllib.request.Request(f'https://arxiv.org/html/{aid}', headers={'User-Agent': 'citation-tree-check/1.0'})
        f.write_bytes(urllib.request.urlopen(rq, timeout=60).read()); time.sleep(3)
    t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', f.read_text(encoding='utf-8', errors='ignore'))))
    m = re.search(r'Vaswani[^\[\]]{0,200}?Attention is all you need[^\[\]]{0,80}?2017', t, re.I)
    v = re.search(re.escape(aid) + r'v\d+', t)
    return (m.group(0).strip(), v.group(0) if v else aid, date.fromtimestamp(f.stat().st_mtime)) if m else None
d = json.load(open(DATA / 'data.json')); N = {n['id']: n for n in d['nodes']}
have = {tuple(e) for e in d['edges']}
rows = []
for w, pid in S2ID.items():
    if (w, ATT) in have: continue
    r = get(pid)
    if r['refs'] is None: print('NOT FOUND', w, pid); continue
    hit = [x['citedPaper'] for x in r['refs'] if x.get('citedPaper') and re.fullmatch(r'attention is all you need\W*', (x['citedPaper'].get('title') or '').lower())]
    if not r['refs'] and pid.startswith('arXiv:'):
        a = arxiv_ref(pid[6:])
        print(('YES ' if a else 'no  '), 'arXiv HTML  ', N[w]['title'][:60])
        if a: rows.append(dict(citing=w, cited=ATT, citing_title=N[w]['title'], source='arXiv HTML reference list', query_id=a[1], evidence=a[0], checked=str(a[2])))
        continue
    print(('YES ' if hit else 'no  '), len(r['refs']), 'refs', N[w]['title'][:60])
    if hit:
        h = hit[0]
        rows.append(dict(citing=w, cited=ATT, citing_title=N[w]['title'], source='Semantic Scholar Graph API /references', query_id=pid,
                         evidence=f"{h.get('title')} ({h.get('year')}), S2 {h.get('paperId')}", checked=r['fetched']))
with open(DATA / 'extra_edges.tsv', 'w', newline='', encoding='utf-8') as f:
    wr = csv.DictWriter(f, fieldnames=['citing', 'cited', 'citing_title', 'source', 'query_id', 'evidence', 'checked'], delimiter='\t')
    wr.writeheader(); wr.writerows(rows)
print(len(rows), 'links written to data/extra_edges.tsv')
