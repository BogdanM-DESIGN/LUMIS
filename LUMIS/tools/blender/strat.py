"""The parts of the site that move, photographed apart so they can: the hanging lamp of the first room (it sways when
the cord is pulled), the ceiling pull cord, and the light lab (one plaster wall; six lamps, each with its own light).

    python tools/blender/strat.py leagan        # sway: the first room without its lamp, and the lamp cut out
    python tools/blender/strat.py snur          # the pull cord's knob
    python tools/blender/strat.py perete lab    # the lab: wall, then lamps and their light
"""
import json
import math
import os
import sys

import bpy
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import decor as D  # noqa: E402
import developare as V  # noqa: E402
import foto as F  # noqa: E402

OUT, WEB = F.OUT, V.WEB
SWAY = {'landscape': (0.52, 0.80, 0.0, 0.36), 'portrait': (0.36, 0.83, 0.0, 0.53)}     # x0, x1, y0, y1 of the frame


def shot(path, samples, noise=0.02, alpha=False):
    r = F.sc.render
    r.film_transparent = alpha
    r.image_settings.media_type = 'MULTI_LAYER_IMAGE'
    r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
    r.image_settings.color_depth, r.image_settings.exr_codec = '16', 'ZIP'
    r.filepath = path
    F.sc.cycles.samples, F.sc.cycles.adaptive_threshold, F.sc.cycles.adaptive_min_samples = samples, noise, min(24, samples)
    bpy.ops.render.render(write_still=True)


def alpha_of(path):
    import OpenEXR
    for p in OpenEXR.File(path, separate_channels=True).parts:
        if 'ViewLayer.Combined.A' in p.channels:
            return np.asarray(p.channels['ViewLayer.Combined.A'].pixels, np.float32)


def only(names):
    """Only these objects are seen by the camera; everything else still lights them and shadows them."""
    for o in bpy.data.objects:
        if o.type in ('MESH', 'CURVE'):
            o.visible_camera = o.name.split('.')[0] in names


LAMP = {'abajur-sfera-twist', 'strung-lampa', 'snur', 'bec-sticla'}


def room(shape):
    """The first room with the parts of its lamp under known names."""
    w, h = F.SHAPES[shape]
    F.start(w, h)
    F.CURRENT.clear(); F.CURRENT.update(F.LOOKS['salon']); F.GROUP['now'] = 'lamp'
    real, parts = F.pendant, []

    def pendant(*a, **k):
        before = set(bpy.data.objects)
        r = real(*a, **k)
        parts.extend(o for o in bpy.data.objects if o not in before and o.type in ('MESH', 'CURVE'))
        return r
    F.pendant = pendant
    try:
        info = F.ROOMS['salon'](shape)
    finally:
        F.pendant = real
    return info, parts


def crop(shape):
    x0, x1, y0, y1 = SWAY[shape]
    r = F.sc.render
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x, r.border_max_y, r.border_min_y = x0, x1, 1 - y0, 1 - y1


def sway(shape, samples):
    info, parts = room(shape)
    crop(shape)
    for o in parts:
        o.visible_camera = False
    shot(os.path.join(OUT, f'salon-{shape}-fara.exr'), samples)
    names = {o.name for o in parts}
    for o in bpy.data.objects:
        if o.type in ('MESH', 'CURVE'):
            o.visible_camera = o.name in names
    shot(os.path.join(OUT, f'salon-{shape}-lampa.exr'), samples, alpha=True)
    develop_sway(shape)


