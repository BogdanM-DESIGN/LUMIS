"""Renders the pendant images for the site (img/lustra-*.webp) with tools/randari-lustre.html.

    python3 -m http.server 8096          # from LUMIS/, in another terminal
    python3 tools/randari_lustre.py [name ...]

Needs Playwright and Chromium (CHROMIUM_PATH). WebGL runs in software, so a big image takes a while.
Every image is a render: the site labels them as such.
"""
import asyncio
import os
import sys
from io import BytesIO
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
TRIO = 'lamps=ribbed,twist,wave'
# name: (query, width, height, output widths); names in INTERIOR use tools/randari-interior.html
INTERIOR = {
    'lustra-trio-living-zi': ('room=living&fov=36&cx=650&cy=260&cz=2350&tx=300&ty=110', 1600, 2000, (1600, 800)),
    'lustra-trio-living-seara': ('room=living&fov=36&cx=650&cy=260&cz=2350&tx=300&ty=110&lit=1&exp=1.45', 1600, 2000, (1600, 800)),
    'lustra-trio-dining-zi': ('room=dining&fov=36&cx=300&cy=150&cz=2750&ty=0', 1600, 2000, (1600, 800)),
    'lustra-twist-dormitor-zi': ('room=dormitor&lamps=twist&fill=1.8&lx=-250&fov=40&cx=600&cy=330&cz=1250&tx=-250&ty=280', 1600, 2000, (1600, 800)),
    'lustra-ribbed-dining-zi': ('room=dining&lamps=ribbed&fov=36&cx=250&cy=60&cz=2050&tx=0&ty=-170', 1600, 2000, (1600, 800)),
    'lustra-wave-living-zi': ('room=living&lamps=wave&fov=36&cx=650&cy=-40&cz=1550&tx=300&ty=-110', 1600, 2000, (1600, 800)),
    'lustra-k2700': ('room=dormitor&lamps=twist&lit=1&k=2700&lx=-250&fov=40&cx=600&cy=330&cz=1250&tx=-250&ty=280&exp=1.4', 1600, 2000, (1600, 800)),
    'lustra-k4000': ('room=dormitor&lamps=twist&lit=1&k=4000&lx=-250&fov=40&cx=600&cy=330&cz=1250&tx=-250&ty=280&exp=1.4', 1600, 2000, (1600, 800)),
    'lustra-k5000': ('room=dormitor&lamps=twist&lit=1&k=5000&lx=-250&fov=40&cx=600&cy=330&cz=1250&tx=-250&ty=280&exp=1.4', 1600, 2000, (1600, 800)),
    'lustra-hero-desktop': ('room=living&lit=1&exp=1.5&fov=30&cx=1300&cy=250&cz=3100&tx=-250&ty=130', 2560, 1440, (2560, 1600)),
    'lustra-hero-mobil': ('room=living&lit=1&exp=1.5&fov=38&cx=650&cy=260&cz=2500&ty=-30&tx=300', 1200, 1800, (1200, 750)),
}
JOBS = {
    'lustra-trio-zi': (TRIO, 1160, 1450, (1160, 640)),
    'lustra-trio-seara': (TRIO + '&lit=1', 1160, 1450, (1160, 640)),
    'lustra-twist-zi': ('lamps=twist', 1160, 1450, (1160, 640)),
    'lustra-twist-seara': ('lamps=twist&lit=1', 1160, 1450, (1160, 640)),
    'lustra-ribbed-zi': ('lamps=ribbed&rot=0.3', 1160, 1450, (1160, 640)),
    'lustra-ribbed-seara': ('lamps=ribbed&rot=0.3&lit=1', 1160, 1450, (1160, 640)),
    'lustra-wave-zi': ('lamps=wave&rot=0.6', 1160, 1450, (1160, 640)),
    'lustra-wave-seara': ('lamps=wave&rot=0.6&lit=1', 1160, 1450, (1160, 640)),
}


async def main(names):
    exe = os.environ.get('CHROMIUM_PATH') or None
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=exe, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        for name in names:
            page = 'randari-interior' if name in INTERIOR else 'randari-lustre'
            qs, w, h, widths = (INTERIOR if name in INTERIOR else JOBS)[name]
            pg = await b.new_page(viewport={'width': w, 'height': h})
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'http://localhost:8096/tools/{page}.html?w={w}&h={h}&{qs}')
            await pg.wait_for_function('document.title=="done"', timeout=900000)
            png = await pg.screenshot()
            await pg.close()
            if errs:
                raise SystemExit(f'{name}: {errs}')
            im = Image.open(BytesIO(png)).convert('RGB')
            for ow in widths:
                oh = round(h * ow / w)
                (im if ow == w else im.resize((ow, oh), Image.LANCZOS)).save(ROOT / 'img' / f'{name}-{ow}.webp', quality=88, method=6)
            print(name)
        await b.close()


if __name__ == '__main__':
    asyncio.run(main(sys.argv[1:] or list(INTERIOR) + [n for n in JOBS if 'hero' not in n]))
