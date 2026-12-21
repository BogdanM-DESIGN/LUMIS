"""Builds ../LUMIS-deschide.html: the whole site in one file that opens with a double click (file://).

    python3 tools/build_standalone.py [output.html]

Browsers refuse to load separate module files from file://, so every module becomes a data: URL behind an
import map; images, fonts, the baked light maps and the room geometry are inlined. The house uses its half-size
maps here to keep the file small. The output is for showing the site, not for hosting: the folder stays the source
and the hosted version keeps its CSP headers (netlify.toml).
"""
import base64
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / 'LUMIS-deschide.html'
MIME = {'.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.woff2': 'font/woff2',
        '.js': 'text/javascript', '.json': 'application/json'}


def data_url(path, text=None):
    raw = text.encode('utf-8') if text is not None else path.read_bytes()
    return f'data:{MIME[path.suffix]};base64,' + base64.b64encode(raw).decode('ascii')


def inline_assets(text):
    """img/..., scene/... and ../fonts/... references become data: URLs."""
    text = re.sub(r'(?<![\w/.])((?:img|scene)/[\w.-]+\.(?:webp|png|jpg))', lambda m: data_url(ROOT / m.group(1)), text)
    text = re.sub(r'url\(\.\./(scene/[\w.-]+\.webp)\)', lambda m: f'url({data_url(ROOT / m.group(1))})', text)
    return re.sub(r'url\((?:\.\./)?fonts/([\w.-]+\.woff2)\)', lambda m: f"url({data_url(ROOT / 'fonts' / m.group(1))})", text)


# every module under js/, js/casa/, data/ and vendor/ gets a bare name; relative imports are rewritten to those names
modules = sorted(p for d in ('js', 'js/casa', 'data', 'vendor') for p in (ROOT / d).glob('*.js') if p.name != 'start.js')
name = {p: 'lumis:' + p.relative_to(ROOT).as_posix() for p in modules}


def rewrite_imports(p, src):
    def to_bare(m):
        target = (p.parent / m.group(2)).resolve()
        if target not in name:
            raise SystemExit(f'{p.name}: import {m.group(2)} not found')
        return f'{m.group(1)}{name[target]}{m.group(3)}'
    return re.sub(r"""((?:from|import)\s*\(?\s*['"])(\.{1,2}/[^'"]+)(['"])""", to_bare, src)


imports = {}
for p in modules:
    src = p.read_text(encoding='utf-8')
    if p.parent.name != 'vendor':
        src = rewrite_imports(p, src)
        if p.parent.name != 'casa':          # js/casa asks LUMIS_FILES (below) for its files
            src = inline_assets(src)
    imports[name[p]] = data_url(p, src)

# files the house fetches while running
files = {'data/scenes.json': data_url(ROOT / 'data' / 'scenes.json')}
for p in sorted((ROOT / 'scene').iterdir()):
    key = f'scene/{p.name}'
    if p.suffix not in MIME or p.stem.endswith('-s'):
        continue
    if p.name.startswith('poster-') and '-landscape-' not in p.name:
        q = p.with_name(re.sub(r'-(portrait|ultrawide)-', '-landscape-', p.name))
        files[key] = f'={"scene/" + q.name}'                 # resolved in the page, not stored twice
        continue
    half = p.with_name(f'{p.stem}-s{p.suffix}')
    files[key] = data_url(half if half.exists() else p)
    if half.exists():
        files[f'scene/{half.name}'] = f'={key}'

html = (ROOT / 'index.html').read_text(encoding='utf-8')
css = inline_assets((ROOT / 'css' / 'casa.css').read_text(encoding='utf-8'))
html = re.sub(r'\s*<link rel="preload"[^>]*>', '', html)
html = html.replace('<link rel="stylesheet" href="css/casa.css">', f'<style>\n{css}\n</style>')
html = html.replace('<script src="js/start.js"></script>', f'<script>{(ROOT / "js" / "start.js").read_text(encoding="utf-8")}</script>')
scripts = re.findall(r'<script type="module" src="(js/[\w./-]+)"></script>', html)
if not scripts:
    raise SystemExit('no module scripts found')
for i, src in enumerate(scripts):
    boot = f'<script type="module">import "{name[ROOT / src]}";</script>'
    if i == 0:
        boot = (f'<script type="importmap">{json.dumps({"imports": imports})}</script>\n'
                f'<script>window.LUMIS_FILES={json.dumps(files)};for(const k in LUMIS_FILES)if(LUMIS_FILES[k][0]==="=")LUMIS_FILES[k]=LUMIS_FILES[LUMIS_FILES[k].slice(1)];</script>\n') + boot
    html = html.replace(f'<script type="module" src="{src}"></script>', boot)
html = inline_assets(html)
left = re.findall(r'(?:src|href)="(?!data:|#|https?:|mailto:)[^"]+"', html)
if left:
    raise SystemExit(f'unresolved references: {left[:5]}')
OUT.write_text(html, encoding='utf-8')
print(f'{OUT}  {OUT.stat().st_size / 1e6:.1f} MB')
