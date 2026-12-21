"""LUMIS pendants (lustre): textured sphere shades, a collar for an E27 cord set, and ceiling canopies.

    python lampa/lustra.py            # writes lampa/print/lustra/*.3mf and dimensiuni-lustra.txt

The three textures continue the table lamps: Twist (sharp helical ribs), Ribbed (meridian ribs), Wave
(ribs that sway left and right as they rise). All parameters are in spec.json -> "pendant".

The sphere is printed standing on its bottom opening, with no supports. Near the two openings the wall
leans about 54 degrees from vertical: steeper than the 45 degrees used for the table lamps, so this needs
the slicer preview and the overhang test ring (test-sfera-margine.3mf) before a full print. Nothing here has
been printed.

Electrical: the shade and canopy are passive parts for a ready-made, CE-marked pendant cord set
(cord, E27 lampholder with shade ring, M10 cord grip). Use an LED bulb only.
"""
import math
import sys
from pathlib import Path

import numpy as np
import trimesh

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import geom  # noqa: E402

P = geom.SPEC['pendant']
OUT = HERE / 'print' / 'lustra'


def theta_range():
    # the openings scale with the sphere, so the angles (and the overhang) are the same for every size
    R = P['radius']
    t0 = math.asin(P['bottom_opening_r'] / R)                 # from the bottom pole
    t1 = math.pi - math.asin(P['top_opening_r'] / R)
    return t0, t1


def scale_of(size):
    return P['sizes'][size] / P['radius']


def texture(kind, ph, zn):
    """Outward offset (mm) of the outer surface, at azimuth ph and normalised height zn in [0, 1]."""
    s = P['shapes'][kind]
    fade = s['fade']
    env = geom.smooth01(zn / fade) * geom.smooth01((1 - zn) / fade)
    if kind == 'twist':
        phi = s['ribs'] * (ph + math.radians(s['twist_deg']) * zn)
        tri = 1 - 2 * np.arccos(np.clip(np.cos(phi), -1, 1)) / np.pi       # sharp ridge
        return s['amplitude'] * env * (0.5 + 0.5 * (0.75 * tri + 0.25 * np.cos(phi)))
    if kind == 'ribbed':
        rib = 0.5 + 0.5 * np.cos(s['ribs'] * ph)
        return s['amplitude'] * env * rib ** 0.6
    if kind == 'wave':
        # meridian ribs that sway left and right as they go up: the Wave table lamp's movement, in ribs
        sway = math.radians(s['meander_deg']) * np.sin(2 * math.pi * s['periods'] * zn)
        rib = 0.5 + 0.5 * np.cos(s['ribs'] * (ph + sway))
        return s['amplitude'] * env * rib ** 0.7
    raise ValueError(kind)


def sphere_shade(kind, nth=720, nz=260, size='m'):
    """Closed solid, z = 0 at the bottom opening (as printed and as hung, opening down)."""
    R, t = P['sizes'][size], P['wall']
    t0, t1 = theta_range()
    th = np.linspace(t0, t1, nz)
    ph = np.linspace(0, 2 * math.pi, nth, endpoint=False)
    TH, PH = np.meshgrid(th, ph, indexing='ij')
    zn = (TH - t0) / (t1 - t0)
    d = texture(kind, PH, zn)
    # a thicker, smooth band at each opening: the bottom rim takes the first layers, the top rim the collar
    band = P['rim_band'] / (R * (t1 - t0))      # the rim bands keep their size in mm
    rim = np.maximum(geom.smooth01(1 - zn / band), geom.smooth01(1 - (1 - zn) / band))
    wall = t + (P['rim_wall'] - t) * rim
    n = np.stack([np.sin(TH) * np.cos(PH), np.sin(TH) * np.sin(PH), -np.cos(TH)], -1)   # outward normal
    c = np.array([0, 0, R * math.cos(t0)])                    # sphere centre, bottom opening at z = 0
    outer = c + (R + d)[..., None] * n
    inner = c + (R + d - wall)[..., None] * n
    return geom.tube_from_grids(outer, inner)


def collar(size='m'):
    """Sits on the top opening, its lip inside the shade; the lampholder's shade ring clamps it."""
    C = P['collar']
    top_r = P['top_opening_r'] * scale_of(size)
    r_in = top_r - P['rim_wall'] - C['lip_clearance']                               # lip outer radius, inside the rim
    disc = trimesh.creation.cylinder(radius=top_r + C['flange'], height=C['thickness'], sections=256)
    disc.apply_translation([0, 0, C['thickness'] / 2])
    lip = trimesh.creation.annulus(r_min=r_in - C['lip_wall'], r_max=r_in, height=C['lip_height'] + 0.4, sections=256)
    lip.apply_translation([0, 0, C['thickness'] + C['lip_height'] / 2 - 0.2])
    hole = trimesh.creation.cylinder(radius=C['socket_hole_d'] / 2, height=50, sections=128)
    part = geom.difference(geom.union(disc, lip), hole)
    return part                                               # printed flange-down, lip up


