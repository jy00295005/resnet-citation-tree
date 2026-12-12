import json, urllib.request, urllib.parse, time, re
B="https://api.openalex.org/works"
SEL="id,display_name,publication_year,cited_by_count,primary_topic,referenced_works,primary_location"
def get(params):
    u=B+"?"+urllib.parse.urlencode(params)
    for i in range(4):
        try: return json.load(urllib.request.urlopen(u,timeout=60))
        except Exception as e: time.sleep(2)
    raise
def short(w): return w.split('/')[-1]
ROOT="W2194775991"; ALT="W2949650786"
nodes={}; edges=set()
def add(r,layer):
    k=short(r['id'])
    if k in nodes: nodes[k]['layer']=min(nodes[k]['layer'],layer); return k
    pt=r.get('primary_topic') or {}
    src=((r.get('primary_location') or {}).get('source') or {}).get('display_name')
    nodes[k]=dict(id=k,title=r['display_name'],year=r['publication_year'],cites=r['cited_by_count'],
      field=(pt.get('field') or {}).get('display_name','Other'),topic=pt.get('display_name',''),
      venue=src,layer=layer,refs=[short(x) for x in r.get('referenced_works',[])])
    return k
root=get({"filter":f"openalex_id:{ROOT}","select":SEL})['results'][0]; add(root,0)
L1=get({"filter":f"cites:{ROOT}|{ALT},publication_year:2015-2026","sort":"cited_by_count:desc","per_page":45,"select":SEL})['results']
l1=[add(r,1) for r in L1]
for k in l1: edges.add((k,ROOT))
for i,k in enumerate(l1):
    rs=get({"filter":f"cites:{k}","sort":"cited_by_count:desc","per_page":7,"select":SEL})['results']
    for r in rs:
        c=add(r,2)
        if nodes[c]['layer']==2: edges.add((c,k))
    print(i,nodes[k]['title'][:50],len(rs),flush=True)
# cross edges: any node citing any other node in set
ids=set(nodes)
for a,n in nodes.items():
    for r in n['refs']:
        if r==ALT: r=ROOT
        if r in ids and r!=a and nodes[r]['layer']<n['layer']: edges.add((a,r))
for n in nodes.values(): del n['refs']
json.dump(dict(nodes=list(nodes.values()),edges=[list(e) for e in edges]),open('../data/data.json','w'))
print(len(nodes),len(edges))
