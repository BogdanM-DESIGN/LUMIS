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
# name: (query, width, height, output widths)
JOBS = {
    'lustra-trio-zi': (TRIO, 1160, 1450, (1160, 640)),
    'lustra-trio-seara': (TRIO + '&lit=1', 1160, 1450, (1160, 640)),
    'lustra-twist-zi': ('lamps=twist', 1160, 1450, (1160, 640)),
    'lustra-twist-seara': ('lamps=twist&lit=1', 1160, 1450, (1160, 640)),
    'lustra-ribbed-zi': ('lamps=ribbed&rot=0.3', 1160, 1450, (1160, 640)),
    'lustra-ribbed-seara': ('lamps=ribbed&rot=0.3&lit=1', 1160, 1450, (1160, 640)),
    'lustra-wave-zi': ('lamps=wave&rot=0.6', 1160, 1450, (1160, 640)),
    'lustra-wave-seara': ('lamps=wave&rot=0.6&lit=1', 1160, 1450, (1160, 640)),
    'lustra-hero-desktop': (TRIO + '&lit=1&fov=30&cz=2100&ty=650&tx=-430&cx=-300&cy=760', 1920, 1100, (1920, 1280)),
    'lustra-hero-mobil': (TRIO + '&lit=1&fov=34&cz=2350&ty=420&cy=520', 1024, 1536, (1024, 640)),
}


async def main(names):
    exe = os.environ.get('CHROMIUM_PATH') or None
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=exe, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        for name in names:
            qs, w, h, widths = JOBS[name]
            pg = await b.new_page(viewport={'width': w, 'height': h})
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'http://localhost:8096/tools/randari-lustre.html?w={w}&h={h}&{qs}')
            await pg.wait_for_function('document.title=="done"', timeout=300000)
            png = await pg.screenshot()
            await pg.close()
            if errs:
                raise SystemExit(f'{name}: {errs}')
            im = Image.open(BytesIO(png)).convert('RGB')
            for ow in widths:
                oh = round(h * ow / w)
                (im if ow == w else im.resize((ow, oh), Image.LANCZOS)).save(ROOT / 'img' / f'{name}-{ow}.webp', quality=86, method=6)
            print(name)
        await b.close()


if __name__ == '__main__':
    asyncio.run(main(sys.argv[1:] or list(JOBS)))
