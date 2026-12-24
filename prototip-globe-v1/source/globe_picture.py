"""Pictures of the LUMIS Globe, off and on, made by the photo studio of the site (branch redesign/light, LUMIS/tools/blender).
    python3 globe_picture.py <path to LUMIS/tools/blender> <output folder> <width> <samples>
Computer renders, not photographs. The glow is calculated from the real wall thickness."""
import sys, os, math
import numpy as np
S, OUT, SIZE, SAMPLES = sys.argv[1], os.path.abspath(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); sys.argv = sys.argv[:1]
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), S]; os.makedirs(OUT, exist_ok=True); os.chdir(S)
from globe_shape import *
from globe_shape import base, shade, grid
import foto as F, developare as V, decor as D
if 'corner' not in vars(F): exec(compile(open(os.path.join(S, 'camere.py')).read(), 'camere.py', 'exec'), vars(F))
C = F; F.OUT = V.OUT = OUT


def light_map(out, inn, thick):
    """Light leaving the wall: bulb to inner wall, plus what bounces inside, through the real thickness (calculated)."""
    import cv2
    g = inn * 1e-3
    N = np.cross(np.gradient(g, axis=1), np.gradient(g, axis=0)); N[:, 0] = N[:, -1] = N[:, 1]
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    if (N[..., :2] * g[..., :2]).sum() > 0: N = -N
    k = np.arange(260) + .5; a = math.pi * (1 + 5 ** .5) * k; b = np.arccos(1 - 2 * k / 260)
    q = np.stack([np.cos(a) * np.sin(b), np.sin(a) * np.sin(b), np.cos(b)], -1); p = q * BULB_R * 1e-3 + [0, 0, BULB_Z * 1e-3]
    sub = (slice(None, None, 3), slice(None, None, 8)); gs, Ns = g[sub], N[sub]
    E, Cc = np.zeros(gs.shape[:2]), np.zeros(gs.shape[:2])
    for pi, qi in zip(p, q):
        d = pi - gs; r2 = (d ** 2).sum(-1); r = np.sqrt(r2); c = np.maximum((d * Ns).sum(-1) / r, 0)
        e = c * np.maximum(-(d @ qi) / r, 0) / r2 / math.pi / len(p); E += e; Cc += e * c
    slant = Cc / np.maximum(E, 1e-9); big = lambda x: cv2.resize(x.astype(np.float32), (g.shape[1], g.shape[0]), interpolation=cv2.INTER_CUBIC)
    E, slant = big(E), np.clip(big(slant), .3, 1); ind = E.mean() * .8
    tr = .62 * np.exp(-.75 * thick * (1 + .5 * (1 / slant - 1)))
    W, HH = 6912, 1024; cut = round(.2475 * HH); im = np.empty((HH, W), np.float32)
    im[cut:] = cv2.resize(((E + ind) * tr / math.pi).astype(np.float32), (W, HH - cut), interpolation=cv2.INTER_LINEAR)
    im[:cut] = cv2.resize(((E + ind) * .55 / math.pi)[::-1].astype(np.float32), (W, cut), interpolation=cv2.INTER_LINEAR)
    np.save(os.path.join(OUT, 'abajur-globe.npy'), np.repeat(im[..., None], 3, 2))
    mid = (E + ind) * tr; mid = mid[len(mid) // 2]
    print('light through the pleats, bright to dark: %.1f:1' % (np.percentile(mid, 97) / np.percentile(mid, 3)))


def lamp(x, y, z, spin, watts, wood):
    o, i, t = shade(); light_map(o, i, t)
    n = o.shape[1]; nz = o.shape[0]; zo = np.linspace(0, 1, nz)
    v, f = grid([o * 1e-3, i[::-1] * 1e-3])
    uv = np.stack([np.tile(np.linspace(0, 1, n), 2 * nz), np.repeat(np.concatenate([.25 + .75 * zo, .245 * zo[::-1]]), n)], -1)
    seen = F.seen_of('globe', watts, SHINE)
    sh = F.shade_ob('globe', v, f, uv, (x, y, z + SEAT * 1e-3), spin, watts, seen)
    bv, bf = grid([base()]); b = D.mesh('soclu', bv * 1e-3, bf, wood, sharp=50); b.location = (x, y, z); b.rotation_euler = (0, 0, spin)
    c = (x, y, z + (SEAT + BULB_Z) * 1e-3)
    F.bulb_light(c, watts, BULB_R * 1e-3, sh)
    n_ = D.Nodes('bec-mat'); e = n_.n('Emission'); e.inputs['Color'].default_value = (*F.KELVIN, 1); lp = n_.n('LightPath')
    n_.link(n_.math('MULTIPLY', lp.outputs['Is Camera Ray'], 2.0 * F.SHINE / F.CURRENT.get('lamp', 1.0)), e.inputs['Strength'])
    m = n_.finish(e); m.cycles.emission_sampling = 'NONE'
    k = np.linspace(-math.pi / 2, math.pi / 2, 24)
    g = D.lathe([(BULB_R * 1e-3 * math.cos(a), BULB_R * 1e-3 * math.sin(a)) for a in k], m, c, 48); g.lightgroup = F.GROUP['now']; g.visible_shadow = False
    return dict(centre=(x, y, z + (SEAT + H / 2) * 1e-3))


SHINE = 1.45
VIEW = dict(dist=1.24, eye=0.25, lens=60, aim=0.0, shift=(0.0, 0.070))

@C.room(dusk=27.0, lamp=6.5, mix=0.42)
def globe(shape):
    C.corner('#74805F')
    w = C.top_wood('floor.oak', size=1.0, sat=0.85, val=0.42, name='blat-globe')
    D.block((2.4, 0.50, 0.034), (0.1, -0.25, 0.783), w, 0.005)
    wood = F.pla('#7A5638', 0.62)
    l = lamp(0.03, -0.27, 0.80, SPIN, 5.0, wood)
    D.pear(-0.195, -0.30, 0.80, D.pear_skin(), tilt=0.0, rot=1.0, s=0.86)
    D.volumes(0.275, -0.20, 0.80, (3, 8), ('#7A3B2C', '#C9BFA9'), rot=1.45, seed=5)
    D.wire([(0.03, -0.185, 0.806), (0.05, -0.13, 0.8032), (0.10, -0.07, 0.8032), (0.115, -0.03, 0.8032), (0.12, -0.008, 0.788), (0.12, -0.007, 0.45)], 0.0030, D.paint('#1A1918', 0.6, 0.05))
    F.shoot((0.03 + 0.02, -0.27 - VIEW['dist'], 0.80 + VIEW['eye']), VIEW['lens'], l['centre'], stop=4.0, shift=VIEW['shift'])
    return dict(lamp=l['centre'])


F.render('globe', 'card', SIZE, SAMPLES, 0.02)
V.develop('globe', 'card', F.LOOKS['globe'])
