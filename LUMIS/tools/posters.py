"""Pictures of the scenes, taken from the live 3D code itself so the page can swap one for the other unnoticed.
Used before the 3D loads, without WebGL and without JavaScript.

    python3 -m http.server 8080 &      # from the site folder
    python3 tools/posters.py           # all rooms, or: python3 tools/posters.py salon
"""
import io
import json
import os
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOMS = {'salon': 0, 'masa': 1, 'pat': 2, 'citit': 3, 'afara': 4}
SHOTS = {'landscape': (1920, 1200, 82), 'portrait': (1080, 2340, 80), 'ultrawide': (2560, 1080, 82)}

want = sys.argv[1:] or list(ROOMS)
SPOTS = os.path.join(ROOT, 'scene', 'posters.json')      # where the lamp and the cord are in each picture
spots = json.load(open(SPOTS)) if os.path.exists(SPOTS) else {}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH', '/usr/bin/google-chrome'),
                          args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
    for name, (w, h, q) in SHOTS.items():
        pg = b.new_page(viewport={'width': w, 'height': h})
        pg.goto('http://localhost:8080/tools/blender/vizor.html')
        pg.wait_for_function('window.READY || window.FAILED', timeout=300000)
        for r in want:
            for state, level in (('off', 0), ('on', 1)):
                pg.evaluate(f'window.show({ROOMS[r]}, {level})')
                pg.wait_for_timeout(2500)
                im = Image.open(io.BytesIO(pg.screenshot())).convert('RGB')
                out = os.path.join(ROOT, 'scene', f'poster-{r}-{name}-{state}.webp')
                im.save(out, 'WEBP', quality=q, method=6)
                if r != 'afara' and state == 'on':
                    at = pg.evaluate(f"[window.house.lampScreen('{r}'), {'window.house.knobScreen()' if r == 'salon' else 'null'}]")
                    spots.setdefault(r, {})[name] = {k: [round(v['x'] / w, 4), round(v['y'] / h, 4)] for k, v in zip(('lamp', 'knob'), at) if v}
                    json.dump(spots, open(SPOTS, 'w'), indent=1)
                print(os.path.basename(out), os.path.getsize(out) // 1024, 'KB', flush=True)
        pg.close()
    b.close()
