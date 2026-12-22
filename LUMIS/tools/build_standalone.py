"""Builds ../LUMIS-deschide.html: the whole site in one file that opens with a double click (file://).

    python3 tools/build_standalone.py [output.html]

Browsers refuse to load separate module files from file://, so every module becomes a data: URL behind an
import map; images and fonts are inlined, each photograph in one size. The output is for showing the site, not for hosting: the folder stays the source
and the hosted version keeps its CSP headers (netlify.toml).
"""
import base64
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / 'LUMIS-deschide.html'
MIME = {'.webp': 'image/webp', '.avif': 'image/avif', '.png': 'image/png', '.jpg': 'image/jpeg', '.woff2': 'font/woff2',
        '.js': 'text/javascript', '.json': 'application/json'}


def data_url(path, text=None):
    raw = text.encode('utf-8') if text is not None else path.read_bytes()
    return f'data:{MIME[path.suffix]};base64,' + base64.b64encode(raw).decode('ascii')


def inline_assets(text):
    """img/..., foto/... and ../fonts/... references become data: URLs."""
    text = re.sub(r'(?<![\w/.])((?:img|foto)/[\w.-]+\.(?:webp|png|jpg))', lambda m: data_url(ROOT / m.group(1)), text)
    text = re.sub(r'url\(\.\./(foto/[\w.-]+\.webp)\)', lambda m: f'url({data_url(ROOT / m.group(1))})', text)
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

# files the page fetches while running. One picture size each, WebP, to keep the file small
files = {}
KEEP = {'landscape': '1920', 'portrait': '800', 'card': '800'}
for p in sorted((ROOT / 'foto').iterdir()):
    key, m = f'foto/{p.name}', re.match(r'(.+)-(landscape|portrait|card)-(stins|aprins)-(\d+)\.(avif|webp)$', p.name)
    if not m:
        files[key] = data_url(p)
    elif m.group(4) == KEEP[m.group(2)] and m.group(5) == 'webp':
        files[key] = data_url(p)
    elif m.group(2) != 'card':
        files[key] = f'=foto/{m.group(1)}-{m.group(2)}-{m.group(3)}-{KEEP[m.group(2)]}.webp'          # resolved in the page, not stored twice

html = (ROOT / 'index.html').read_text(encoding='utf-8')
css = re.sub(r'[^\n]*\.no-js \.scene\[data-room[^\n]*\n', '', (ROOT / 'css' / 'casa.css').read_text(encoding='utf-8'))
css = inline_assets(css)
html = re.sub(r'\s*<link rel="preload"[^>]*>', '', html)
# in one file every picture has one source
html = re.sub(r'\s*<source\b[^>]*>', '', html)
html = re.sub(r' (?:srcset|sizes)="[^"]*"', '', html)
html = re.sub(r'(foto/[\w-]+-(landscape|portrait|card)-(?:stins|aprins))-\d+\.webp', lambda m: f'{m.group(1)}-{KEEP[m.group(2)]}.webp', html)
html = html.replace('<link rel="stylesheet" href="css/casa.css">', f'<style>\n{css}\n</style>')
html = html.replace('<script src="js/start.js"></script>', f'<script>{(ROOT / "js" / "start.js").read_text(encoding="utf-8")}</script>')
html = inline_assets(html)                  # before the scripts go in: the names inside LUMIS_FILES must stay names
scripts = re.findall(r'<script type="module" src="(js/[\w./-]+)"></script>', html)
if not scripts:
    raise SystemExit('no module scripts found')
for i, src in enumerate(scripts):
    boot = f'<script type="module">import "{name[ROOT / src]}";</script>'
    if i == 0:
        boot = (f'<script type="importmap">{json.dumps({"imports": imports})}</script>\n'
                f'<script>window.LUMIS_FILES={json.dumps(files)};for(const k in LUMIS_FILES)if(LUMIS_FILES[k][0]==="=")LUMIS_FILES[k]=LUMIS_FILES[LUMIS_FILES[k].slice(1)];</script>\n') + boot
    html = html.replace(f'<script type="module" src="{src}"></script>', boot)
icon = base64.b64encode((ROOT / 'favicon.svg').read_bytes()).decode('ascii')
html = html.replace('href="favicon.svg"', f'href="data:image/svg+xml;base64,{icon}"')
left = re.findall(r'(?:src|href)="(?!data:|#|https?:|mailto:)[^"]+"', html)
if left:
    raise SystemExit(f'unresolved references: {left[:5]}')
OUT.write_text(html, encoding='utf-8')
print(f'{OUT}  {OUT.stat().st_size / 1e6:.1f} MB')
