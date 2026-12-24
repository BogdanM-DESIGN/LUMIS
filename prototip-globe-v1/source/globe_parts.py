"""LUMIS Globe, prototype 1: the four printed parts around a ready-made E14 cable, and the checks. Millimetres, the table is z = 0.
    python3 globe_parts.py [output folder]          (numpy, trimesh, manifold3d, scipy)
Shade, base, bottom plate, bulb holder. Three long screws from below hold plate, base and shade together."""
import sys, os, math
import numpy as np, trimesh, manifold3d as m3
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import globe_shape as R

SOCK_D, SOCK_H, GLOBE_L, GLOBE_R = 28.6, 56.5, 60.0, 22.5         # room for the socket, its height; frosted 45 mm globe bulb
PLATE_Z, PLATE_T, PLATE_R = 0.6, 5.0, 53.9                        # bottom plate, in a recess of the base
HOLE_R = 36.0                                                     # opening of the base around the holder
SCREW_R, SCREWS = 48.0, (30, 150, 270)                            # M3 x 20, from below, angles in degrees
POST_R, POSTS = 20.8, (30, 150, 270)                              # M3 x 6, plate to holder
CABLE, SHELF, GRIP = 6.5, 30.0, 34.0                              # cable up to 6.5 mm, leaves at the back (90 degrees)
TIE_Y = 31.0                                                      # cable tie up to 3.6 mm wide, inside the opening of the base
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'print', 'stl'); os.makedirs(OUT, exist_ok=True)
top = PLATE_Z + PLATE_T
M = m3.Manifold


def to_m(v, f):
    t = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); q = trimesh.Trimesh(v, t, process=True); q.merge_vertices(digits_vertex=4)
    q.update_faces(q.nondegenerate_faces()); q.remove_unreferenced_vertices(); trimesh.repair.fix_normals(q)
    assert q.is_watertight
    a = M(m3.Mesh64(vert_properties=np.asarray(q.vertices, np.float64), tri_verts=np.asarray(q.faces, np.uint64))); assert a.status() == m3.Error.NoError, a.status(); return a


cyl = lambda r, z0, z1, x=0, y=0, n=96: M.cylinder(z1 - z0, r, r, n).translate((x, y, z0))
at = lambda r, d: (r * math.cos(math.radians(d)), r * math.sin(math.radians(d)))
box = lambda x0, x1, y0, y1, z0, z1: M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def turn(rows):
    """The shapes of the drawing are turned by SPIN in the pictures; the parts are made in that position, so 90 degrees is the back."""
    c, s = math.cos(R.SPIN), math.sin(R.SPIN); q = rows.copy(); q[..., 0] = rows[..., 0] * c - rows[..., 1] * s; q[..., 1] = rows[..., 0] * s + rows[..., 1] * c; return q


def shade():
    o, i, t = R.shade(); S = R.SEAT
    sh = to_m(*R.grid([turn(np.concatenate([o, i[::-1], o[:1]]))]))
    k = (R.H, 14.0); th = np.linspace(0, 2 * math.pi, 361); core = []
    for z in np.linspace(0, 14, 15): core.append(np.stack([(R.smooth_r(th, z * np.ones_like(th))[0] - .35) * np.cos(th), (R.smooth_r(th, z * np.ones_like(th))[0] - .35) * np.sin(th), z * np.ones_like(th)], -1))
    core = [core[0] * [0, 0, 1]] + core + [core[-1] * [0, 0, 1]]
    core = to_m(*R.grid([turn(np.stack(core))]))
    for d in SCREWS:
        x, y = at(SCREW_R, d)
        b = (box(SCREW_R, 90, -5.2, 5.2, 0, 12).rotate((0, 0, d)) + cyl(5.2, 0, 12, x, y, 64)) ^ core
        sh = sh + b - cyl(1.3, -1, 9.5, x, y, 32)
    return sh.translate((0, 0, S))


def base():
    b = to_m(*R.grid([turn(R.base())]))
    b -= cyl(HOLE_R, -1, 40, n=160) ^ box(-60, 60, -60, 60, -1, R.SEAT + .01)
    b -= cyl(PLATE_R + .4, -1, top, n=200)
    b -= box(-(CABLE + .5) / 2, (CABLE + .5) / 2, 0, 110, -1, top + CABLE + .5)
    for d in SCREWS: b -= cyl(1.75, -1, R.SEAT + 1, *at(SCREW_R, d), 32)
    return b


def plate():
    p = cyl(PLATE_R, PLATE_Z, top, n=200)
    for r, a in ((SCREW_R, SCREWS), (POST_R, POSTS)):
        for d in a: x, y = at(r, d); p -= cyl(1.75, 0, 10, x, y, 32) + cyl(3.4, 0, PLATE_Z + 3.0, x, y, 48)
    for d in range(-60, 241, 30):                                  # air comes in from below
        if d not in (90,) and d % 360 not in SCREWS: p -= cyl(2.6, 0, 10, *at(31.5, d), 32)
    for y in (TIE_Y,):                                             # cable tie over the cable, its strap sunk underneath
        p -= box(-6.6, -4.6, y - 2, y + 2, 0, 10) + box(4.6, 6.6, y - 2, y + 2, 0, 10) + box(-6.6, 6.6, y - 2, y + 2, 0, PLATE_Z + 1.8)
    return p


