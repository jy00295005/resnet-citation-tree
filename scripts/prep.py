import json,re,math,random
from collections import defaultdict,Counter
random.seed(7)
d=json.load(open('../data/data.json'))
N={n['id']:n for n in d['nodes']}
E=[tuple(e) for e in d['edges']]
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
cats=[('vl','Vision-language',r'transferable visual models|blip|vision-language|instruction tuning|segment any|sam 2'),
('llm','LLMs & language',r'language model|\bGPT|llama|chain-of-thought|retrieval-augmented|scaling laws|language understanding|foundation models|harmless|gemini|qwen|unified text-to-text|attention is all|self-attention with relative|text data|trained on code|transfer learning with a unified'),
('gen','Generative',r'\bgan|generative|diffusion|image-to-image|super-resolution|perceptual|cycle-consistent|conditional control|progressive growing'),
('graph','Graphs & 3D',r'graph|message passing|pointnet|point cloud|knowledge graphs|signed distance'),
('ssl','Self-supervised',r'contrastive|momentum contrast|masked autoencoders|bootstrap your own|dino|self-supervised|mean teachers|depth anything'),
('seg','Segmentation & medical',r'segment|u-net|unet|deeplab|v-net|nnu-net|scene parsing|atrous|medical|mask|radiology|healthcare|medicine|skin cancer|segformer|pancreas'),
('det','Object detection',r'yolo|r-cnn|detection|\bssd\b|detr|fcos|focal loss|pyramid network|intersection over union|pointpillars|voxelnet|path aggregation'),
('bb','Vision backbones',r'transformer|16x16|swin|densely|squeeze|mobilenet|efficientnet|xception|convnet|shufflenet|res2net|attention|eca-net|residual|augmentation|albumentations|relu|deep learning'),
('sci','Science & tools',r'.')]
def cat(t):
    for c,_,rx in cats:
        if re.search(rx,t,re.I): return c
for k in keep: N[k]['cat']='root' if k==ROOT else cat(N[k]['title'])
order=[c for c,_,_ in cats]
L1=[k for k in keep if N[k]['layer']==1]
cnt=Counter(N[k]['cat'] for k in L1)
# sectors by L1 count (min weight 1)
tot=sum(max(cnt[c],1) for c in order); ang={};a0=0
for c in order:
    w=max(cnt[c],1)/tot*2*math.pi; ang[c]=(a0,a0+w); a0+=w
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
    n=N[k]; out.append(dict(id=k,t=n['title'],y=n['year'],c=n['cites'],v=n.get('venue') or '',l=n['layer'],k=n['cat'],p=[round(x,2) for x in pos[k]],np=len(par[k])))
json.dump(dict(nodes=out,edges=sorted(E2),cats=[[c,l] for c,l,_ in cats]),open('../data/tree.json','w'),separators=(',',':'))
print(len(out),len(E2),cnt)
for c in order: print(c,[N[k]['title'][:40] for k in keep if N[k]['cat']==c][:6])
