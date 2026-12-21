"""Puts the sample picture (pisica.png: "Chelsea" by Stefan van der Walt, CC0, from scikit-image)
onto the lithophane shade in the site's renders.

The renders were made with a mountain landscape on the shade. This script removes it and wraps
the new lithophane map around the same cylinder, lit (light through the wall, thin = bright)
or unlit (a faint white relief), keeping the render's own light falloff and layer-line texture.
The result is still a render, labelled as one on the site.

    python lampa/mostra/randari.py
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE.parent))
import geom  # noqa: E402
import litofanie  # noqa: E402

LITHO = geom.SPEC['shade']['shapes']['litho']
K = 0.85          # 1/mm: how fast light dims through the wall; renders, so tuned for a readable picture


def lithophane_map(src, mode='front'):
    with Image.open(src) as im:
        v = litofanie.litho_map(im.convert('RGB'), mode)
    return v.astype(np.float32) / 255.0                       # 1 = thinnest wall


def geometry(cyl, x0, x1, y0, y1):
    """Per pixel of the box: the map coordinates (u, v) and a coverage mask, for a cylinder seen
    from slightly above. cyl = (cx, R, top_y, top_bulge, bottom_y, bottom_bulge): the front edge of
    the top and bottom of the shade are half-ellipses, lowest in the middle."""
    cx, R, yt, bt, yb, bb = cyl
    xs = np.arange(x0, x1) + 0.5
    s = np.clip((xs - cx) / R, -0.999, 0.999)
    c = np.sqrt(1 - s * s)
    u = (0.5 + np.arcsin(s) / (2 * np.pi)) % 1.0
    top, bot = yt + bt * c, yb + bb * c
    ys = np.arange(y0, y1)[:, None] + 0.5
    v = (ys - top[None, :]) / (bot - top)[None, :]
    mask = np.clip(np.minimum(ys - top[None, :], bot[None, :] - ys) + 0.5, 0, 1)
    mask *= np.clip(np.minimum(xs - x0, x1 - xs) / 2.0, 0, 1)[None, :]
    return np.broadcast_to(u[None, :], v.shape), np.clip(v, 0, 1), mask.astype(np.float32)


def wrap(vmap, u, v):
    h, w = vmap.shape
    return cv2.remap(vmap, (u * (w - 1)).astype(np.float32), (v * (h - 1)).astype(np.float32),
                     cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def transmission(v):
    t = LITHO['t_min'] + (1 - v) * (LITHO['t_max'] - LITHO['t_min'])
    return np.exp(-K * (t - LITHO['t_min']))


def light_field(shade, clean_rows):
    """Smooth light (per colour) across the shade, measured on rows that show only sky."""
    a, b = clean_rows
    ref = shade[a:b].astype(np.float32)
    col = cv2.GaussianBlur(ref.mean(axis=0, keepdims=True), (0, 0), 6)[0]          # (W, 3) across
    rowm = ref.mean(axis=(1, 2))
    rowm = rowm / rowm.mean()
    n = shade.shape[0]
    gy = np.ones(n, np.float32)
    # measured profile inside the clean rows, held beyond them, with a gentle dimming to the bottom
    ys = np.arange(n)
    fit = np.polyfit(np.arange(a, b), rowm, 1)
    gy[:a] = np.polyval(fit, ys[:a])
    gy[a:b] = np.polyval(fit, ys[a:b])
    peak = np.polyval(fit, b)
    tail = ys[b:]
    gy[b:] = peak * (1 - 0.1 * ((tail - b) / max(1, n - b)) ** 1.5)
    return gy[:, None, None] * col[None, :, :]


def layer_lines(shade, clean_rows, n):
    a, b = clean_rows
    ref = cv2.cvtColor(shade[a:b], cv2.COLOR_BGR2GRAY).astype(np.float32)
    hp = ref - cv2.GaussianBlur(ref, (0, 0), 3)
    reps = int(np.ceil(n / hp.shape[0])) + 1
    tiled = np.concatenate([hp if k % 2 == 0 else hp[::-1] for k in range(reps)])[:n]
    return tiled


def recompose(img, cyl, clean_rows, vmap, lit, ref_v):
    cx, R, yt, bt, yb, bb = cyl
    x0, x1 = int(cx - R), int(np.ceil(cx + R))
    y0, y1 = int(yt) - 1, int(np.ceil(yb + bb)) + 2
    shade = img[y0:y1, x0:x1].copy()
    u, vv, mask = geometry(cyl, x0, x1, y0, y1)
    field = light_field(shade, clean_rows)
    v = cv2.GaussianBlur(wrap(vmap, u, vv), (0, 0), 0.8)
    lines = layer_lines(shade, clean_rows, y1 - y0)
    if lit:
        T = transmission(v) / transmission(np.float32(ref_v))
        # light that crosses more plastic comes out warmer: blue fades first, red last (BGR order)
        warm = np.stack([np.power(np.clip(T, 1e-4, None), e) for e in (1.45, 1.05, 0.85)], axis=-1)
        new = field * warm + lines[..., None] * 0.6 * np.clip(T[..., None], 0, 1)
    else:
        # unlit: the white wall, a whisper of the picture, and a soft relief lit from the upper left
        t = 1 - v
        gy = cv2.Sobel(t, cv2.CV_32F, 0, 1, ksize=3)
        gx = cv2.Sobel(t, cv2.CV_32F, 1, 0, ksize=3)
        relief = cv2.GaussianBlur(-(gy * 0.8 + gx * 0.4), (0, 0), 0.7)
        ref_t = 1 - ref_v
        new = field * (1 - 0.09 * (t - ref_t))[..., None] + (relief * 8)[..., None] + lines[..., None]
    out = shade.astype(np.float32) * (1 - mask[..., None]) + new * mask[..., None]
    img[y0:y1, x0:x1] = np.clip(out, 0, 255).astype(np.uint8)


# for each render: its largest size, whether the lamp is lit, the shade measured on the original
# (cx, R, top, top bulge, bottom, bottom bulge), the rows from the top of the shade that showed
# only sky in the old picture, and the widths the site uses
JOBS = [
    ('litofanie-seara', 1160, True, (580.0, 168.0, 433.0, 1.0, 937.0, 22.0), (12, 200), (1160, 640)),
    ('litofanie-zi', 1160, False, (580.0, 168.0, 433.0, 1.0, 937.0, 22.0), (12, 200), (1160, 640)),
    ('camera-seara-aprinsa', 1920, True, (1342.0, 161.0, 316.0, 1.0, 800.0, 24.0), (10, 170), (1920, 960)),
    ('pano-desktop', 1536, True, (629.0, 53.0, 552.0, 0.0, 711.0, 2.0), (4, 50), (1536, 960)),
    ('pano-mobil', 1024, True, (426.0, 51.0, 745.0, 0.0, 900.0, 2.0), (4, 50), (1024, 640)),
]


def save_sizes(img, stem, widths):
    for w in widths:
        h = round(img.shape[0] * w / img.shape[1])
        small = img if w == img.shape[1] else cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
        Image.fromarray(cv2.cvtColor(small, cv2.COLOR_BGR2RGB)).save(ROOT / 'img' / f'{stem}-{w}.webp', quality=86, method=6)


if __name__ == '__main__':
    src = HERE / 'pisica.png'
    vmap = lithophane_map(src)
    # the old sample's sky sat at about this value of the map; the light field was measured through it
    REF_V = 0.78
    Image.fromarray((vmap * 255).astype(np.uint8)).save(ROOT / 'img' / 'litofanie-mostra.webp', quality=90, method=6)
    orig = HERE / 'originale'
    orig.mkdir(exist_ok=True)
    for stem, size, lit, cyl, rows, widths in JOBS:
        keep = orig / f'{stem}-{size}.webp'
        if not keep.exists():
            keep.write_bytes((ROOT / 'img' / f'{stem}-{size}.webp').read_bytes())
        img = cv2.imread(str(keep))
        recompose(img, cyl, rows, vmap, lit, REF_V)
        save_sizes(img, stem, widths)
        print(stem)
