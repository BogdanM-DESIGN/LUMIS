"""From light to photograph: denoise the two light groups of a render, balance them as one exposure, grade every
picture of the set the same way, and write the web files.

"stins" = the evening alone; "aprins" = the evening plus the lamp, same exposure, same white balance.
"""
import glob
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, 'out', 'foto')
WEB = os.path.join(ROOT, 'foto')
WIDTHS = {'landscape': (2560, 1920, 1280), 'portrait': (1200, 800), 'card': (1200, 800, 480)}


def read(path, groups=()):
    import OpenEXR
    ch = {}
    for p in OpenEXR.File(path, separate_channels=True).parts:
        ch.update(p.channels)
    get = lambda n, c: np.stack([np.asarray(ch[f'ViewLayer.{n}.{x}'].pixels, np.float32) for x in c], -1)
    lamps = [get(f'Combined_{g}', 'RGB') for g in groups] or [get('Combined_lamp', 'RGB')]
    out = [get('Combined_seara', 'RGB'), lamps, get('Denoising Albedo', 'RGB'), get('Denoising Normal', 'XYZ'), get('Depth', 'Z')[..., 0]]
    if 'petic' not in path:                       # parts that were rendered again
        for q in sorted(glob.glob(path[:-4] + '-petic*.exr')):
            x0, x1, y0, y1 = json.load(open(q[:-4] + '.json'))
            p = read(q, groups)
            assert p[0].shape[:2] == (y1 - y0, x1 - x0), (q, p[0].shape, (y1 - y0, x1 - x0))
            for i in (0, 2, 3, 4):
                out[i][y0:y1, x0:x1] = p[i]
            for a, b in zip(out[1], p[1]):
                a[y0:y1, x0:x1] = b
    return tuple(out)


_dn = None


def denoise(a, albedo, normal):
    global _dn
    if _dn is None:
        import curatare
        _dn = curatare.Denoiser()
    return np.maximum(_dn(np.nan_to_num(a), albedo, normal * 0.5 + 0.5), 0)


# AgX (Troy Sobotka; polynomial fit by Benjamin Wrensch): keeps detail and colour in bright shades, like film
IN = np.array([[0.842479062253094, 0.0784335999999992, 0.0792237451477643], [0.0423282422610123, 0.878468636469772, 0.0791661274605434], [0.0423756549057051, 0.0784336, 0.879142973793104]], np.float32)
BACK = np.linalg.inv(IN).astype(np.float32)


def agx(x, punch=1.0, sat=1.0):
    x = np.maximum(x @ IN.T, 1e-10)
    x = np.clip((np.log2(x) + 12.47393) / (4.026069 + 12.47393), 0, 1)
    y = 15.5 * x ** 6 - 40.14 * x ** 5 + 31.96 * x ** 4 - 6.868 * x ** 3 + 0.4298 * x ** 2 + 0.1191 * x - 0.00232
    y = np.power(np.maximum(y, 0), punch)
    l = (y @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    y = l + sat * (y - l)
    return np.clip(np.maximum(y @ BACK.T, 0) ** 2.2, 0, 1)


def encode(x):
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-9), 1 / 2.4) - 0.055)


