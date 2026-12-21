"""Baked EXR lightmaps and exported GLB -> the site's scene/ folder and scene/house.json.

    python tools/blender/export_house.py --rooms hero
"""
import argparse
import json
import os
import subprocess

import numpy as np
import bpy
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(HERE, 'out', 'casa')
WEB = os.path.join(ROOT, 'scene')
EXPOSURE = 1.2

# per-room look, tuned against the Cycles posters
LOOK = {
    'hero': {'live': True, 'glow': 3.2, 'bulb': 14.0, 'ambient': 1.0},
}


def read_exr(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return np.flipud(a.reshape(h, w, 4)[:, :, :3])


def srgb_encode(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def write_map(arr, path, pct=99.7, quality=88):
    peak = float(np.percentile(arr.max(axis=2), pct)) or 1e-6
    img = Image.fromarray((srgb_encode(arr / peak) * 255 + 0.5).astype(np.uint8))
    img.save(path, 'WEBP', quality=quality, method=6)
    return peak


def main(rooms):
    os.makedirs(WEB, exist_ok=True)
    meta = json.load(open(os.path.join(SRC, 'meta.json')))
    man_path = os.path.join(WEB, 'house.json')
    man = json.load(open(man_path)) if os.path.exists(man_path) else {'exposure': EXPOSURE, 'rooms': {}}
    man['exposure'] = EXPOSURE
    for rid in rooms:
        m = meta[rid]
        maps = {}
        for kind in ('dusk', 'lamp', 'albedo'):
            p = os.path.join(SRC, f'{rid}-{kind}.exr')
            if not os.path.exists(p):
                continue
            arr = read_exr(p)
            out = os.path.join(WEB, f'{rid}-{kind}.webp')
            scale = 1.0 if kind == 'albedo' else write_map(arr, out)
            if kind == 'albedo':
                Image.fromarray((srgb_encode(arr) * 255 + 0.5).astype(np.uint8)).save(out, 'WEBP', quality=86, method=6)
            maps[kind] = {'src': f'scene/{rid}-{kind}.webp', 'scale': round(scale, 6)}
            print(rid, kind, 'scale', scale, os.path.getsize(out) // 1024, 'KB')
        for part in ('room', 'lamp'):
            subprocess.run(['node', os.path.join(ROOT, 'tools', 'vendor', 'optimize-glb.mjs'),
                            os.path.join(SRC, f'{rid}-{part}.glb'), os.path.join(WEB, f'{rid}-{part}.glb')], check=True, cwd=ROOT)
            print(rid, part, os.path.getsize(os.path.join(WEB, f'{rid}-{part}.glb')) // 1024, 'KB')
        W, D, H = m['size']
        man['rooms'][rid] = {
            'room': f'scene/{rid}-room.glb', 'lamp': f'scene/{rid}-lamp.glb', 'maps': maps,
            'lampPos': m['lamp'], 'pull': m['pull'], 'watts': m['watts'], 'ceiling': H, **LOOK.get(rid, {})
        }
    json.dump(man, open(man_path, 'w'), indent=1)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--rooms', default='hero')
    main(ap.parse_args().rooms.split(','))