def holder():
    ri, ro, z0, zs, zt, h = SOCK_D / 2, SOCK_D / 2 + 2.4, top, SHELF, SHELF + GRIP, 8.5; g = zt - 9
    pts = [(ri, z0), (24, z0), (24, z0 + 5.6), (23.6, z0 + 6), (ro + 3, z0 + 6), (ro, z0 + 9), (ro, g), (ro - .8, g + .8), (ro - .8, g + 5), (ro, g + 5.8), (ro, zt - .4), (ro - .4, zt), (ri + .8, zt), (ri, zt - .8), (ri, zs), (h, zs), (h, zs - 1.2), (ri, zs - 1.2 - (ri - h))]
    a = M.revolve(m3.CrossSection([np.array(pts, float)]), 160) - box(-(CABLE + .4) / 2, (CABLE + .4) / 2, 0, 30, 0, zt + 1)
    for d in POSTS: a -= cyl(1.3, z0 - 1, z0 + 4.8, *at(POST_R, d), 32)
    return a


def tm(a):
    q = a.to_mesh64() if hasattr(a, 'to_mesh64') else a.to_mesh(); return trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=True)


PARTS = dict(shade=shade(), base=base(), bottom_plate=plate(), bulb_holder=holder())
PARTS = {k: a.simplify(0.006) for k, a in PARTS.items()}
globe_z = SHELF + SOCK_H + GLOBE_L - GLOBE_R
bulb = M.sphere(GLOBE_R, 96).translate((0, 0, globe_z)); socket = cyl(13.9, SHELF + .05, SHELF + SOCK_H)
if __name__ == '__main__':
    n = list(PARTS)
    print('bulb centre %.0f mm above the table, total height %.0f mm' % (globe_z, R.SEAT + R.H))
    for i, a in enumerate(n):
        q = tm(PARTS[a]); d = np.degrees(np.arcsin(np.clip(-q.face_normals[:, 2], -1, 1))); lo = q.bounds[0, 2]; ok = (q.triangles_center[:, 2] > lo + .5) & (q.area_faces > 1e-3)
        print(f'{a:13s} closed {q.is_watertight}, bodies {len(q.split(only_watertight=False))}, faces {len(q.faces)}, size {q.extents.round(1)}, solid {abs(q.volume)*1.24e-3:.0f} g, area steeper than 50 deg: {q.area_faces[ok & (d > 50)].sum():.0f} mm2')
        for b in n[i + 1:]:
            v = (PARTS[a].translate((0, 0, .02 if (a, b) == ('shade', 'base') else 0)) ^ PARTS[b].translate((0, 0, -.02 if b == 'bottom_plate' else 0))).volume()     # parts that rest on each other touch
            if v > .01: print('   COLLISION', a, b, round(v, 2), 'mm3')
        p = q.copy()
        if a == 'bottom_plate': p.apply_transform(trimesh.transformations.rotation_matrix(math.pi, (1, 0, 0)))       # printed upside down: every pocket opens upwards
        p.apply_translation((0, 0, -p.bounds[0, 2])); p.export(f'{OUT}/{a}.stl')
    for o, k in ((bulb, 'bulb'), (socket, 'socket')):
        print(k, 'overlaps', {a: round((PARTS[a] ^ o).volume(), 2) for a in n if (PARTS[a] ^ o).volume() > .01} or 'nothing')
    tie = box(-10, 10, TIE_Y - 2.4, TIE_Y + 2.4, top, top + CABLE + 1.6); print('cable tie with its head overlaps', {a: round((PARTS[a] ^ tie).volume(), 2) for a in n if (PARTS[a] ^ tie).volume() > .01} or 'nothing')
    # putting it together: the shade goes down into the base; base with shade goes down over the bulb and the holder
    worst = max(((PARTS['shade'].translate((0, 0, h)) ^ PARTS['base']).volume(), h) for h in np.arange(1, 56, 1.5)); print('shade lowered into the base, largest overlap on the way: %.2f mm3 (at %.0f mm)' % worst)
    up = PARTS['shade'] + PARTS['base']; inner = PARTS['bulb_holder'] + bulb + socket
    worst = max(((up.translate((0, 0, h)) ^ inner).volume(), h) for h in np.arange(1, 160, 3.0)); print('lifted over the bulb, largest overlap on the way: %.2f mm3 (at %.0f mm)' % worst)
    from scipy.spatial import cKDTree
    v = tm(PARTS['shade']).vertices
    print('bulb glass to shade %.0f mm' % (np.linalg.norm(v - [0, 0, globe_z], axis=1).min() - GLOBE_R))
    w = v[(v[:, 2] < 72) & (v[:, 2] > R.SEAT + 3) & (np.hypot(v[:, 0], v[:, 1]) > 60)]
    print('air between shade and base, sides: %.2f mm at the narrowest' % cKDTree(trimesh.sample.sample_surface(tm(PARTS['base']), 600000, seed=1)[0]).query(w[::3])[0].min())
    tip = PLATE_Z + 3 + 20; print('M3 x 20 goes %.1f mm into the shade, hole ends %.1f mm further' % (tip - R.SEAT, R.SEAT + 9.5 - tip))
    # standing: how far it can lean before it falls, with the parts at their printed weight and a 60 g socket and bulb at the middle
    mass = [(abs(tm(PARTS[k]).volume) * 1.24e-3 * f, tm(PARTS[k]).center_mass[2]) for k, f in (('shade', 1), ('base', .45), ('bottom_plate', .6), ('bulb_holder', .8))] + [(60, 85)]
    zc = sum(m * z for m, z in mass) / sum(m for m, z in mass); foot = tm(PARTS['base']); foot = np.hypot(*foot.vertices[foot.vertices[:, 2] < .1][:, :2].T); foot = foot[foot > 58].min()
    print('about %.0f g, centre of weight %.0f mm up, foot radius %.0f mm: falls at a lean of %.0f degrees (calculated)' % (sum(m for m, z in mass), zc, foot, math.degrees(math.atan(foot / zc))))
