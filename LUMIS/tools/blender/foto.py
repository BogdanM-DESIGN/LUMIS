"""Interior photographs of the LUMIS lamps, path-traced in Blender Cycles.

The lamps are the CAD meshes that get printed (lampa/geom.py, lampa/lustra.py); the rooms are scanned CC0 furniture
and surfaces (decor.py). One render gives both states of a picture from exactly the same camera: Cycles keeps the
evening light and the lamp light apart (light groups), and `develop` grades them into the "stins" and "aprins" photo.

These are renders and are labelled as such on the site.

    python tools/blender/foto.py salon --size 960 --samples 24           # draft
    python tools/blender/foto.py salon --shape portrait
    python tools/blender/foto.py salon --develop                         # grade an existing render again
"""
import argparse
import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, 'lampa')]
import geom  # noqa: E402
import lustra  # noqa: E402
import decor as D  # noqa: E402
from decor import block, lathe, linen, mesh, model, paint, panel, plaster, rounded, scan, tune, wire  # noqa: E402
import abajur  # noqa: E402  (the CAD shapes as clean grids)

OUT = os.path.join(HERE, 'out', 'foto')
MM = 0.001
SHAPES = {'landscape': (2560, 1440), 'portrait': (1200, 2400), 'card': (1200, 1500)}
sc = None


# ----------------------------------------------------------------------------- the lamps, exactly as in CAD

def pla(hexs, rough=0.42, name=None):
    """Printed PLA: matte with a faint satin sheen across the 0.2 mm layers."""
    key = name or f'pla-{hexs}'

    def make():
        n = D.Nodes(key)
        c = n.n('TexCoord')
        w = n.n('TexWave'); w.wave_type, w.bands_direction = 'BANDS', 'Z'
        w.inputs['Scale'].default_value = 1 / (0.0002 * 2 * math.pi) * 0.3183 * math.pi   # one band per 0.2 mm layer
        n.link(c.outputs['Object'], w.inputs['Vector'])
        b = n.n('Bump'); b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = 0.25, 0.00003
        n.link(w.outputs[1], b.inputs['Height'])
        p = n.principled(Base_Color=D.srgb(hexs), Roughness=rough, Specular_IOR_Level=0.45)
        n.link(b.outputs[0], p.inputs['Normal'])
        return n.finish(p)
    return D.once(key, make)


def trimesh_ob(tm, m, loc, spin=0.0, name='piesa', sharp=35):
    ob = mesh(name, tm.vertices * MM, tm.faces, m, sharp=sharp)
    ob.location, ob.rotation_euler = loc, (0, 0, spin)
    return ob


GROUP = dict(now='lamp')              # which light group the next lamp belongs to
SHINE = 2.3                           # how bright a lit shade is on the picture, before the film curve
CURRENT = dict(lamp=1.0)              # the look of the room being photographed