def develop_sway(shape):
    look = F.LOOKS['salon']
    a, b, mix = look['dusk'], look['lamp'], look.get('mix', 1.0)
    ev, (la,), al, no, _ = V.read(os.path.join(OUT, f'salon-{shape}.exr'))
    ev, la = V.denoise(ev, al, no), V.denoise(la, al, no)
    e2, (l2,), al2, no2, _ = V.read(os.path.join(OUT, f'salon-{shape}-fara.exr'))
    e2, l2 = V.denoise(e2, al2, no2), V.denoise(l2, al2, no2)
    al_ = np.clip(alpha_of(os.path.join(OUT, f'salon-{shape}-lampa.exr')), 0, 1)
    h, w = ev.shape[:2]
    y0, x0 = round(SWAY[shape][2] * h), round(SWAY[shape][0] * w)
    ch, cw = e2.shape[:2]
    s = (slice(y0, y0 + ch), slice(x0, x0 + cw))
    for state, full, bare in (('stins', ev * a, e2 * a), ('aprins', ev * a * mix + la * b, e2 * a * mix + l2 * b)):
        done = V.grade(full, 1)
        im = full.copy(); im[s] = bare
        patch = V.grade(im, 1, glare_from=full)[s]
        if state == 'aprins':                 # the lamp's glare in the lens goes with the lamp: its own picture, added on top
            dec = lambda x: np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
            whole = dec(patch)
            halo = cv2.GaussianBlur(np.maximum(whole - dec(V.grade(im, 1)[s]), 0).astype(np.float32), (0, 0), 2.5)
            fade = lambda n, a, b: np.minimum(np.clip(np.arange(n) / (n * a + 1e-6), 0, 1), np.clip((n - 1 - np.arange(n)) / (n * b), 0, 1))
            m = np.outer(fade(ch, 0.12, 0.22), fade(cw, 0.22, 0.22)); m = m * m * (3 - 2 * m)
            halo = halo * m[..., None].astype(np.float32)
            patch = V.encode(np.maximum(whole - halo, 0))
            small = V.encode(cv2.resize(halo, (cw // 2, ch // 2), interpolation=cv2.INTER_AREA))
            save(small + (np.random.default_rng(3).random(small.shape) - 0.5) / 255, None, f'salon-{shape}-halou', 94)
        save(patch, None, f'salon-{shape}-fara-{state}')
        save(done[s], al_, f'salon-{shape}-lampa-{state}')
    info = json.load(open(os.path.join(OUT, f'salon-{shape}.json')))
    info['swing'] = dict(region=[x0 / w, y0 / h, cw / w, ch / h], pivot=info['pivot'])
    json.dump(info, open(os.path.join(OUT, f'salon-{shape}.json'), 'w'))


def save(rgb, a, name, q=88):
    from PIL import Image
    x = (np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8)
    if a is not None:
        # colour under the soft edge comes from the lamp, not from the wall behind it
        m = (a > 0.98).astype(np.uint8)
        far = cv2.erode(m, np.ones((3, 3)))
        fill = cv2.inpaint(x[..., ::-1].copy(), ((far == 0) & (cv2.dilate((a > 0).astype(np.uint8), np.ones((7, 7))) > 0)).astype(np.uint8), 3, cv2.INPAINT_TELEA)[..., ::-1]
        x = np.where(far[..., None] > 0, x, fill)
        x = np.concatenate([x, (a * 255 + 0.5).astype(np.uint8)[..., None]], -1)
    Image.fromarray(x).save(os.path.join(WEB, name + '.webp'), quality=q, method=5, exact=True)
    print(name, x.shape, os.path.getsize(os.path.join(WEB, name + '.webp')) // 1024, 'KB', flush=True)


# ----------------------------------------------------------------------------- the pull cord

def cord():
    F.start(120, 260)
    F.CURRENT.update(lamp=9.0, dusk=16.0)
    F.world('autumn_hockey_2k', 0.42, (0.17, 0.31, 0.80), turn=70)
    F.soft((1.2, -1.2, 0.4), (0, 0, 0), (0.9, 1.2), 2.2, (0.55, 0.68, 1.0))
    F.soft((-0.9, -1.4, 0.3), (0, 0, 0), (0.9, 1.2), 0.9, (0.50, 0.66, 1.0))
    F.soft((0.2, -1.2, 0.2), (0, 0, 0), (0.8, 0.8), 0.5, (1.0, 0.75, 0.5), 'lamp')      # the lit room
    k = F.soft((-0.50, -0.42, 0.10), (0, 0, 0), (0.24, 0.24), 0.75, F.KELVIN, 'lamp')            # Sfera, to its left
    k.visible_glossy = True
    wood = F.top_wood('floor.oak', size=0.30, sat=1.0, val=0.75, name='bob', rough=0.34)
    D.lathe(D.rounded([(0, -0.052), (0.007, -0.050), (0.0125, -0.040), (0.0135, -0.030), (0.0105, -0.012), (0.005, -0.002), (0.0022, 0), (0, 0)], 2), wood, (0, 0, 0), 64)
    F.wire([(0, 0, -0.004), (0, 0, 0.2)], 0.0011, D.once('snur', lambda: F._textile('#D9CDB6')), 'sfoara', smooth=False)
    F.shoot((0, -1.0, -0.019), 400, (0, 0, -0.02), stop=11)
    shot(os.path.join(OUT, 'snur.exr'), 128, alpha=True)
    ev, (la,), al, no, _ = V.read(os.path.join(OUT, 'snur.exr'))
    a = np.clip(alpha_of(os.path.join(OUT, 'snur.exr')), 0, 1)
    ev, la = V.denoise(ev, al, no), V.denoise(la, al, no)
    un = lambda x: x / np.maximum(a, 0.05)[..., None]
    print('snur', float(un(ev)[a > .9].mean()), float(un(la)[a > .9].mean()))
    k1, k2 = 0.055 / float(un(ev)[a > .9].mean()), 0.16 / float(un(la)[a > .9].mean())
    save(V.grade(un(ev) * k1, 3, grain=0, flat=True), a, 'snur-stins', 92)
    save(V.grade(un(ev) * k1 * 0.8 + un(la) * k2, 3, grain=0, flat=True), a, 'snur-aprins', 92)


# ----------------------------------------------------------------------------- the light lab

PPM = 1000                                              # pixels per metre of the cut-out lamps
LAB = {                                                 # parts: (shade, x, z) of each sphere, or a table lamp on its shelf
    'twist': [('twist', 0, 0)], 'ribbed': [('ribbed', 0, 0)], 'wave': [('wave', 0, 0)],
    'trio': [('ribbed', -0.062, 0.480), ('twist', 0.062, 0.240), ('wave', 0.0, 0.0)],
    'm-twist': 'twist', 'm-ribbed': 'ribbed'}
BOX = {'trio': (0.40, 1.60, 0.30), 'm': (0.62, 0.36, 0.10), 'one': (0.30, 1.30, 0.22)}      # width, height, how much lies below z = 0
GAIN = 9.0                                              # exposure of the lamp light, as in the first room
LIGHT = (4.0, 3.2)                                      # metres of wall in a light picture, lamp origin in the middle


def lab_box(k):
    return BOX['trio' if k == 'trio' else 'm' if k.startswith('m-') else 'one']


def lab_lamp(k):
    F.CURRENT.clear(); F.CURRENT.update(lamp=GAIN); F.GROUP['now'] = 'lamp'
    if k.startswith('m-'):
        F.table_lamp(LAB[k], 'monolit', 0, -0.17, 0, '#222120', 'lumina', watts=3.0, face=90, shine=2.3)
        w = F.top_wood('floor.oak', size=1.0, sat=0.85, val=0.42, name='polita')
        D.block((0.56, 0.24, 0.028), (0, -0.121, -0.0142), w, 0.004)
        return
    for kind, x, z in LAB[k]:
        F.pendant(kind, x, -0.30 + (0.05 if k == 'trio' and kind == 'wave' else 0), z, 3.2, watts=3.4 if k == 'trio' else 6.0, shine=2.3, spin={'ribbed': 0.2, 'twist': 0.9, 'wave': 0.4}[kind], rose=False)


def lab_camera(w, h, down):
    """Seen straight on from 3.6 m; the frame is `w` metres wide at the lamp."""
    F.start(round(w * PPM), round(h * PPM))
    return w, h, down


def develop_lamp(k):
    p = os.path.join(OUT, f'lab-{k}.exr')
    ev, (la,), al, no, _ = V.read(p)
    a = np.clip(alpha_of(p), 0, 1)
    ev, la = V.denoise(ev, al, no), V.denoise(la, al, no)
    un = lambda x: x / np.maximum(a, 0.05)[..., None]
    white = (a > 0.95) & (al.mean(-1) > 0.6)                     # the shade: as bright as in the unlit rooms
    e = 0.095 / float(un(ev)[white].mean())
    save(V.grade(un(ev) * e, 3, grain=0, flat=True), a, f'lab-{k}-stins', 90)
    save(V.grade(un(ev) * e * 0.6 + un(la) * GAIN, 3, grain=0, flat=True), a, f'lab-{k}-aprins', 90)


def lab_portraits(keys=tuple(LAB), samples=128):
    """The lamps themselves, cut out."""
    for k in keys:
        w, h, down = lab_box(k)
        F.start(round(w * PPM), round(h * PPM))
        F.world('autumn_hockey_2k', 0.85, (0.19, 0.32, 0.76), turn=200)
        lab_lamp(k)
        F.panel((-3, 0, -3), (6, 0, 0), (0, 0, 6), D.plaster('#8F8A80')).visible_camera = False
        F.soft((-2.4, -2.6, 1.2), (0, 0, 0), (1.4, 1.6), 9.0, (0.34, 0.53, 1.0))
        if not k.startswith('m-'):                                # a table under the lamp, out of the frame: what it sends back draws the ribs
            F.panel((-0.7, -1.0, -0.78), (1.4, 0, 0), (0, 1.0, 0), F.top_wood('floor.oak', size=1.0, sat=0.85, val=0.6, name='masa')).visible_camera = False
        d = 3.3
        lens = 36 * d / max(w, h)
        F.shoot((0, -0.30 - d, 0.10), lens, (0, -0.30, 0.10), stop=8, shift=(0, (h / 2 - down - 0.10) / max(w, h)))
        p = os.path.join(OUT, f'lab-{k}.exr')
        shot(p, samples, alpha=True)
        develop_lamp(k)


def lab():
    os.makedirs(WEB, exist_ok=True)
    lab_portraits()
    meta = {}
    for k in LAB:                                                 # their light on a white wall, without the lamp in the way
        w, h, down = lab_box(k)
        F.start(400, 320)
        lab_lamp(k)
        for o in bpy.data.objects:
            o.visible_camera = False
        F.panel((-LIGHT[0], 0, -LIGHT[1]), (2 * LIGHT[0], 0, 0), (0, 0, 2 * LIGHT[1]), D.paint('#FFFFFF', 0.9, 0.0))
        cd = bpy.data.cameras.new('drept'); cd.type, cd.ortho_scale = 'ORTHO', LIGHT[0]
        o = bpy.data.objects.new('drept', cd); F.sc.collection.objects.link(o)
        o.location, o.rotation_euler = (0, -2, 0), (math.radians(90), 0, 0); F.sc.camera = o
        p = os.path.join(OUT, f'lab-{k}-lumina.exr')
        shot(p, 400, 0.008)
        _, (la,), al, no, _ = V.read(p)
        la = V.denoise(la, np.full_like(al, 0.8), no)
        x = cv2.GaussianBlur(la @ np.array([0.2126, 0.7152, 0.0722], np.float32), (0, 0), 1.0)
        peak = float(x.max())
        enc = np.sqrt(x / peak)                                   # square root: the faint far light keeps its steps
        n = np.random.default_rng(1).random(enc.shape) - 0.5
        cv2.imwrite(os.path.join(WEB, f'lab-{k}-lumina.webp'), np.clip(enc * 255 + 0.5 + n * 0.9, 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 96])
        meta[k] = dict(box=[w, h, down], light=list(LIGHT), peak=round(peak, 5))
        print(k, meta[k], flush=True)
        json.dump(meta, open(os.path.join(OUT, 'lab.json'), 'w'))


def wall():
    """The bare plaster wall in grazing evening light, neutral grey: the page paints it."""
    F.start(2048, 1152)
    F.panel((-3, 0, -2), (6, 0, 0), (0, 0, 4), D.plaster('#8F8F8F', size=1.5, amount=1.4, bump=1.5))
    F.soft((-3.4, -1.0, 1.2), (0, 0, 0), (1.2, 1.6), 30.0, (1, 1, 1))
    F.soft((1.5, -3.5, 1.0), (0, 0, 0), (2.0, 2.0), 30.0, (1, 1, 1))
    F.shoot((0, -3.6, 0), 36 * 3.6 / 3.2, (0, 0, 0), stop=8)
    p = os.path.join(OUT, 'lab-perete.exr')
    shot(p, 96)
    ev, _, al, no, _ = V.read(p)
    x = V.denoise(ev, al, no).mean(-1)
    x = x / cv2.GaussianBlur(x, (0, 0), 160)                      # relief and stains only: the light is added in the page
    im = np.clip((1 + (x - 1) * 0.40) * 0.5, 0, 1)
    cv2.imwrite(os.path.join(WEB, 'lab-perete.webp'), (im * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 86])
    print('perete', im.std(), flush=True)


if __name__ == '__main__':
    os.makedirs(WEB, exist_ok=True)
    for job in sys.argv[1:]:
        if job == 'leagan':
            for s in SWAY:
                sway(s, 72)
        elif job == 'lab-lampi':
            lab_portraits()
        elif job == 'lab-dezvoltare':
            for k in LAB:
                develop_lamp(k)
        elif job == 'leagan-dezvoltare':
            for s in SWAY:
                develop_sway(s)
        else:
            {'snur': cord, 'lab': lab, 'perete': wall}[job]()
