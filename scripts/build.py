"""Inline the data into the page templates and write the GitHub Pages files.
  docs/index.html        <- web/template.html       + data/tree.json        (ResNet tree)
  docs/roots/index.html  <- web/roots_template.html + data/roots_tree.json  (six foundations)
Pass "tree" or "roots" to build only one."""
import json, sys
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
def build(tree_file, template, out, extra=lambda t: {}):
    tree = json.loads((ROOT / 'data' / tree_file).read_text(encoding='utf-8'))
    html = (ROOT / 'web' / template).read_text(encoding='utf-8')
    sub = {'__DATA__': json.dumps(tree, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/'),
           '__N__': str(len(tree['nodes'])), '__X__': str(tree['extra']), **extra(tree)}
    for k, v in sub.items():
        assert html.count(k) == 1, (template, k, html.count(k)); html = html.replace(k, v)
    out = ROOT / out; out.parent.mkdir(parents=True, exist_ok=True); out.write_text(html, encoding='utf-8')
    print(out, len(html), 'bytes', len(tree['nodes']), 'nodes')
def roots_extra(t):
    tf = next(n for n in t['nodes'] if n['t'].startswith('Attention Is All'))
    roots = {n['id'] for n in t['nodes'] if n['l'] == 0}
    d = date.fromisoformat(t['queried'])
    return {'__UNION__': f"{t['union']:,}", '__TF__': str(sum(1 for a, b in t['edges'] if a == tf['id'] and b in roots)),
            '__DATE__': f"{d.day} {d.strftime('%b %Y')}"}
which = sys.argv[1:] or ['tree', 'roots']
if 'tree' in which: build('tree.json', 'template.html', 'docs/index.html')
if 'roots' in which: build('roots_tree.json', 'roots_template.html', 'docs/roots/index.html', roots_extra)
