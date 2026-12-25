"""Soft stacked lamps: pillow tiers with a fine dotted skin. All sizes in mm. Built along Z (the way it prints); the horizontal lamp is turned afterwards."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
Q = float(os.environ.get("Q", 1))            # mesh quality: 1 = sketch, 2 = final


def qobj(name, v, quads, caps=(), mat=None, sharp=50):
    """Mesh straight from numpy arrays: quads (n,4) plus a few big end faces. Needs a fraction of the memory of from_pydata."""
    v = np.asarray(v, np.float64).reshape(-1, 3); quads = np.asarray(quads, np.int32)
    a, b, c_, d = (v[quads[:, i]] for i in range(4)); vol = float((np.einsum("ij,ij->i", a, np.cross(b, c_)) + np.einsum("ij,ij->i", a, np.cross(c_, d))).sum()) / 6
    for q in caps: p = v[np.asarray(q)]; vol += float(np.einsum("ij,ij->i", np.repeat(p[:1], len(p) - 2, 0), np.cross(p[1:-1], p[2:])).sum()) / 6
    del a, b, c_, d
    if vol < 0: quads = quads[:, ::-1]; caps = [q[::-1] for q in caps]
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", (v * MM).astype(np.float32).ravel())
    loops = np.concatenate([quads.ravel()] + [np.asarray(q, np.int32) for q in caps]); st = np.r_[np.arange(len(quads)) * 4, len(quads) * 4 + np.cumsum([0] + [len(q) for q in caps])[:-1]].astype(np.int32)
    me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops); me.polygons.add(len(st)); me.polygons.foreach_set("loop_start", st)
    me.update(calc_edges=True); assert not me.validate(), name + " had to be repaired"
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    finish(o, sharp); o["volume_mm3"] = abs(vol); return o


def plan(kind="squircle", a=75, b=75, p=3.0, cols=992, rot=0.0):
    """Closed outline sampled evenly along its length. Returns points (cols,2), outward normals, length."""
    t = np.linspace(0, TAU, 20001)[:-1]
    if kind == "squircle": x = a * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / p); y = b * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / p)
    if kind == "pebble": x = a * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / p); y = b * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / p) * (1 + .13 * x / a) + 9 * (x / a) ** 2 - 4
    xy = np.c_[x, y]; c_, s_ = math.cos(rot), math.sin(rot); xy = xy @ np.array([[c_, s_], [-s_, c_]])
    d = np.linalg.norm(np.roll(xy, -1, 0) - xy, axis=1); u = np.r_[0, np.cumsum(d)]; L = u[-1]; w = np.linspace(0, L, cols, endpoint=False)
    e = np.r_[xy, xy[:1]]; P = np.c_[np.interp(w, u, e[:, 0]), np.interp(w, u, e[:, 1])]
    T = np.roll(P, -2, 0) - np.roll(P, 2, 0); N = np.c_[T[:, 1], -T[:, 0]]; N /= np.linalg.norm(N, axis=1)[:, None]
    return P, N, L


def tier(H, phi=54, rho=1.6, n=200):
    """One pillow from groove to groove: (bulge, height, arc length). The wall never leans more than phi from upright."""
    f = math.radians(phi); r = H / (2 * math.sin(f)) - rho
    al = np.r_[np.linspace(0, f, 24)[:-1], np.linspace(f, -f, n)[:-1], np.linspace(-f, 0, 24)]
    rr = np.r_[np.full(23, rho), np.full(n - 1, r), np.full(24, rho)]
    da = np.abs(np.diff(al)); m = (al[1:] + al[:-1]) / 2; ds = da * rr[:-1]
    return np.r_[0, np.cumsum(np.sin(m) * ds)], np.r_[0, np.cumsum(np.cos(m) * ds)], np.r_[0, np.cumsum(ds)]


def resample(cols, s, q):
    return [np.interp(q, s, c_) for c_ in cols]


def normals(S):
    """Outward normals of a (rows, cols, 3) surface that closes around its columns."""
    du = np.roll(S, -1, 1) - np.roll(S, 1, 1); dv = np.gradient(S, axis=0)
    n = np.cross(du, dv); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
    return n


SHARP = float(os.environ.get("SHARP", 4))
def dots(cu, cv):
    """1 on the net, 0 in the middle of a dimple. cu, cv = phase around and along; dimples sit like on a five of a dice."""
    return 1 - (.5 + .5 * cu * cv) ** SHARP


def shell2(name, S, h, wall, mat=None, cap=False, inner_step=1, sharp=50):
    """Closed wall: outside = S moved out by h, inside = S moved in by wall. cap: the last row is a pole and is closed on both sides."""
    n = normals(S); O = S + n * h[..., None]; I = (S - n * (wall if np.isscalar(wall) else wall[..., None]))[::inner_step]
    if (len(S) - 1) % inner_step: I = np.concatenate([I, (S - n * (wall if np.isscalar(wall) else wall[..., None]))[-1:]])
    a, m, k = len(O), len(I), S.shape[1]; j = np.arange(k); j2 = (j + 1) % k; F = []
    q = lambda r0, r1: np.stack([r0 + j, r0 + j2, r1 + j2, r1 + j], -1)
    for i in range(a - 1): F.append(q(i * k, (i + 1) * k))
    o = a * k
    for i in range(m - 1): F.append(q(o + i * k, o + (i + 1) * k)[:, ::-1])
    F.append(q(o, 0))
    caps = []
    if cap: caps = [list(range((a - 1) * k, a * k)), list(range(o + (m - 1) * k, o + m * k))[::-1]]
    else: F.append(q((a - 1) * k, o + (m - 1) * k))
    return qobj(name, np.concatenate([O.reshape(-1, 3), I.reshape(-1, 3)]), np.concatenate(F), caps, mat, sharp)


def solid2(name, S, mat=None, sharp=50):
    """Closed body from a surface with flat ends."""
    a, k = S.shape[:2]; j = np.arange(k); j2 = (j + 1) % k
    F = np.concatenate([np.stack([i * k + j, i * k + j2, (i + 1) * k + j2, (i + 1) * k + j], -1) for i in range(a - 1)])
    return qobj(name, S, F, [list(range(k))[::-1], list(range((a - 1) * k, a * k))], mat, sharp)


def matte_white(layer=.2, name="PLA Matte Ivory White", scatter=.5):
    m = white(layer, scatter, name); b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = .85; b.inputs["Specular IOR Level"].default_value = .2; return m


def bulb(z, power, r=22.5, name="Bulb"):
    """Frosted globe bulb, centre at height z."""
    t = np.linspace(-math.pi / 2 + .6, math.pi / 2 - .01, 40); pts = [(r * math.cos(x), z + r * math.sin(x)) for x in t]
    a = np.array(pts); A = float(np.sum(math.pi * (a[1:, 0] + a[:-1, 0]) * np.hypot(*(a[1:] - a[:-1]).T)))
    lathe("Socket", [(5, z - 95), (13.8, z - 95), (13.8, z - 38), (5, z - 38)], plain("socket", (.82, .81, .78), .5), 64)
    lathe("Bulb neck", [(.2, z - 40), (7, z - 40), (11, z - 30), (pts[0][0], pts[0][1]), (.2, pts[0][1])], plain("neck", (.85, .85, .83), .4), 64)
    return lathe(name, [(.2, pts[0][1] + .1)] + pts + [(.2, pts[-1][1])], glow(power, A, name="bulb glass"), 96)


def ring(name, XY, NN, z, off, r, mat, m=14):
    """Thin cord lying in a groove, like the piping on a cushion. XY, NN outline and its normals; off = how far out its centre lies."""
    a = np.linspace(0, TAU, m, endpoint=False); k = len(XY); P_ = XY + NN * off
    v = np.concatenate([np.c_[P_ + NN * r * math.cos(t), np.full(k, z + r * math.sin(t))] for t in a]); j = np.arange(k); j2 = (j + 1) % k
    f = np.concatenate([np.stack([i * k + j, i * k + j2, ((i + 1) % m) * k + j2, ((i + 1) % m) * k + j], -1) for i in range(m)]); return obj(name, v, f, mat, 60)


def clean(o):
    """After the cuts: split big flat polygons with a Delaunay triangulation, so a slicer sees no zero-area triangles or doubled edges."""
    from mathutils.geometry import delaunay_2d_cdt
    bm = bmesh.new(); bm.from_mesh(o.data); v0 = bm.calc_volume()
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0008 * MM)
    for f in [f for f in bm.faces if len(f.verts) > 4 or f.calc_area() < 1e-13]:
        vs, n = list(f.verts), f.normal.copy()
        if len(vs) < 4: continue
        ax = n.orthogonal().normalized(); ay = n.cross(ax); k = len(vs)
        out, _, tris, orig, _, _ = delaunay_2d_cdt([Vector((v.co.dot(ax), v.co.dot(ay))) / MM for v in vs], [], [list(range(k))], 1, 1e-6)
        if len(out) != k or any(len(x) != 1 for x in orig): continue
        m = f.material_index; bm.faces.remove(f)
        for t in tris:
            q = [vs[orig[i][0]] for i in t]
            if bm.faces.get(q) is None: bm.faces.new(q).material_index = m
    bad = sum(not e.is_contiguous for e in bm.edges); assert not bad, f"{o.name}: {bad} bad edges after cleaning"
    assert abs(bm.calc_volume() / v0 - 1) < 1e-4, "volume changed"
    bm.to_mesh(o.data); bm.free(); return o
