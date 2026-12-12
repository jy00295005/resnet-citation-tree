"""Inline data/tree.json into web/template.html and write docs/index.html (GitHub Pages)."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
tree=json.loads((ROOT/'data'/'tree.json').read_text(encoding='utf-8'))
html=(ROOT/'web'/'template.html').read_text(encoding='utf-8')
assert html.count('__DATA__')==1 and html.count('__N__')==1
data=json.dumps(tree,separators=(',',':'),ensure_ascii=False).replace('</','<\\/')
html=html.replace('__DATA__',data).replace('__N__',str(len(tree['nodes']))).replace('__X__',str(tree['extra']))
out=ROOT/'docs'/'index.html'; out.parent.mkdir(exist_ok=True)
out.write_text(html,encoding='utf-8')
print(out,len(html),'bytes',len(tree['nodes']),'nodes')
