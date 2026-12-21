"""Baked light -> the site's scene/ folder.

Denoises every lightmap with Open Image Denoise (the library ships with bpy), encodes it
as an sRGB WebP plus a linear scale, writes a full and a phone size, and one scene/house.json.

    python tools/blender/export_house.py            # everything that has been baked
"""
import argparse
import ctypes as C
import glob
import json
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(HERE, 'out', 'casa')
WEB = os.path.join(ROOT, 'scene')
ROOMS = ['salon', 'masa', 'pat', 'citit', 'afara']


class Denoiser:
    def __init__(self):
        import importlib.util
        lib = os.path.join(os.path.dirname(importlib.util.find_spec('bpy').origin), 'lib')
        self.o = o = C.CDLL(os.path.join(lib, 'libOpenImageDenoise.so.2'))
        o.oidnNewDevice.restype = C.c_void_p
        o.oidnNewFilter.restype = C.c_void_p
        o.oidnNewFilter.argtypes = [C.c_void_p, C.c_char_p]
        o.oidnSetSharedFilterImage.argtypes = [C.c_void_p, C.c_char_p, C.c_void_p, C.c_int] + [C.c_size_t] * 5
        o.oidnSetFilterBool.argtypes = [C.c_void_p, C.c_char_p, C.c_bool]
        o.oidnGetDeviceError.argtypes = [C.c_void_p, C.POINTER(C.c_char_p)]
        for f in ('oidnCommitDevice', 'oidnCommitFilter', 'oidnExecuteFilter', 'oidnReleaseFilter'):
            getattr(o, f).argtypes = [C.c_void_p]
        self.dev = o.oidnNewDevice(1)            # CPU
        o.oidnCommitDevice(self.dev)

    def __call__(self, a, albedo=None, normal=None):
        a = np.ascontiguousarray(a, dtype=np.float32)
        out = np.empty_like(a)
        h, w, _ = a.shape
        f = self.o.oidnNewFilter(self.dev, b'RT')      # Blender's build leaves out the RTLightmap weights
        imgs = [(b'color', a), (b'output', out)]
        if albedo is not None:            # clean guides keep neighbouring islands of the atlas apart
            albedo, normal = (np.ascontiguousarray(x, dtype=np.float32) for x in (np.clip(albedo, 0, 1), normal * 2 - 1))
            imgs += [(b'albedo', albedo), (b'normal', normal)]
            self.o.oidnSetFilterBool(f, b'cleanAux', True)
        for name, arr in imgs:
            self.o.oidnSetSharedFilterImage(f, name, arr.ctypes.data, 3, w, h, 0, 12, 12 * w)
        self.o.oidnSetFilterBool(f, b'hdr', True)
        self.o.oidnCommitFilter(f)
        self.o.oidnExecuteFilter(f)
        err = C.c_char_p()
        if self.o.oidnGetDeviceError(self.dev, C.byref(err)):
            raise RuntimeError(err.value)
        self.o.oidnReleaseFilter(f)
        return out


def clean(dn, a, al, no):
    """Light only -> denoised. Lamp light arrives through few paths (most texels hold no sample at all), so
    nothing may be thrown away as an outlier here: that would remove the light itself. Averaging 2 x 2 texels first gives
    the denoiser four times the samples; the full-size pass brings the contact shadows back."""
    import cv2
    h, w = a.shape[:2]
    box = lambda x: cv2.resize(x, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    soft = cv2.resize(np.maximum(dn(box(a), box(al), box(no)), 0), (w, h), interpolation=cv2.INTER_LINEAR)
    fine = np.maximum(dn(a, al, no), 0)
    return 0.5 * soft + 0.5 * fine


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def save(a, name, pct, quality, small=True):
    """a: linear, bottom row first (Blender). Returns the manifest entry."""
    a = np.flipud(a)
    peak = max(float(np.percentile(a.max(axis=2), pct)), 1e-6)
    # a little ordered noise hides 8-bit steps in the dark gradients
    n = (np.random.default_rng(1).random(a.shape[:2])[..., None] - 0.5) / 255
    im = Image.fromarray((np.clip(srgb(a / peak) + n, 0, 1) * 255 + 0.5).astype(np.uint8))
    im.save(os.path.join(WEB, f'{name}.webp'), 'WEBP', quality=quality, method=6)
    if small:
        im.resize((im.width // 2, im.height // 2), Image.BOX).save(os.path.join(WEB, f'{name}-s.webp'), 'WEBP', quality=quality, method=6)
    return dict(src=f'scene/{name}.webp', small=f'scene/{name}-s.webp' if small else None, scale=round(peak, 6))


def main(rooms):
    os.makedirs(WEB, exist_ok=True)
    dn = Denoiser()
    man_path = os.path.join(WEB, 'house.json')
    man = json.load(open(man_path)) if os.path.exists(man_path) else {'rooms': {}}
    for rid in rooms:
        meta_p = os.path.join(SRC, f'{rid}-meta.json')
        if not os.path.exists(meta_p):
            continue
        entry = json.load(open(meta_p))
        geo = os.path.join(SRC, f'{rid}.json')
        with open(geo) as f, open(os.path.join(WEB, f'{rid}.json'), 'w') as g:
            json.dump(json.load(f), g, separators=(',', ':'))
        entry['geometry'] = f'scene/{rid}.json'
        if rid == 'afara':
            with open(os.path.join(SRC, 'gradina.json')) as f, open(os.path.join(WEB, 'gradina.json'), 'w') as g:
                json.dump(json.load(f), g, separators=(',', ':'))
            entry['garden'] = 'scene/gradina.json'
        maps = {}
        ap, np_ = (os.path.join(SRC, f'{rid}-{k}.npy') for k in ('albedo', 'normal'))
        albedo, normal = np.load(ap).astype(np.float32), np.load(np_).astype(np.float32)
        half = lambda x: x.reshape(x.shape[0] // 2, 2, x.shape[1] // 2, 2, 3).mean((1, 3))
        for p in sorted(glob.glob(os.path.join(SRC, f'{rid}-*.npy'))):
            key = os.path.basename(p)[len(rid) + 1:-4]
            if key == 'normal' or (key == 'albedo' and rid != 'salon'):
                continue
            a = np.load(p).astype(np.float32)
            if key.startswith('shade'):
                a = 0.75 * np.maximum(dn(a), 0) + 0.25 * a          # keep the fine shading of the ribs
            elif key != 'albedo':
                al, no = (albedo, normal) if a.shape == albedo.shape else (half(albedo), half(normal))
                a = clean(dn, a, al, no) * al
            pct, q = (99.95, 90) if key.startswith('shade') else (100, 84) if key == 'albedo' else (99.6, 86)
            maps[key] = save(a, f'{rid}-{key}', pct, q)
            if key == 'shade-lamp':     # mean radiance of each lit shade: the browser uses it for reflections
                tiles = entry['shade']['tiles']
                w = a.shape[1] // tiles
                for i, lamp in enumerate(entry['lamps']):
                    lamp['glow'] = round(float(a[a.shape[0] // 3:, i * w:(i + 1) * w].mean()), 4)
            print(f"{rid}-{key:12s} {a.shape[1]}x{a.shape[0]} scale {maps[key]['scale']:.4f}  {os.path.getsize(os.path.join(WEB, f'{rid}-{key}.webp')) // 1024} KB")
        entry['maps'] = maps
        man['rooms'][rid] = entry
    json.dump(man, open(man_path, 'w'), indent=1)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--rooms', default=','.join(ROOMS))
    main(ap.parse_args().rooms.split(','))
