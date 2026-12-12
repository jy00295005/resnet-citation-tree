import json,re,math,random,csv,sys
from pathlib import Path
DATA=Path(__file__).resolve().parent.parent/'data'
from collections import defaultdict,Counter
random.seed(7)
d=json.load(open(DATA/'data.json'))
N={n['id']:n for n in d['nodes']}
E=[tuple(e) for e in d['edges']]
# links missing from OpenAlex's reference lists but confirmed elsewhere (scripts/verify_refs.py)
XE=[(r['citing'],r['cited']) for r in csv.DictReader(open(DATA/'extra_edges.tsv',encoding='utf-8'),delimiter='\t')]
XE=[e for e in XE if e not in set(E)]; E+=XE
ROOT='W2194775991'
drop={k for k,n in N.items() if k!=ROOT and (n['year'] or 0)<2016}
drop|={k for k,n in N.items() if n['title'].lower().startswith(('imagenet classification','imagenet large scale'))}
# dedupe titles
norm=lambda t:re.sub(r'[^a-z0-9]','',t.lower())[:60]
best={};remap={}
for k,n in sorted(N.items(),key=lambda kv:(kv[1]['layer'],-kv[1]['cites'])):
    if k in drop: continue
    t=norm(n['title'])
    if t in best: remap[k]=best[t]; N[best[t]]['cites']=max(N[best[t]]['cites'],n['cites'])
    else: best[t]=k
keep=set(best.values())
E2=set()
for a,b in E:
    a=remap.get(a,a); b=remap.get(b,b)
    if a in keep and b in keep and a!=b and N[a]['layer']>N[b]['layer']: E2.add((a,b))
# nodes without parent edge → drop
has=set(a for a,b in E2)
keep={k for k in keep if k==ROOT or k in has}
E2={(a,b) for a,b in E2 if a in keep and b in keep}
# Categories and short display names are curated by hand in data/categories.tsv
# (one row per paper: id, cat, star, short). The order below sets the sector order
# around the trunk, so related areas sit next to each other.
cats=[('llm','LLMs & sequence models'),('vl','Multimodal & robotics'),('gen','Generative models'),
('ssl','Self-supervised'),('bb','Vision architectures'),('det','Object detection'),('seg','Segmentation'),
('sci','Science & medicine'),('graph','Graphs & 3D'),('tool','Training, tools & trust')]
CUR={r['id']:r for r in csv.DictReader(open(DATA/'categories.tsv',encoding='utf-8'),delimiter='\t')}
missing=[k for k in keep if k not in CUR]
if missing:
    for k in missing: print('UNCATEGORISED',k,N[k]['title'],file=sys.stderr)
    sys.exit('Add the papers above to data/categories.tsv')
valid={c for c,_ in cats}|{'root'}
for k in keep:
    assert CUR[k]['cat'] in valid, (k,CUR[k]['cat'])
    N[k]['cat']=CUR[k]['cat']; N[k]['short']=CUR[k]['short']; N[k]['star']=int(CUR[k]['star'])
order=[c for c,_ in cats]
L1=[k for k in keep if N[k]['layer']==1]
cnt=Counter(N[k]['cat'] for k in L1)
# sector width: layer-1 papers count fully, layer-2 papers partly, so areas that
# bloom mostly in layer 2 (LLMs, multimodal) still get room
c2=Counter(N[k]['cat'] for k in keep if N[k]['layer']==2)
wt={c:max(cnt[c]+0.35*c2[c],1) for c in order}
# sectors by L1 count (min weight 1)
tot=sum(wt.values()); ang={};a0=0
for c in order:
    w=wt[c]/tot*2*math.pi; ang[c]=(a0,a0+w); a0+=w
pos={ROOT:(0,0,0)}
theta={}
for c in order:
    ks=sorted([k for k in L1 if N[k]['cat']==c],key=lambda k:N[k]['year'])
    s,e=ang[c]
    for i,k in enumerate(ks):
        t=s+(i+.5)/len(ks)*(e-s); theta[k]=t
        r=26+random.uniform(-4,4); y=38+(N[k]['year']-2016)*2.2
        pos[k]=(r*math.cos(t),y,r*math.sin(t))
par=defaultdict(list)
for a,b in E2: par[a].append(b)
for k in keep:
    if N[k]['layer']!=2: continue
    ps=[p for p in par[k] if p in theta]
    sx=sum(math.cos(theta[p]) for p in ps); sy=sum(math.sin(theta[p]) for p in ps)
    t=math.atan2(sy,sx)+random.uniform(-.12,.12)
    conv=math.hypot(sx,sy)/max(len(ps),1)  # 1=all same direction
    r=30+38*conv+random.uniform(-5,5)
    y=78+(N[k]['year']-2016)*2.6+random.uniform(-3,3)
    pos[k]=(r*math.cos(t),y,r*math.sin(t))
out=[]
for k in keep:
    n=N[k]; out.append(dict(id=k,t=n['title'],y=n['year'],c=n['cites'],v=n.get('venue') or '',l=n['layer'],k=n['cat'],s=n['short'],st=n['star'],p=[round(x,2) for x in pos[k]],np=len(par[k])))
json.dump(dict(nodes=out,edges=sorted(E2),cats=[[c,l] for c,l in cats],extra=len([e for e in XE if e in E2])),open(DATA/'tree.json','w'),separators=(',',':'))
print(len(out),len(E2),cnt)
for c in order: print(c,[N[k]['title'][:40] for k in keep if N[k]['cat']==c][:6])
