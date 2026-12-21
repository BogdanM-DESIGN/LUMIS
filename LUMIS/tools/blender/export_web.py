"""Convert Blender renders (tools/blender/out/*.png) into the site's WebP files.

    python tools/blender/export_web.py            # every render that exists
    python tools/blender/export_web.py --src DIR  # another folder of PNGs with the same names
"""
import argparse
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IMG = os.path.join(ROOT, 'img')

# render name -> (site name, widths)
MAP = {
    'hero-dining': ('lustra-hero-desktop', (2560, 1600)),
    'hero-dining-mobil': ('lustra-hero-mobil', (1200, 750)),
    'studio-trio': ('p-studio-trio', (1200, 600)),
    'studio-twist': ('p-studio-twist', (1200, 600)),
    'studio-ribbed': ('p-studio-ribbed', (1200, 600)),
    'studio-wave': ('p-studio-wave', (1200, 600)),
    'studio-twist-teracota': ('p-studio-twist-teracota', (1200, 600)),
    'studio-twist-seara': ('p-studio-twist-seara', (1200, 600)),
    'masa-twist': ('p-masa-twist', (1200, 600)),
    'masa-ribbed': ('p-masa-ribbed', (1200, 600)),
    'masa-wave': ('p-masa-wave', (1200, 600)),
    'masa-twist-seara': ('p-masa-twist-seara', (1200, 600)),
    'dining-trio-zi': ('i-dining-trio-zi', (1200, 600)),
    'dining-trio-seara': ('i-dining-trio-seara', (1200, 600)),
    'dining-ribbed-zi': ('i-dining-ribbed-zi', (1200, 600)),
    'living-wave-zi': ('i-living-wave-zi', (1200, 600)),
    'living-trio-seara': ('i-living-trio-seara', (1200, 600)),
    'dormitor-twist-zi': ('i-dormitor-twist-zi', (1200, 600)),
    'dormitor-twist-seara': ('i-dormitor-twist-seara', (1200, 600)),
    'k4000': ('i-k4000', (1200, 600)),
    'k5000': ('i-k5000', (1200, 600)),
}


def export(src):
    done = []
    for name, (site, widths) in MAP.items():
        p = os.path.join(src, f'{name}.png')
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert('RGB')
        for w in widths:
            h = round(im.height * w / im.width)
            out = im.resize((w, h), Image.LANCZOS) if w != im.width else im
            out.save(os.path.join(IMG, f'{site}-{w}.webp'), 'WEBP', quality=86, method=6)
        done.append(site)
    return done


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default=os.path.join(ROOT, 'tools', 'blender', 'out'))
    print(export(ap.parse_args().src))