def canopy(n):
    """Ceiling cup: face on the plate, wall up. Two screw holes for the crossbar of the cord set, cord holes for M10 grips."""
    C = P['canopy']
    D = C['single_d'] if n == 1 else C['triple_d']
    outer = trimesh.creation.cylinder(radius=D / 2, height=C['height'], sections=256)
    outer.apply_translation([0, 0, C['height'] / 2])
    cavity = trimesh.creation.cylinder(radius=D / 2 - C['wall'], height=C['height'], sections=256)
    cavity.apply_translation([0, 0, C['face'] + C['height'] / 2])
    cup = geom.difference(outer, cavity)
    cuts = []
    holes = [(0.0, 0.0)] if n == 1 else [(C['cord_radius_triple'] * math.cos(a), C['cord_radius_triple'] * math.sin(a))
                                        for a in np.radians([90, 210, 330])]
    for x, y in holes:
        h = trimesh.creation.cylinder(radius=C['cord_hole_d'] / 2, height=20, sections=64)
        h.apply_translation([x, y, 0])
        cuts.append(h)
    for sx in (-1, 1):
        h = trimesh.creation.cylinder(radius=C['screw_hole_d'] / 2, height=20, sections=48)
        h.apply_translation([sx * C['screw_spacing'] / 2, 0, 0])
        cuts.append(h)
    part = geom.difference(cup, trimesh.util.concatenate(cuts))
    # soften the visible edge where face meets wall: a 2 mm chamfer ring
    return part


def overhang_report(m, limit_deg):
    n = m.face_normals
    down = -n[:, 2]
    off = m.triangles_center[:, 2] > m.bounds[0][2] + 0.3
    ang = np.degrees(np.arccos(np.clip(down, -1, 1)))            # 0 = facing straight down
    from_vertical = 90 - ang                                     # 90 = flat ceiling, 0 = vertical wall
    worse = off & (down > 0) & (from_vertical > limit_deg)
    return float(m.area_faces[worse].sum()), float(from_vertical[off & (down > 0)].max(initial=0))


def layer_shift(kind, layer=0.2, nth=1440, nz=2000, size='m'):
    """How far each printed layer sits outside or inside the one below, along the wall, in mm, worst case.
    A shell prints without support while that shift stays well under the wall width: with a 1.2 mm wall
    (three 0.4 mm lines) and 0.2 mm layers, a shift of 0.4 mm still leaves two thirds of each line on the one
    below. This is a geometric estimate, not a slicer result."""
    R, t = P['sizes'][size], P['wall']
    t0, t1 = theta_range()
    th = np.linspace(t0, t1, nz)
    ph = np.linspace(0, 2 * math.pi, nth, endpoint=False)
    TH, PH = np.meshgrid(th, ph, indexing='ij')
    zn = (TH - t0) / (t1 - t0)
    rad = R + texture(kind, PH, zn)
    r = rad * np.sin(TH)
    z = R * math.cos(t0) - rad * np.cos(TH)
    dz = np.diff(z, axis=0)
    dr = np.abs(np.diff(r, axis=0))
    ok = dz > 1e-6
    return float((dr[ok] / dz[ok] * layer).max())


def edge_test_ring():
    """The steepest part of the sphere: the bottom 30 mm of the Twist shade, to check the overhang before a 10 h print."""
    m = sphere_shade('twist')
    b = trimesh.creation.box(bounds=[[-150, -150, -1], [150, 150, 30]])
    return trimesh.boolean.intersection([m, b], engine='manifold')


def samples():
    """Texture values the website must reproduce (tests/geometry.test.mjs)."""
    rng = np.random.default_rng(11)
    out = []
    for kind in P['shapes']:
        for ph, zn in zip(rng.uniform(0, 2 * math.pi, 40), rng.uniform(0, 1, 40)):
            out.append([kind, float(ph), float(zn), float(texture(kind, ph, zn))])
    return out


if __name__ == '__main__':
    import json
    OUT.mkdir(parents=True, exist_ok=True)
    (HERE.parent / 'tests' / 'fixtures' / 'pendant-samples.json').write_text(json.dumps(samples()))
    lines = []
    lim = P['overhang_limit_deg']
    parts = {f'sfera-{k}': sphere_shade(k) for k in P['shapes']}
    parts.update({f'sfera-{k}-16cm': sphere_shade(k, size='s') for k in P['shapes']})
    parts['inel-dulie'] = collar()
    parts['inel-dulie-16cm'] = collar('s')
    parts['rozeta-1'] = canopy(1)
    parts['rozeta-3'] = canopy(3)
    parts['test-sfera-margine'] = edge_test_ring()
    for name, m in parts.items():
        assert m.is_watertight and m.is_winding_consistent, name
        assert len(m.split(only_watertight=False)) == 1, name
        e = m.extents
        area, worst = overhang_report(m, lim)
        m.export(OUT / f'{name}.3mf')
        line = (f'{name:20s} {e[0]:6.1f} x {e[1]:6.1f} x {e[2]:6.1f} mm  {m.volume / 1000:6.1f} cm3  '
                f'~{m.volume / 1000 * 1.24:5.0f} g PLA (solid)  cel mai abrupt: {worst:4.1f} grade de la verticală'
                + (f'  ({area:.0f} mm2 peste {lim})' if area > 1 else ''))
        if name.startswith('sfera-'):
            kind = name.split('-')[1]
            sh = layer_shift(kind, size='s' if name.endswith('16cm') else 'm')
            line += f'  deplasare max. pe strat 0,2 mm: {sh:.2f} mm (perete {P["wall"]} mm)'
        print(line)
        lines.append(line)
    (OUT / 'dimensiuni-lustra.txt').write_text(
        'Calculat din geometrie (nu printat, nu feliat). Greutatea e pentru piesa plină: cu pereții '
        'tăi reali din slicer iese diferit.\n'
        '„Cel mai abrupt” e unghiul suprafeței față de verticală; la o coajă subțire contează mai mult cât de mult iese '
        'fiecare strat față de cel de dedesubt (ultima coloană). Sub ~0,4 mm la un perete de 1,2 mm se printează de '
        'obicei fără suport, dar asta o confirmă doar previzualizarea din Bambu Studio și inelul de test.\n\n' + '\n'.join(lines) + '\n')