def seen_of(key, watts, shine=None):
    a = np.load(os.path.join(OUT, f'abajur-{key}.npy'))[..., 0]
    return (shine or SHINE) / (CURRENT.get('lamp', 1.0) * watts * float(np.percentile(a[a.shape[0] // 4:], 60)))


def shade_ob(key, V, F, UV, loc, spin, strength, seen):
    """The shade. What leaves its surface when lit was measured once by `measure` (light through the real wall from the
    real source); here it shines by that map, so the room gets clean light. `seen`: the camera's exposure of the bright
    shade against the room, as when a photographer merges a second, shorter exposure."""
    n = D.Nodes(f'abajur-{key}')
    uv = n.n('UVMap')
    t = n.n('TexImage'); t.image = radiance(key); t.interpolation = 'Cubic'
    n.link(uv.outputs[0], t.inputs['Vector'])
    p = n.principled(Base_Color=(0.86, 0.84, 0.80), Roughness=0.45, Specular_IOR_Level=0.4)
    lp = n.n('LightPath')
    e = n.n('Emission'); n.link(n.mix('MULTIPLY', 1.0, t.outputs[0], KELVIN), e.inputs['Color'])
    n.link(n.math('MULTIPLY', n.math('ADD', n.math('MULTIPLY', lp.outputs['Is Camera Ray'], seen - 1), 1.0), strength), e.inputs['Strength'])
    # the inside only shines: its own reflections are already in the measured map
    dark = n.n('BsdfDiffuse'); dark.inputs['Color'].default_value = (0, 0, 0, 1)
    sx = n.n('SeparateXYZ'); n.link(uv.outputs[0], sx.inputs[0])
    mx = n.n('MixShader'); n.link(n.math('GREATER_THAN', sx.outputs[1], 0.2475), mx.inputs[0])
    n.link(dark.outputs[0], mx.inputs[1]); n.link(p.outputs[0], mx.inputs[2])
    a = n.n('AddShader'); n.link(mx.outputs[0], a.inputs[0]); n.link(e.outputs[0], a.inputs[1])
    m = n.finish(a)
    m.cycles.emission_sampling = 'FRONT_BACK'
    ob = mesh(f'abajur-{key}', V, F, m, uv=UV)
    ob.location, ob.rotation_euler, ob.lightgroup = loc, (0, 0, spin), GROUP['now']
    return ob


def radiance(key):
    p = os.path.join(OUT, f'abajur-{key}.npy')
    a = np.load(p)
    im = bpy.data.images.get(f'rad-{key}')
    if not im:
        h, w = a.shape[:2]
        im = bpy.data.images.new(f'rad-{key}', w, h, float_buffer=True)
        im.colorspace_settings.name = 'Linear Rec.709'
        px = np.ones((h, w, 4), np.float32); px[..., :3] = a[..., :3]
        im.pixels.foreach_set(px.ravel()); im.update()
        im.pack()
    return im


KELVIN = (1.0, 0.67, 0.37)            # a 2700 K lamp photographed with the white balance set for the evening


def bulb_light(loc, watts, r, shade):
    """The bulb's own light through the openings of the shade; the shade itself already shines by its map."""
    ld = bpy.data.lights.new('bec', 'POINT')
    ld.energy, ld.shadow_soft_size, ld.color = watts, r, KELVIN
    ob = bpy.data.objects.new('bec', ld)
    ob.location = loc
    sc.collection.objects.link(ob)
    ob.lightgroup = GROUP['now']
    c = bpy.data.collections.new('nu-abajurul')
    c.objects.link(shade)
    ob.light_linking.receiver_collection = c
    c.collection_objects[0].light_linking.link_state = 'EXCLUDE'
    ob.visible_camera = False
    return ob


def pendant(kind, x, y, z, ceiling, watts=6.0, shine=None, size='m', spin=0.6, collar='#C9AE7C', cord='#161616', canopy='#F3F0EB', rose=True):
    """Sfera: printed shade, printed collar, a bought E27 cord set with a textile cord. (x, y, z) is the lower rim."""
    V, F, UV = shell_grid(kind, size=size)
    seen = seen_of(f'sfera-{kind}', watts, shine)
    sh = shade_ob(f'sfera-{kind}', V, F, UV, (x, y, z), spin, watts, seen)
    P, (t0, t1) = lustra.P, lustra.theta_range()
    h = P['sizes'][size] * (math.cos(t0) - math.cos(t1)) * MM
    r = (P['top_opening_r'] * lustra.scale_of(size) + P['collar']['flange']) * MM
    t = P['collar']['thickness'] * MM
    lathe([(0.021, 0), (0.021, t), (r - 0.0012, t), (r, t - 0.0012), (r, 0), (0.021, 0)], pla(collar), (x, y, z + h), 128)
    hold = paint('#141312', 0.45, 0.05)
    lathe(rounded([(0, 0.048), (0.008, 0.048), (0.0165, 0.045), (0.0205, 0.038), (0.0205, -0.052), (0.018, -0.055), (0, -0.055)], 1), hold, (x, y, z + h + 0.012), 64)
    top = z + h + 0.058
    textile = D.once('snur', lambda: _textile(cord))
    wire([(x, y, top - 0.004), (x + 0.0008, y, top + (ceiling - top) * 0.3), (x - 0.0006, y, top + (ceiling - top) * 0.7), (x, y, ceiling)], 0.0032, textile, 'snur')
    # E27 LED bulb, opal glass
    cz = z + h + 0.012 - 0.055
    n = D.Nodes('bec-opal') if 'bec-opal' not in D._mat else None
    if n:
        e = n.n('Emission'); e.inputs['Color'].default_value = (*KELVIN, 1); lp = n.n('LightPath')
        n.link(n.math('MULTIPLY', lp.outputs['Is Camera Ray'], 2.2 * SHINE / CURRENT.get('lamp', 1.0)), e.inputs['Strength'])
        a = n.n('AddShader'); p = n.principled(Base_Color=(0.85, 0.85, 0.84), Roughness=0.25)
        n.link(p.outputs[0], a.inputs[0]); n.link(e.outputs[0], a.inputs[1])
        D._mat['bec-opal'] = n.finish(a)
        D._mat['bec-opal'].cycles.emission_sampling = 'NONE'
    b = lathe(rounded([(0, -0.092), (0.018, -0.088), (0.029, -0.068), (0.030, -0.052), (0.021, -0.026), (0.0145, -0.012), (0.0140, 0.0)], 2), D._mat['bec-opal'], (x, y, cz), 64)
    b.lightgroup = GROUP['now']
    b.visible_shadow = False
    bulb_light((x, y, cz - 0.058), watts, 0.026, sh)
    if rose:
        lathe([(0, 0), (0.060, 0), (0.060, 0.03), (0, 0.03)], pla(canopy), (x, y, ceiling - 0.03), 96)
    return dict(centre=(x, y, z + h / 2), top=(x, y, ceiling), r=0.10)


def _textile(c):
    n = D.Nodes('snur')
    co = n.n('TexCoord')
    w = n.n('TexWave'); w.inputs['Scale'].default_value, w.inputs['Distortion'].default_value = 260, 1.5
    w.bands_direction = 'DIAGONAL'
    n.link(co.outputs['Object'], w.inputs['Vector'])
    b = n.n('Bump'); b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = 0.6, 0.0004
    n.link(w.outputs[1], b.inputs['Height'])
    p = n.principled(Base_Color=D.srgb(c), Roughness=0.9, Specular_IOR_Level=0.2, Sheen_Weight=0.3)
    n.link(b.outputs[0], p.inputs['Normal'])
    return n.finish(p)


def table_lamp(kind, base, x, y, z, colour, ring, watts=3.0, shine=None, spin=0.4, face=-90):
    """Wave / Twist / Ribbed / Litofanie: printed shade and base from geom.py, the USB cable leaves at `face` degrees."""
    litho = kind == 'litho'
    V, F, UV = litho_grid() if litho else shell_grid(kind, table=True)
    turn = math.radians(face - 90) if not litho else math.radians(0)
    key = 'litofanie' if litho else f'masa-{kind}'
    seen = seen_of(key, watts, shine)
    sh = shade_ob(key, V, F, UV, (x, y, z), spin, watts, seen)
    trimesh_ob(geom.base(base), pla(colour), (x, y, z), turn, 'soclu')
    trimesh_ob(geom.bottom_plate(base), pla('#1B1A19'), (x, y, z), turn, 'capac')
    rm = pla('#CDB68C') if ring == 'champagne' else _light_ring(watts, seen)
    r = trimesh_ob(geom.ring(), rm, (x, y, z), turn, 'inel')
    if ring == 'lumina':
        r.lightgroup = GROUP['now']
    ex = math.radians(face)
    return dict(centre=(x, y, z + 0.122), cable=(x + math.cos(ex) * 0.060, y + math.sin(ex) * 0.060, z + 0.0065), dir=(math.cos(ex), math.sin(ex)), r=0.054)


def _light_ring(watts, seen):
    def make():
        n = D.Nodes('inel-lumina')
        e = n.n('Emission'); e.inputs['Color'].default_value = (*KELVIN, 1); lp = n.n('LightPath')
        n.link(n.math('MULTIPLY', n.math('ADD', n.math('MULTIPLY', lp.outputs['Is Camera Ray'], seen - 1), 1.0), watts * 2.6), e.inputs['Strength'])
        p = n.principled(Base_Color=(0.86, 0.84, 0.80), Roughness=0.4)
        a = n.n('AddShader'); n.link(p.outputs[0], a.inputs[0]); n.link(e.outputs[0], a.inputs[1])
        return n.finish(a)
    return D.once('inel-lumina', make)


def shell_grid(kind, table=False, size='m'):
    """The shade as printed: the outer grid of abajur.shade_grid, the inner face one wall behind it (lampa/geom.py,
    lampa/lustra.py: 0.9 mm on table lamps; 1.6 mm, thicker at the rims, on pendants). Same u, v layout."""
    V, F, UV = abajur.shade_grid('ribbed' if kind == 'neted' else kind, table=table, size=size)
    n, nz, ni = abajur.SHADE_NTH + 1, abajur.SHADE_NZ, abajur.SHADE_NI
    out = V[:n * nz].reshape(nz, n, 3).copy()
    ni2 = nz                                            # the inner face needs the ribs too
    if table:
        r = np.linalg.norm(out[..., :2], axis=-1, keepdims=True)
        if kind == 'neted':
            out[..., :2] *= geom.SPEC['shade']['radius'] * MM / r
            r = np.full_like(r, geom.SPEC['shade']['radius'] * MM)
        inner = out.copy(); inner[..., :2] *= (r - geom.SPEC['shade']['wall'] * MM) / r
    else:
        P = lustra.P
        R, (t0, t1) = P['sizes'][size], lustra.theta_range()
        zn = np.linspace(0, 1, nz)
        band = P['rim_band'] / (R * (t1 - t0))
        rim = np.maximum(geom.smooth01(1 - zn / band), geom.smooth01(1 - (1 - zn) / band))
        wall = (P['wall'] + (P['rim_wall'] - P['wall']) * rim) * MM
        c = np.array([0, 0, R * math.cos(t0) * MM])
        d = out - c
        L = np.linalg.norm(d, axis=-1, keepdims=True)
        inner = c + d * (L - wall[:, None, None]) / L
    inner = inner[::-1]
    V = np.concatenate([out.reshape(-1, 3), inner.reshape(-1, 3)])
    zo = np.linspace(0, 1, nz)
    UV = np.stack([np.tile(np.linspace(0, 1, n), 2 * nz), np.repeat(np.concatenate([0.25 + 0.75 * zo, 0.245 * zo[::-1]]), n)], -1)
    rows = 2 * nz
    F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(rows - 1) for j in range(n - 1)]
    return V, F, UV


def litho_grid():
    """The lithophane: smooth inside, the photo as relief outside (0.8 to 3 mm, lampa/litofanie.py)."""
    import cv2
    Sp, L = geom.SPEC['shade'], geom.SPEC['shade']['shapes']['litho']
    n, nz = 1441, 480
    t = np.flipud(abajur.photo_transmission())                       # row 0 is the bottom
    val = ((t - 0.04) / 0.96) ** (1 / 1.3)                          # back to the 0..1 map of the print
    val = cv2.resize(val.astype(np.float32), (n - 1, nz), interpolation=cv2.INTER_AREA)
    val = np.roll(val, (n - 1) // 4, axis=1)
    val = np.concatenate([val, val[:, :1]], 1)
    thick = L['t_max'] - (L['t_max'] - L['t_min']) * val
    ph = np.linspace(0, 2 * math.pi, n)
    z = np.linspace(0, 1, nz)
    R0 = Sp['radius'] - 2.0
    rows = []
    for R in (R0 + thick, np.full_like(thick, R0)):
        rows.append(np.stack([R * np.cos(ph), R * np.sin(ph), np.repeat((Sp['z0'] + z * Sp['height'])[:, None], n, 1)], -1))
    V = np.concatenate([rows[0].reshape(-1, 3), rows[1][::-1].reshape(-1, 3)]) * MM
    UV = np.stack([np.tile(np.linspace(0, 1, n), 2 * nz), np.repeat(np.concatenate([0.25 + 0.75 * z, 0.245 * z[::-1]]), n)], -1)
    F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(2 * nz - 1) for j in range(n - 1)]
    return V, F, UV


# ----------------------------------------------------------------------------- light leaving each shade, measured once

def measure(keys, size=(2048, 1024)):
    """The radiance of each lit shade for a 1 W source: every point of the inner face sums the light it gets from the
    real source (the LED strip under its opal tube, or the bulb), plus what bounces around inside; the wall passes part
    of it, less where the light crosses it at a slant. No noise, and the ribs come out by themselves."""
    import cv2
    W, HH = size
    n, nz = abajur.SHADE_NTH + 1, abajur.SHADE_NZ
    for key in keys:
        table, litho = not key.startswith('sfera'), key == 'litofanie'
        V, F, UV = shell_grid('neted' if litho else key.split('-')[1], table=table)
        g = V[n * nz:].reshape(nz, n, 3)[::-1]                          # inner face, bottom row first
        N = np.cross(np.gradient(g, axis=1), np.gradient(g, axis=0)); N[:, 0] = N[:, -1] = N[:, 1]
        N /= np.linalg.norm(N, axis=-1, keepdims=True)
        if (N[..., :2] * g[..., :2]).sum() > 0:
            N = -N                                                      # towards the inside
        if table:
            L = geom.SPEC['led']
            a, z = np.meshgrid(np.linspace(0, 2 * math.pi, 96, endpoint=False), np.linspace(0.040, L['diffuser_top'] * MM, 28))
            q = np.stack([np.cos(a), np.sin(a), np.zeros_like(a)], -1).reshape(-1, 3)
            p = q * L['diffuser_od'] / 2 * MM; p[:, 2] = z.ravel()
        else:
            k = np.arange(1200) + 0.5
            ph, th = math.pi * (1 + 5 ** 0.5) * k, np.arccos(1 - 2 * k / 1200)
            q = np.stack([np.cos(ph) * np.sin(th), np.sin(ph) * np.sin(th), np.cos(th)], -1)
            p = q * 0.029 + [0, 0, 0.012 + 0.170 - 0.055 - 0.058]
        E, C = np.zeros(g.shape[:2]), np.zeros(g.shape[:2])
        for pi, qi in zip(p, q):
            d = pi - g
            r2 = (d ** 2).sum(-1)
            r = np.sqrt(r2)
            c = np.maximum((d * N).sum(-1) / r, 0)
            e = c * np.maximum(-(d @ qi) / r, 0) / r2 / math.pi / len(p)
            E += e; C += e * c
        slant = C / np.maximum(E, 1e-9)                                  # mean cosine of the arriving light
        ind = E.mean() * 0.80
        passed = E * np.exp(-0.9 * (1 / np.clip(slant, 0.3, 1) - 1)) + ind
        tau, rho = (0.26, 0.55)
        out, inn = passed * tau / math.pi, (E + ind) * rho / math.pi
        cut = round(0.2475 * HH)
        im = np.empty((HH, W), np.float32)
        im[cut:] = cv2.resize(out.astype(np.float32), (W, HH - cut), interpolation=cv2.INTER_CUBIC)
        im[:cut] = cv2.resize(inn[::-1].astype(np.float32), (W, cut), interpolation=cv2.INTER_CUBIC)
        if litho:                                   # the photo is in the wall: what passes follows the map used for printing
            t = np.flipud(abajur.photo_transmission())
            im[cut:] *= np.roll(cv2.resize(t, (W, HH - cut), interpolation=cv2.INTER_AREA), W // 4, axis=1)
        np.save(os.path.join(OUT, f'abajur-{key}.npy'), np.repeat(im[..., None], 3, 2).astype(np.float32))
        band = im[HH // 2: HH // 2 + 40]
        print(f'{key}: mean {im[cut:].mean():.3f}, ribs {np.percentile(band, 5):.3f} to {np.percentile(band, 95):.3f}, inside {im[:cut].mean():.3f}', flush=True)


# ----------------------------------------------------------------------------- set-up, camera, evening

def start(w, h):
    global sc
    bpy.ops.wm.read_factory_settings(use_empty=True)
    D.reset()
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    c = sc.cycles
    c.device, c.use_denoising = 'CPU', False
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 9, 5, 4, 8, 12
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect, c.blur_glossy = 6.0, 1.0
    c.use_adaptive_sampling, c.adaptive_threshold, c.adaptive_min_samples = True, 0.025, 24
    c.use_light_tree = True
    c.texture_limit_render = 'OFF'
    vl = bpy.context.view_layer
    for g in ('seara', 'lamp'):
        vl.lightgroups.add(name=g)
    vl.use_pass_z = True
    vl.cycles.denoising_store_passes = True


def world(hdr, strength, tint, turn=0.0, floor=None):
    """The evening outside: a photographed panorama (CC0), exposed and coloured down to blue hour."""
    w = bpy.data.worlds.new('seara')
    sc.world = w
    w.use_nodes = True
    n = D.Nodes.__new__(D.Nodes)
    n.t = w.node_tree
    n.t.nodes.clear()
    out, bg = n.n('OutputWorld'), n.n('Background')
    e = n.n('TexEnvironment'); e.image = D.image(hazy(hdr), True); e.interpolation = 'Cubic'
    e.image.colorspace_settings.name = 'Linear Rec.709'
    c, mp = n.n('TexCoord'), n.n('Mapping')
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(turn))
    n.link(c.outputs['Generated'], mp.inputs[0]); n.link(mp.outputs[0], e.inputs[0])
    bw = n.n('RGBToBW'); n.link(e.outputs[0], bw.inputs[0])
    col = n.mix('MIX', 0.80, e.outputs[0], bw.outputs[0])
    col = n.mix('MULTIPLY', 1.0, col, tint)
    n.link(col, bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength
    n.link(bg.outputs[0], out.inputs['Surface'])
    w.lightgroup = 'seara'
    w.cycles.sampling_method = 'AUTOMATIC'


def hazy(hdr, sigma=1.3):
    """The panorama is far beyond the focus plane and only 2K: blur it like the lens would, so its pixels never show."""
    p = os.path.join(OUT, hdr + '-departe.hdr')
    if not os.path.exists(p):
        import cv2
        a = np.minimum(cv2.imread(os.path.join(D.CC0, 'hdri', hdr + '.hdr'), cv2.IMREAD_UNCHANGED), 12.0)
        a = cv2.resize(a, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        w = cv2.copyMakeBorder(np.maximum(a, 0), 0, 0, 64, 64, cv2.BORDER_WRAP)
        cv2.imwrite(p, cv2.GaussianBlur(w, (0, 0), sigma * 2)[:, 64:-64])
    return p


def portal(cx, y, cz, w, h, axis='y'):
    ld = bpy.data.lights.new('portal', 'AREA')
    ld.shape, ld.size, ld.size_y, ld.cycles.is_portal = 'RECTANGLE', w, h, True
    ob = bpy.data.objects.new('portal', ld)
    ob.location = (cx, y, cz)
    ob.rotation_euler = (math.radians(-90), 0, 0) if axis == 'y' else (0, math.radians(90 if axis == 'x' else -90), 0)
    sc.collection.objects.link(ob)


def soft(loc, aim, size, watts, colour, group='seara'):
    """The rest of the home behind the camera: a wide, weak light."""
    ld = bpy.data.lights.new('lumina', 'AREA')
    ld.shape, ld.size, ld.size_y, ld.energy, ld.color = 'RECTANGLE', size[0], size[1], watts, colour
    ob = bpy.data.objects.new('lumina', ld)
    ob.location = loc
    ob.rotation_euler = (D.Vector(aim) - D.Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    ob.lightgroup = group
    ob.visible_camera = ob.visible_glossy = False
    sc.collection.objects.link(ob)
    return ob


def shoot(pos, lens, focus, stop=4.0, yaw=0.0, shift=(0, 0), pitch=0.0):
    """A full-frame camera. Verticals stay vertical: the frame is moved with lens shift, as interiors are photographed."""
    cd = bpy.data.cameras.new('aparat')
    cd.sensor_width = cd.sensor_height = 36
    cd.sensor_fit = 'AUTO'
    cd.lens, cd.shift_x, cd.shift_y = lens, *shift
    cd.clip_start, cd.clip_end = 0.02, 200
    cd.dof.use_dof, cd.dof.aperture_fstop, cd.dof.aperture_blades, cd.dof.aperture_rotation = True, stop, 9, 0.3
    ob = bpy.data.objects.new('aparat', cd)
    ob.location, ob.rotation_euler = pos, (math.radians(90 + pitch), 0, math.radians(yaw))
    sc.collection.objects.link(ob)
    sc.camera = ob
    bpy.context.view_layer.update()
    cd.dof.focus_distance = -(ob.matrix_world.inverted() @ D.Vector(focus)).z
    return ob


# ----------------------------------------------------------------------------- architecture

def casement(x0, x1, z0, z1, y, m, depth=0.09, handle=True, sashes=2):
    """A wooden window: frame, two sashes, glazing beads, handle, glass."""
    w, h = x1 - x0, z1 - z0
    for cx, cz, sx, sz in ((x0 + 0.026, z0 + h / 2, 0.052, h), (x1 - 0.026, z0 + h / 2, 0.052, h), (x0 + w / 2, z0 + 0.026, w - 0.104, 0.052), (x0 + w / 2, z1 - 0.026, w - 0.104, 0.052)):
        block((sx, 0.07, sz), (cx, y, cz), m, 0.004)
    iw = (w - 0.10) / sashes
    for i in range(sashes):
        a, b = x0 + 0.05 + i * iw, x0 + 0.05 + (i + 1) * iw
        s = 0.052
        c0, c1, yy = z0 + 0.05, z1 - 0.05, y - 0.016
        for cx, cz, sx, sz in ((a + s / 2 + 0.0015, (c0 + c1) / 2, s, c1 - c0), (b - s / 2 - 0.0015, (c0 + c1) / 2, s, c1 - c0), ((a + b) / 2, c0 + s / 2, b - a - 2 * s, s), ((a + b) / 2, c1 - s / 2, b - a - 2 * s, s)):
            block((sx, 0.062, sz), (cx, yy, cz), m, 0.005)
        mesh('geam', [(a + s, yy + 0.004, c0 + s), (b - s, yy + 0.004, c0 + s), (b - s, yy + 0.004, c1 - s), (a + s, yy + 0.004, c1 - s)], [(0, 1, 2, 3)], D.glass(), smooth=False)
    if handle:
        br = paint('#8E7448', 0.32, 0.05, metal=1.0)
        hx, hz = x0 + w / 2 + (0.028 if sashes > 1 else iw / 2 - 0.03), z0 + h * 0.46
        block((0.028, 0.008, 0.074), (hx, y - 0.051, hz), br, 0.003)
        lathe([(0, 0), (0.0085, 0), (0.0085, 0.036), (0, 0.036)], br, (hx, y - 0.053, hz + 0.012), 24).rotation_euler = (math.radians(90), 0, 0)
        wire([(hx, y - 0.088, hz + 0.014), (hx + 0.002, y - 0.092, hz - 0.03), (hx + 0.003, y - 0.090, hz - 0.082), (hx + 0.003, y - 0.086, hz - 0.112)], 0.0068, br, 'maner')


def skirting(p0, p1, m, h=0.085, t=0.016, side=-1):
    """Painted skirting board along x (y fixed) or along y (x fixed)."""
    (x0, y0), (x1, y1) = p0, p1
    if y0 == y1:
        block((abs(x1 - x0), t, h), ((x0 + x1) / 2, y0 + side * t / 2, h / 2), m, 0.004)
    else:
        block((t, abs(y1 - y0), h), (x0 + side * t / 2, (y0 + y1) / 2, h / 2), m, 0.004)


def shell(x0, x1, y0, y1, h, wall, floor, ceil, holes=(), left=None, right=None):
    """Four walls, floor and ceiling. The back wall is y1 (facing the camera); holes are its openings."""
    panel((x0, y1, 0), (x1 - x0, 0, 0), (0, 0, h), wall, [(a - x0, b - x0, c, d) for a, b, c, d in holes])
    panel((x0, y0, 0), (0, y1 - y0, 0), (0, 0, h), left or wall)
    panel((x1, y1, 0), (0, y0 - y1, 0), (0, 0, h), right or wall)
    panel((x1, y0, 0), (x0 - x1, 0, 0), (0, 0, h), paint('#CFC8BB', 0.9))
    panel((x0, y0, 0), (x1 - x0, 0, 0), (0, y1 - y0, 0), floor)
    panel((x0, y1, h), (x1 - x0, 0, 0), (0, y0 - y1, 0), ceil)


def reveal(x0, x1, z0, z1, y, depth, m, sill=None):
    """The thickness of the wall round an opening, and a window sill that sticks out a little."""
    for p, u, v in (((x0, y, z0), (0, depth, 0), (0, 0, z1 - z0)), ((x1, y + depth, z0), (0, -depth, 0), (0, 0, z1 - z0)), ((x0, y, z1), (0, depth, 0), (x1 - x0, 0, 0))):
        panel(p, u, v, m)
    if sill:
        block((x1 - x0 + 0.08, depth + 0.035, 0.026), ((x0 + x1) / 2, y + depth / 2 - 0.018, z0 - 0.013), sill, 0.006)
    else:
        panel((x0, y, z0), (x1 - x0, 0, 0), (0, depth, 0), m)


# ----------------------------------------------------------------------------- the rooms
exec(open(os.path.join(HERE, 'camere.py'), encoding='utf-8').read())


# ----------------------------------------------------------------------------- render, develop

def render(name, shape, size, samples, noise, crop=None, patch=None):
    w, h = SHAPES[shape]
    k = (size / w) if size else 1.0
    start(round(w * k), round(h * k))
    t0 = time.time()
    CURRENT.clear(); CURRENT.update(LOOKS.get(name, {})); GROUP['now'] = 'lamp'
    for g in CURRENT.get('groups', ()):
        bpy.context.view_layer.lightgroups.add(name=g)
    info = ROOMS[name](shape)
    sc.cycles.samples, sc.cycles.adaptive_threshold = samples if shape == 'landscape' else min(samples, 56), noise
    sc.cycles.adaptive_min_samples = min(24, samples)
    r = sc.render
    r.image_settings.media_type = 'MULTI_LAYER_IMAGE'
    r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
    r.image_settings.color_depth, r.image_settings.exr_codec = '16', 'ZIP'
    r.filepath = os.path.join(OUT, f'{name}-{shape}{"-detaliu" if crop else ""}.exr')
    if crop:                                          # a detail at full size, to be looked at pixel by pixel
        r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_max_x, r.border_max_y, r.border_min_y = crop[0], crop[1], 1 - crop[2], 1 - crop[3]
    import json
    if patch:                                         # render again only this part of a finished picture
        px = [round(patch[0] * w), round(patch[1] * w), round(patch[2] * h), round(patch[3] * h)]
        r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_max_x = (px[0] + 0.01) / w, (px[1] + 0.01) / w
        r.border_max_y, r.border_min_y = 1 - (px[2] - 0.01) / h, 1 - (px[3] - 0.01) / h
        i = 1
        while os.path.exists(os.path.join(OUT, f'{name}-{shape}-petic{i}.exr')):
            i += 1
        r.filepath = os.path.join(OUT, f'{name}-{shape}-petic{i}.exr')
        json.dump(px, open(os.path.join(OUT, f'{name}-{shape}-petic{i}.json'), 'w'))
        bpy.ops.render.render(write_still=True)
        return
    t1 = time.time()
    bpy.ops.render.render(write_still=True)
    from bpy_extras.object_utils import world_to_camera_view
    spots = {}
    for k, p in (info or {}).items():
        c = world_to_camera_view(sc, sc.camera, D.Vector(p))
        spots[k] = [round(c.x, 4), round(1 - c.y, 4)]
    json.dump(spots, open(os.path.join(OUT, f'{name}-{shape}.json'), 'w'))
    print(f'{name} {shape} {r.resolution_x}x{r.resolution_y}: scene {t1 - t0:.0f} s, render {time.time() - t1:.0f} s', spots, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('names', nargs='*')
    ap.add_argument('--shape', default='landscape')
    ap.add_argument('--size', type=int, default=0, help='width in pixels for a draft')
    ap.add_argument('--patch', default='', help='x0,x1,y0,y1: render only this part again and lay it over the finished picture')
    ap.add_argument('--samples', type=int, default=72)
    ap.add_argument('--noise', type=float, default=0.02)
    ap.add_argument('--develop', action='store_true')
    ap.add_argument('--crop', default='', help='x0,x1,y0,y1 in fractions of the frame, from the top left')
    ap.add_argument('--measure', default='')
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.measure:
        measure(a.measure.split(','))
    import developare
    for n in a.names:
        for s in a.shape.split(','):
            if not a.develop:
                render(n, s, a.size, a.samples, a.noise, [float(v) for v in a.crop.split(',')] if a.crop else None,
                       [float(v) for v in a.patch.split(',')] if a.patch else None)
            developare.develop(n, s + ('-detaliu' if a.crop else ''), LOOKS.get(n, {}), web=not a.size and not a.crop)


if __name__ == '__main__':
    main()
