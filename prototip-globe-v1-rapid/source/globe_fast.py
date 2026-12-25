"""LUMIS Globe, faster version: the same outside as prototype 1, a new inside for the shade and the base. Millimetres.
    python3 globe_fast.py [output folder]          (numpy, scipy, shapely, trimesh, manifold3d)
Prototype 1 has a smooth inside behind 72 pleats, so its wall swings between 0.9 and 2.3 mm and the slicer fills thousands of slivers.
Here the inside follows the pleats: the wall is always two lines wide, 0.84 mm in the valleys and 1.30 mm on the ridges.
Bottom plate and bulb holder are the ones of prototype 1."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); OLD = os.path.join(HERE, '..', '..', 'prototip-globe-v1', 'source')
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'print', 'stl'); os.makedirs(OUT, exist_ok=True)
sys.argv = [sys.argv[0], OUT]; sys.path.insert(0, OLD)
import numpy as np, trimesh
import globe_shape as R, globe_parts as G
from shapely.geometry import Polygon

WALL, RIDGE, FOOT, MOUTH = 0.84, 0.46, 1.7, 1.25   # shade: wall in the valleys, extra on the ridges, wall at the foot and at the mouth
BWALL, BLEND, CHAMFER = 1.62, 9.0, 0.5        # base: wall below the rim, height over which the rim thins out, chamfer on the table
sm = R.sm


def offset(P, w):
    """The closed ring P (xy) moved inwards by w, square to the line, as points at the same angles."""
    q = Polygon(P[:-1]).buffer(-w, join_style=1, quad_segs=8); assert q.geom_type == 'Polygon'
    c = np.asarray(q.exterior.coords); a = np.unwrap(np.arctan2(c[:, 1], c[:, 0]))
    if a[-1] < a[0]: c = c[::-1]; a = np.unwrap(np.arctan2(c[:, 1], c[:, 0]))
    assert (np.diff(a) > -1e-9).all()
    t = np.unwrap(np.arctan2(P[:, 1], P[:, 0])); r = np.interp((t - a[0]) % (2 * math.pi), a - a[0], np.hypot(c[:, 0], c[:, 1]))
    return np.stack([r * np.cos(t), r * np.sin(t)], -1)


def pleats(deep=1., per_pleat=12, step=1.5):
    """The outside of prototype 1 (deep = 1), or the same with shallower pleats."""
    zs = np.concatenate([np.linspace(0, 9, 13)[:-1], np.linspace(9, R.H - 7, round((R.H - 16) / step) + 1), np.linspace(R.H - 7, R.H, 10)[1:]])
    u, z = np.meshgrid(np.linspace(0, 2 * math.pi, R.PLEATS * per_pleat + 1), zs)
    th = u + math.radians(R.TWIST) * z / R.H; r, ph = R.smooth_r(th, z); rim = np.maximum(sm(1 - z / 9), sm(1 - (R.H - z) / 7))
    o = r + np.abs(np.sin(ph * R.PLEATS / 2)) * R.DEPTH * deep * (1 - rim) + R.RIM * rim
    return np.stack([o * np.cos(th), o * np.sin(th), z], -1)


def shade_walls():
    o, i = pleats(), pleats(1 - RIDGE / R.DEPTH)
    for k, z in enumerate(o[:, 0, 2]):
        w = WALL + (FOOT - WALL) * sm(1 - (z - 9) / 4) + (MOUTH - WALL) * sm((z - (R.H - 7)) / 4); i[k, :, :2] = offset(i[k, :, :2], float(w))
    return o, i


def shade():
    o, i = shade_walls(); sh = G.to_m(*R.grid([G.turn(np.concatenate([o, i[::-1], o[:1]]))]))
    th = np.linspace(0, 2 * math.pi, 361); core = []
    for z in np.linspace(0, 14, 15): c = R.smooth_r(th, z * np.ones_like(th))[0] - .35; core.append(np.stack([c * np.cos(th), c * np.sin(th), z * np.ones_like(th)], -1))
    core = G.to_m(*R.grid([G.turn(np.stack([core[0] * [0, 0, 1]] + core + [core[-1] * [0, 0, 1]]))]))
    for d in G.SCREWS:                                         # the three screw tabs of prototype 1
        x, y = G.at(G.SCREW_R, d)
        sh = sh + ((G.box(G.SCREW_R, 90, -5.2, 5.2, 0, 12).rotate((0, 0, d)) + G.cyl(5.2, 0, 12, x, y, 64)) ^ core) - G.cyl(1.3, -1, 9.5, x, y, 32)
    return sh.translate((0, 0, R.SEAT)).simplify(.012)


def base_rows(nth=720):
    th = np.linspace(0, 2 * math.pi, nth + 1); top = (R.FRONT + R.BACK) / 2 + (R.BACK - R.FRONT) / 2 * np.cos(th + R.SPIN - R.HIGH); zc = top - R.LIP / 2
    P = lambda r, z: np.stack([r * np.cos(th), r * np.sin(th), z * np.ones_like(th)], -1)
    inside = lambda z: R.smooth_r(th, np.maximum(z - R.SEAT, 0))[0] + 1.7 * sm(1 - (zc - z) / 12) + R.GAP
    out = lambda z: inside(z) + R.LIP - 7.0 * np.clip(1 - z / R.SEAT, 0, 1) ** 1.6
    zg = np.linspace(R.SEAT, R.BACK, 101); IN = np.array([np.hypot(*offset(P(out(z * np.ones_like(th)), z)[:, :2], BWALL).T) for z in zg])
    def thin(z):
        x = np.clip((z - zg[0]) / (zg[1] - zg[0]), 0, len(zg) - 1.001); i = x.astype(int); f = x - i; j = np.arange(len(th)); return IN[i, j] * (1 - f) + IN[i + 1, j] * f
    rows = [P(0 * th, 0 * th), P(out(0 * th) - CHAMFER, 0 * th)]
    for s in np.linspace(0, 1, 40): z = .8 + s * (zc - .8); rows.append(P(out(z), z))
    for a in np.linspace(0, math.pi, 10)[1:]: rows.append(P(inside(zc) + R.LIP / 2 + R.LIP / 2 * math.cos(a), zc + R.LIP / 2 * math.sin(a)))
    for s in np.linspace(0, 1, 40)[1:]:                        # from the rim down: the wall gets thin on the side nobody sees
        z = zc + s * (R.SEAT - zc); b = sm((zc - z) / BLEND); rows.append(P(inside(z) * (1 - b) + np.maximum(thin(z), inside(z)) * b, z))
    return np.stack(rows + [P(0 * th, R.SEAT * np.ones_like(th))])


def base():
    b = G.to_m(*R.grid([G.turn(base_rows())]))
    b -= G.cyl(G.HOLE_R, -1, 40, n=160) ^ G.box(-60, 60, -60, 60, -1, R.SEAT + .01)
    b -= G.cyl(G.PLATE_R + .4, -1, G.top, n=200)
    b -= G.box(-(G.CABLE + .5) / 2, (G.CABLE + .5) / 2, 0, 110, -1, G.top + G.CABLE + .5)
    for d in G.SCREWS: b -= G.cyl(1.75, -1, R.SEAT + 1, *G.at(G.SCREW_R, d), 32)
    return b.simplify(.006)


if __name__ == '__main__':
    from scipy.spatial import cKDTree
    P = dict(shade=shade(), base=base(), bottom_plate=G.PARTS['bottom_plate'], bulb_holder=G.PARTS['bulb_holder']); T = {k: G.tm(a) for k, a in P.items()}; O = {k: G.tm(a) for k, a in G.PARTS.items()}; n = list(P)
    for i, a in enumerate(n):
        q = T[a]; print(f'{a:13s} closed {q.is_watertight}, bodies {len(q.split(only_watertight=False))}, faces {len(q.faces)}, size {q.extents.round(1)}, solid {abs(q.volume)*1.24e-3:.0f} g (prototype 1: {abs(O[a].volume)*1.24e-3:.0f} g)')
        for b in n[i + 1:]:
            v = (P[a].translate((0, 0, .02 if (a, b) == ('shade', 'base') else 0)) ^ P[b].translate((0, 0, -.02 if b == 'bottom_plate' else 0))).volume()
            if v > .01: print('   COLLISION', a, b, round(v, 2), 'mm3')
    # the outside must not change: points on the outside of the new shade and base against the old surface
    for a in ('shade', 'base'):
        # exact distance from points of the new surface to the old one; the outside is what a ray straight outwards never meets again
        s = trimesh.sample.sample_surface(T[a], 9000, seed=1)[0]; r = np.hypot(s[:, 0], s[:, 1]); d = np.stack([s[:, 0] / r, s[:, 1] / r, 0 * r], -1)
        out = ~T[a].ray.intersects_any(s + d * 1e-3, d) & (s[:, 2] > 1.0); dist = np.abs(trimesh.proximity.closest_point(O[a], s[out][:2500])[1])
        print(f'{a}: outside differs from prototype 1 by at most {dist.max():.3f} mm ({min(out.sum(), 2500)} points)')
    for o, k in ((G.bulb, 'bulb'), (G.socket, 'socket')): print(k, 'overlaps', {a: round((P[a] ^ o).volume(), 2) for a in n if (P[a] ^ o).volume() > .01} or 'nothing')
    print('shade lowered into the base, largest overlap on the way: %.2f mm3' % max((P['shade'].translate((0, 0, h)) ^ P['base']).volume() for h in np.arange(1, 56, 3.0)))
    up = P['shade'] + P['base']; inner = P['bulb_holder'] + G.bulb + G.socket; print('lifted over the bulb, largest overlap on the way: %.2f mm3' % max((up.translate((0, 0, h)) ^ inner).volume() for h in np.arange(1, 160, 6.0)))
    print('bulb glass to shade %.0f mm' % (np.linalg.norm(T['shade'].vertices - [0, 0, G.globe_z], axis=1).min() - G.GLOBE_R))
    o, i = shade_walls(); t = np.concatenate([cKDTree(b[:, :2]).query(a[::1, :2])[0] for a, b in zip(o[14:-12], i[14:-12])]); print('shade wall, square to the surface: %.2f to %.2f mm' % (t.min(), t.max()))
    mass = [(abs(T['shade'].volume) * 1.24e-3, T['shade'].center_mass[2]), (97, T['base'].center_mass[2]), (25, 3), (20, 35), (60, 85)]; M = sum(m for m, z in mass); zc = sum(m * z for m, z in mass) / M
    f = T['base'].vertices; f = np.hypot(*f[f[:, 2] < .1][:, :2].T); f = f[f > 58].min(); print('about %.0f g, centre of weight %.0f mm up, foot radius %.0f mm: falls at a lean of %.0f degrees (calculated)' % (M, zc, f, math.degrees(math.atan(f / zc))))
    for a in ('shade', 'base'): q = T[a].copy(); q.apply_translation((0, 0, -q.bounds[0, 2])); q.export(f'{OUT}/{a}_fast.stl')
