# ResNet citation tree

An interactive 3D particle tree of the papers that cite ResNet
(*Deep Residual Learning for Image Recognition*, He, Zhang, Ren & Sun, 2015)
and the papers that cite those. The root sits at the bottom; ResNet → Transformer → GPT is two hops.

**Live page:** https://jy00295005.github.io/resnet-citation-tree/

## Second page: six roots, one canopy

**Live page (after the next push):** https://jy00295005.github.io/resnet-citation-tree/roots/

Six foundation papers of large language models stand as six pillars of light: word2vec (2013),
attention (2014), Adam (2014), ResNet (2015), byte-pair encoding (2015) and layer normalization (2016).
They light up in publication order; the Transformer (2017) cites five of them and sits where their links meet.

| Step | Script | Output |
|---|---|---|
| Fetch two layers above each foundation | `scripts/fetch_roots.py` | `data/roots_data.json` |
| Clean, categorise, lay out | `scripts/prep_roots.py` | `data/roots_tree.json` |
| Inline the data into the page | `scripts/build.py roots` | `docs/roots/index.html` |

Categories for papers not in the first tree are in `data/roots_categories.tsv`; links missing from
OpenAlex but confirmed in Semantic Scholar or the paper's arXiv reference list are in `data/roots_extra_edges.tsv`.
Pillar thickness is the square root of the number of citing works (all OpenAlex records of a paper merged).

## How it is built

| Step | Script | Output |
|---|---|---|
| Fetch the two citation layers from OpenAlex | `scripts/fetch.py` | `data/data.json` |
| Clean, categorise, lay out in 3D | `scripts/prep.py` | `data/tree.json` |
| Inline the data into the page | `scripts/build.py` | `docs/index.html` |

- Layer 1 is the 45 most-cited works citing ResNet; layer 2 is the 7 most-cited works citing each of those. 156 papers, 517 citation links.
- Research areas and short display names are curated by hand in `data/categories.tsv`, one row per paper.
- OpenAlex's reference lists miss some links. `scripts/verify_refs.py` checks whether the LLM papers cite *Attention Is All You Need* in Semantic Scholar, or in the paper's own arXiv reference list when Semantic Scholar has none; the 9 confirmed links are in `data/extra_edges.tsv` with their source and date.
- The page is a single file using Three.js 0.160 from jsDelivr.

## Data

[OpenAlex](https://openalex.org) (CC0), queried 12 December 2026. Keeping only the most-cited
works at each step favours surveys and landmark papers, and OpenAlex reference lists are
incomplete, so some links are missing.

## Film

`video/` renders a 25-second film of the page. `docs/index.html?record` exposes
`window.__frame(ms)`, so headless Chrome can draw every frame at an exact time.

```
cd video && npm install
node render.mjs --name silent-1080p    # 1,500 frames at 60 fps -> out/silent-1080p.mp4
python3 music.py                       # original synthesised score -> out/score.wav
ffmpeg -i out/silent-1080p.mp4 -i out/score.wav -c:v copy -c:a aac -b:a 256k out/resnet-tree-1080p.mp4
```

The film's cues and the score share one beat grid (80 bpm, beats at 0.5 s + 0.75 s × n).
