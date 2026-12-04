#!/usr/bin/env python3
"""build_site.py — the atlas as a standalone static site (for GitHub Pages) in site/.

Reads map/atlas/atlas.html (the page as published as an artifact: a fragment without <html>/<head>) and
map/atlas/data/*.json, writes site/index.html (a complete document with a credits footer) and copies the
data, the generator and the upstream licence. Run tools/make_atlas.py first. site/ is its own git
repository (Recursive-Emergence/riemann-proof-atlas, branch gh-pages); this script never touches .git."""
import os, re, shutil, json
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(HERE, 'map', 'atlas'); OUT = os.path.join(HERE, 'site')
REPO = 'https://github.com/Recursive-Emergence/riemann-proof-atlas'
os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)

page = open(os.path.join(SRC, 'atlas.html'), encoding='utf-8').read()
style = re.search(r'<style>\n(.*?)</style>', page, re.S).group(1)
fonts = re.search(r'<link rel="stylesheet" href="([^"]+)">', page).group(1)
body = page[page.index('<div class="wrap">'):]
ix = json.load(open(os.path.join(SRC, 'data', 'index.json'), encoding='utf-8'))
commit = ix['commit']

msg = "Opened from a local file, it needs a local web server: see map/STATUS.md."
assert body.count(msg) == 1
body = body.replace(msg, "If you opened this page as a local file, serve the folder with a local web server instead.")
foot = f"""  <footer class="foot">
    <p><b>Source.</b> Built from <a href="https://github.com/lsernau/grh-lean/tree/{commit}">lsernau/grh-lean at commit {commit[:7]}</a>,
    the short readable edition, prepared by Luke Sernau, of the Lean 4 proof of the Riemann hypothesis announced by Levent Alpöge in November 2026.
    Lean statements and authors' comments are quoted from that repository (Apache License 2.0). Every link in the picture is read from the kernel export of that proof.</p>
    <p><b>What is not from the source.</b> The colours, the short titles and the notes are a reading of the proof written by AI assistants (Claude). No expert has checked them,
    and they are not part of the proof. <a href="{REPO}">How this page is built</a>.</p>
  </footer>
"""
end = body.index('</div>\n\n<script src=')
body = body[:end] + foot + body[end:]
style += ("body { margin: 0; }\n[hidden] { display: none !important; }\n"
          ".foot { color: var(--muted); font-size: 12.5px; max-width: 120ch; } .foot p { margin: 0 0 6px; }\n"
          ".foot a { color: var(--accent); } .foot b { color: var(--fg); font-weight: 600; }\n")
desc = ("The whole short Lean proof of the Riemann hypothesis as one zoomable picture: 26,824 declarations as nested circles, "
        "each inside the result that owns it, with shared sub-proofs between the branches that use them.")
html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Riemann Proof Atlas</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="Riemann Proof Atlas">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="website">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{fonts}">
<style>
{style}</style>
</head>
<body>
{body}</body>
</html>
"""
open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(html)
open(os.path.join(OUT, '.nojekyll'), 'w').close()
keep = set()
for f in sorted(os.listdir(os.path.join(SRC, 'data'))):
    if f.endswith('.json'): shutil.copyfile(os.path.join(SRC, 'data', f), os.path.join(OUT, 'data', f)); keep.add(f)
for f in os.listdir(os.path.join(OUT, 'data')):
    if f not in keep: os.remove(os.path.join(OUT, 'data', f))
os.makedirs(os.path.join(OUT, 'tools'), exist_ok=True); os.makedirs(os.path.join(OUT, 'licenses'), exist_ok=True)
shutil.copyfile(os.path.join(HERE, 'tools', 'make_atlas.py'), os.path.join(OUT, 'tools', 'make_atlas.py'))
shutil.copyfile(os.path.join(HERE, 'tools', 'build_site.py'), os.path.join(OUT, 'tools', 'build_site.py'))
shutil.copyfile(os.path.join(HERE, 'grh-lean', 'LICENSE'), os.path.join(OUT, 'licenses', 'grh-lean-LICENSE'))
size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(OUT) if '.git' not in d.split(os.sep) for f in fs)
print(f'site/: index.html {len(html) // 1024} KB, {len(keep)} data files, {size // 1024 // 1024} MB in all')