def grade(lin, seed, grain=0.0065, glare_from=None, flat=False):
    """One look for the whole set: a little glare in the lens, film curve, cool shadows, warm lights, fall-off, grain."""
    import cv2
    h, w = lin.shape[:2]
    d = float(np.hypot(w, h))
    glare = np.zeros_like(lin)
    small = cv2.resize(np.minimum(lin if glare_from is None else glare_from, 6.0), (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    for s, k in ((0.004, 0.030), (0.016, 0.018), (0.055, 0.010)):
        glare += k * cv2.resize(cv2.GaussianBlur(small, (0, 0), s * d / 4), (w, h), interpolation=cv2.INTER_LINEAR)
    x = lin * 0.955 + glare
    if flat:                                 # a cut-out: no glare and no vignette of its own
        x = lin * 1.0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r2 = ((xx - w / 2) ** 2 + (yy - h / 2) ** 2) / (d / 2) ** 2
    if not flat:
        x = x * (1 / (1 + 0.42 * r2) ** 2)[..., None].astype(np.float32)
    y = agx(x, 1.12, 1.16)
    l = (y @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    sh = np.clip(1 - l / 0.18, 0, 1) ** 2
    y = y * (1 + sh * (np.array([-0.05, 0.0, 0.05], np.float32))) + sh * np.array([0.0006, 0.0010, 0.0017], np.float32)
    e = encode(np.clip(y, 0, 1))
    soft = cv2.GaussianBlur(e.astype(np.float32), (0, 0), 1.1)
    e = e + 0.28 * (e - soft)
    if grain:
        g = cv2.GaussianBlur(np.random.default_rng(seed).normal(0, 1, (h, w)).astype(np.float32), (0, 0), 0.62)
        g = g / g.std()
        e = e + (g * grain * (0.45 + 0.9 * np.sqrt(np.clip(e.mean(-1), 0, 1)) * (1 - e.mean(-1))))[..., None]
    return np.clip(e, 0, 1)


def develop(name, shape, look, web=False):
    import cv2
    ev, lamps, al, no, z = read(os.path.join(OUT, f'{name}-{shape}.exr'), look.get('groups', ()))
    al, no = np.clip(al, 0, 1), no
    ev, lamps = denoise(ev, al, no), [denoise(x, al, no) for x in lamps]
    lamp = sum(lamps)
    a, b = look.get('dusk', 1.0), look.get('lamp', 1.0)
    if 'calm' in look:                      # blue paint under blue light: less of it, as film would see it
        ev = ev * look['calm'] + (ev @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None] * (1 - look['calm'])
    pct = lambda x: [round(float(np.percentile(x.mean(-1), q)), 4) for q in (10, 50, 90, 99)]
    print(f'  {name} {shape}: evening {pct(ev * a)}  lamp {pct(lamp * b)}')
    off, on = grade(ev * a, 1), grade(ev * a * look.get('mix', 1.0) + lamp * b, 1)
    for state, im in (('stins', off), ('aprins', on)):
        im8 = (im[..., ::-1] * 255 + 0.5).astype(np.uint8)
        cv2.imwrite(os.path.join(OUT, f'{name}-{shape}-{state}.png'), im8, [cv2.IMWRITE_PNG_COMPRESSION, 1])
        if web:
            export(im8, f'{name}-{shape}-{state}', WIDTHS[shape])
    if len(lamps) > 1:                      # how much of the lamp light at each point comes from which room
        h, w = lamp.shape[:2]
        q = np.stack([cv2.resize(x.mean(-1), (w // 4, h // 4), interpolation=cv2.INTER_AREA) for x in lamps], -1) + 1e-7
        q = cv2.GaussianBlur(q, (0, 0), 1.2); q = q / q.sum(-1, keepdims=True)
        a = (q * 255 + 0.5).astype(np.uint8)
        # two pictures of three channels: a browser may alter colours under a transparent alpha
        for i, ch in ((1, (0, 1)), (2, (2, 3))):
            im = np.zeros((*a.shape[:2], 3), np.uint8); im[..., 2], im[..., 1] = a[..., ch[0]], a[..., ch[1]]
            cv2.imwrite(os.path.join(WEB if web else OUT, f'{name}-{shape}-camere{i}.webp'), im, [cv2.IMWRITE_WEBP_QUALITY, 92])
    if web and shape != 'card':
        inv = 1 / np.clip(z, 0.3, 60)
        lo, hi = np.percentile(inv, 1), np.percentile(inv, 99)
        dm = np.clip((inv - lo) / (hi - lo), 0, 1)
        h, w = dm.shape
        dm = cv2.GaussianBlur(cv2.dilate(cv2.resize(dm, (w // 6, h // 6), interpolation=cv2.INTER_AREA), np.ones((5, 5))), (0, 0), 2.2)
        cv2.imwrite(os.path.join(WEB, f'{name}-{shape}-adancime.webp'), (dm * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 90])


def manifest():
    """foto/foto.json: what the page needs to know about every room picture."""
    import cv2
    import foto
    man = {}
    for n in ('salon', 'masa', 'pat', 'citit', 'noapte'):
        for s in ('landscape', 'portrait'):
            p = os.path.join(OUT, f'{n}-{s}.json')
            if not os.path.exists(p) or not os.path.exists(os.path.join(WEB, f'{n}-{s}-stins-{WIDTHS[s][0]}.avif')):
                continue
            spots = json.load(open(p))
            w, h = foto.SHAPES[s]
            e = dict(w=w, h=h, widths=list(WIDTHS[s]), spots={k: v for k, v in spots.items() if k not in ('swing', 'pivot')})
            if 'lamp' in spots:
                e['focus'] = [round(min(0.9, spots['lamp'][0] + 0.02), 3), dict(salon=0.35, masa=0.02, pat=0.62, citit=0.9).get(n, 0.5)]   # what an ultrawide window keeps
            elif n == 'noapte':
                e['focus'] = [0.5, 0.58]
                (cx, cz), lens, shift = {'landscape': ((-0.55, 2.40), 42, 0.071), 'portrait': ((2.05, 2.40), 53, 0.175)}[s]
                d, m = 12.55, max(w, h)                       # the glass of the reading room's window, for the way out
                px = lambda x: round(0.5 + (x - cx) * lens / 36 / d * m / w, 4)
                py = lambda z: round(0.5 - ((z - cz) * lens / 36 / d - shift) * m / h, 4)
                e['window'] = [px(2.55 + 0.10), py(0.92 + 1.62 - 0.10), px(2.55 + 1.12 - 0.10), py(0.92 + 0.10)]
            if n == 'salon':                                 # the pull cord hangs in this room, drawn over the picture
                (cx, cy, cz), lens, shift = {'landscape': ((0.10, -3.60, 1.24), 40, -0.055), 'portrait': ((0.34, -4.30, 1.30), 50, -0.075)}[s]
                kx, ky, kz = foto.KNOB[s]
                d, m = ky - cy, max(w, h)
                e['ppm'] = round(lens / 36 * m / w / d, 4)
                e['spots']['knob'] = [round(0.5 + (kx - cx) * e['ppm'], 4), round(0.5 - ((kz - cz) * lens / 36 / d - shift) * m / h, 4)]
            if 'swing' in spots:
                e['swing'] = spots['swing']
            man.setdefault(n, {})[s] = e
    p = os.path.join(OUT, 'lab.json')
    if os.path.exists(p):
        man['lab'] = json.load(open(p))
    json.dump(man, open(os.path.join(WEB, 'foto.json'), 'w'), separators=(',', ':'))
    return man


def export(bgr, name, widths):
    import cv2
    from PIL import Image
    os.makedirs(WEB, exist_ok=True)
    h, w = bgr.shape[:2]
    for k in widths:
        if k > w:                                        # never upscaled
            continue
        im = bgr if k == w else cv2.resize(bgr, (k, round(h * k / w)), interpolation=cv2.INTER_AREA)
        p = Image.fromarray(im[..., ::-1])
        p.save(os.path.join(WEB, f'{name}-{k}.avif'), quality=80, speed=5)
        p.save(os.path.join(WEB, f'{name}-{k}.webp'), quality=88, method=5)
