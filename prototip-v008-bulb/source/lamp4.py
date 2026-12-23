"""LUMIS "Fade" (v004): a turned wood log that dissolves into waves of light. All sizes in mm, z = 0 is the underside of
the bottom plate, the cable leaves at the back (+Y). Every visible and hidden dimension is in P."""
import sys, math
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from kit import *

P = dict(
    N=18, H=266.0, twist=-114.0,                 # waves, height of the shade's rim, twist in degrees over H
    R=55.5,                                      # the log
    rv=47.2, rv_top=51.6, d0=4.2, d1=9.9, d2=3.4, z_peak=184.0, sharp=1.1,   # shade: valley radius (constant as far as the wood reaches), wave depth low / at its peak / at the rim
    wall=.91, rim=1.65, rim_h=5.0, crown=.6,    # shade wall (two lines), thicker rim, crests higher than valleys at the rim
    z_seat=24.0, fit=.5,                         # shade sits here in the wood; gap between wood and shade
    zl=37.0, zl_wave=.17, zh=150.0, b1=44.0, b2=22.0, ph=2.6, pw=1.24,   # where the wood opens, how high it climbs
    tip=.95, edge=1.5, sink=5.3,                # blade tip radius, edge rounding, how far the blades sink into the valleys
    z_body=.4, bore=50.7, ledge=43.3, ledge_h=5.6,
    plate_r=50.35, plate_z=.9,
    post_r=17.0, post_wall=1.6, z_post=253.0,
    diff_r=27.0, diff_wall=.86, z_diff=245.0,
    plug_t=16.0, plug_gap=3.0, plug_lift=.4, cap_r=16.5,
    strip_len=500.0, strip_w=8.0, strip_t=2.6, strip_z0=38.0, strip_z1=235.0, strip_bias=.06,
)
SHADE_TABS = 3
TAB_UP = 1.0          # the tabs reach this far into notches in the cap, so the cap cannot turn with your hand


def tw(z): return math.radians(P["twist"]) * np.asarray(z, float) / P["H"]
def depth(z):
    """Calm in the log, deepest just above the blades, calm again at the rim."""
    z = np.asarray(z, float)
    return P["d0"] + (P["d1"] - P["d0"]) * smooth((z - 40) / (P["z_peak"] - 40)) - (P["d1"] - P["d2"]) * smooth((z - P["z_peak"] - 6) / (P["H"] - P["z_peak"] - 10))
def valley(z): return P["rv"] + (P["rv_top"] - P["rv"]) * smooth((np.asarray(z, float) - P["z_peak"] - 6) / (P["H"] - P["z_peak"] - 10))
def crest(a): return (.5 - .5 * np.cos(P["N"] * a)) ** P["sharp"]          # 0 in a valley, 1 on a crest
def shade_r(a, z): return valley(z) + depth(z) * crest(a)
def climb(a): return P["zh"] + P["b1"] * np.sin(2 * a + P["ph"]) + P["b2"] * np.sin(a + 1)


def wood_top(a):
    """Height of the wood along each twisted line: high in the valleys, low on the crests, round tips."""
    pitch = TAU * P["R"] / P["N"]
    x = np.abs((a * P["N"] / TAU + .5) % 1 - .5) * 2                      # 0 valley, 1 crest
    k = np.round(a * P["N"] / TAU) * TAU / P["N"]                         # the blade this column belongs to
    e = climb(k) * (1 - smooth(x)) + climb(a) * smooth(x)
    lo = P["zl"] + P["zl_wave"] * (climb(a) - P["zh"])
    f = lambda t: lo + (e - lo) * np.clip(1 - t, 0, 1) ** P["pw"]
    t0 = P["tip"] / (pitch / 2); s = x * pitch / 2
    return np.where(x < t0, f(t0) + np.sqrt(np.maximum(P["tip"] ** 2 - s ** 2, 0)), f(x))


RES = 1.0


def columns(n_per, extra=()):
    """Column angles, closer together at the blade tips."""
    n_per = max(12, int(n_per * RES)); t = np.linspace(-.5, .5, n_per, endpoint=False)
    t = t * (.42 + .58 * (2 * np.abs(t)) ** 1.0) if n_per > 50 else t
    a = (np.arange(P["N"])[:, None] + t[None]).ravel() * TAU / P["N"]
    a = np.r_[a, np.asarray(extra, float)] % TAU
    a = np.unique(np.round(a, 9))
    return a


def build_body(mat):
    a = columns(84); zt = wood_top(a); n = len(a); R = P["R"]
    ds = np.gradient(np.r_[zt[-1], zt, zt[0]], np.r_[a[-1] - TAU, a, a[0] + TAU] * R)[1:-1]
    k = np.sqrt(1 + ds ** 2)
    z0 = P["z_body"]
    e = P["edge"]
    u = np.r_[np.array([0, .004, .008, .012, .016]), np.linspace(.02, .72, 56), .72 + .28 * (1 - (1 - np.linspace(0, 1, 46)[1:]) ** 1.8)][:, None]
    Z = z0 + (zt[None] - z0) * u; A = np.repeat(a[None], len(u), 0)
    d = (zt[None] - Z) / k[None]
    x = np.abs((a * P["N"] / TAU + .5) % 1 - .5) * 2
    tip = climb(np.round(a * P["N"] / TAU) * TAU / P["N"])
    Ro = R - P["sink"] * smooth((Z / tip[None] - .42) / .58)
    Ro = Ro - (e - np.sqrt(np.maximum(0, e * e - np.clip(e - d, 0, e) ** 2))) * .92
    Ro = Ro - np.clip(z0 + 1.6 - Z, 0, 1.6)                                # 45 degree bottom edge: prints clean, leaves a shadow line
    seat = P["z_seat"]
    Zi = seat + (zt[None] - seat) * u; Ri = shade_r(A, Zi) + P["fit"] * np.sqrt(1 + (depth(Zi) * P["N"] * .5 * np.abs(np.sin(P["N"] * A)) / P["rv"]) ** 2)
    di = (zt[None] - Zi) / k[None]
    Ri = Ri + .5 - np.clip(di, 0, .5)                                    # small inner edge break
    Ri = np.minimum(Ri, np.interp(u[:, 0], u[:, 0], u[:, 0])[:, None] * 0 + (R - P["sink"] * smooth((Zi / tip[None] - .42) / .58)) - 2.2)
    lh = P["ledge_h"]; low = [(P["ledge"], seat), (P["ledge"], seat - lh), (P["bore"], seat - lh - (P["bore"] - P["ledge"])), (P["bore"], z0 + .8), (P["bore"] + .8, z0)]
    one = np.ones(n)
    Rl = np.stack([r * one for r, _ in low]); Zl = np.stack([z * one for _, z in low])
    Rr = np.concatenate([Ro, Ri[::-1], Rl]); Zr = np.concatenate([Z, Zi[::-1], Zl])
    return grid("Wood body", Rr, a[None] + tw(Zr), Zr, mat, 50)


def tab_angles(): return [TAU * (10 + 6 * k) / P["N"] % TAU for k in range(SHADE_TABS)]      # one exactly at the back
def plug_z(): return P["z_post"] + P["plug_lift"]
def plug_r(): return P["rv_top"] - P["rim"] - P["plug_gap"]
TAPER = 9.0                                                                # the wood top is undercut at 45 degrees: light climbs past it and it floats


def build_shade(mat):
    half = 1.2 / 44
    ex = [t + s * half + d for t in tab_angles() for s in (-1, 1) for d in (-.0002, .0002)]
    a = columns(44, ex); n = len(a)
    H, z0 = P["H"], P["z_seat"]
    zt = H - P["crown"] * (1 - crest(a))
    zg = np.unique(np.r_[np.linspace(z0, H - 24, 150), np.linspace(H - 24, H - P["crown"] - 3, 44), *(plug_z() + TAPER - 1.6 + TAB_UP + np.array([-1.0, 0, 1.74, 1.76]))])
    top = H - P["crown"] - 3
    Z = np.repeat(zg[:, None], n, 1)
    f = np.linspace(0, 1, 7)[1:, None]; Z = np.concatenate([Z, top + (zt[None] - top) * f])
    A = np.repeat(a[None], len(Z), 0); R = shade_r(A, Z)
    h = 1e-4
    da = (shade_r(A + h, Z) - shade_r(A - h, Z)) / (2 * h)
    w = P["wall"] + (P["rim"] - P["wall"]) * np.clip((Z - (H - P["rim_h"] - 2)) / 1.6, 0, 1)
    Ri = R - w * np.sqrt(1 + (da / R) ** 2 + (np.radians(P["twist"]) / H * da) ** 2)
    on = np.zeros(n, bool)
    for t in tab_angles(): on |= np.abs((a - t + math.pi) % TAU - math.pi) < half
    tip = plug_r() - 1.6; zc = plug_z() + TAPER - 1.6 + TAB_UP                     # three small tabs under the edge of the wood top; its 45 degree cone rests on them
    up = tip + (Z - zc) + .05; down = tip + (zc - 1.0 - Z)
    tab = np.maximum(np.maximum(up, down), tip); tab = np.where(Z > zc + 1.75, 99, tab)
    Ri = np.where(on[None], np.minimum(Ri, tab), Ri)
    q = np.linspace(0, math.pi, 7)[1:-1][:, None]; mid, hw = (R[-1] + Ri[-1]) / 2, (R[-1] - Ri[-1]) / 2
    Rr = mid + hw * np.cos(q); Zr = zt[None] + np.minimum(hw, .85) * np.sin(q)
    RR = np.concatenate([R, Rr, Ri[::-1]]); ZZ = np.concatenate([Z, Zr, Z[::-1]])
    return grid("Shade", RR, a[None] + tw(ZZ), ZZ, mat, 45)


def build_plug(mat):
    a = np.linspace(0, TAU, 384, endpoint=False)
    z0 = plug_z(); z1 = z0 + P["plug_t"]; o = np.ones_like(a); c = P["cap_r"] + .35; R = plug_r(); e = 2.2; zs = z1 - 6.5
    rows = [(R - TAPER, z0), (R, z0 + TAPER)]
    rows += [(R - e + e * math.cos(t), z1 - e + e * math.sin(t)) for t in np.linspace(0, math.pi / 2, 9)]
    rows += [(c + .8, z1), (c, z1 - .8), (c, zs), (15.4, zs), (15.4, z0 + 3.4), (8.6, z0 + 3.4), (8.6, z0)]
    Rr = np.stack([r * o for r, _ in rows]); Z = np.stack([z * o for _, z in rows])
    return grid("Wood top", Rr, np.repeat(a[None], len(rows), 0), Z, mat, 35)


def build_cap(mat, engrave=True):
    z1 = plug_z() + P["plug_t"] + .8; z0 = z1 - 5.6; r = P["cap_r"]
    n, m = 720, 110
    a = np.linspace(0, TAU, n, endpoint=False); s = np.linspace(1, .02, m)
    q = np.linspace(0, math.pi / 2, 7)
    rows = [((r - .4) * np.ones(n), z0 * np.ones(n)), (r * np.ones(n), (z0 + .4) * np.ones(n))]
    rows += [((r - 1.2 + 1.2 * math.cos(t)) * np.ones(n), (z1 - 1.2 + 1.2 * math.sin(t)) * np.ones(n)) for t in q]
    for t in s[1:]:
        rr = (r - 1.2) * t
        dish = .9 * (1 - (rr / (r - 1.2)) ** 2)
        g = 0.0
        if engrave:                                                      # the lamp seen from above: 18 twisted cuts, one for each wave
            q18 = a * P["N"] + 2.0 * (rr / r) * 6.0; ph = q18 % TAU - math.pi
            kk = np.floor(q18 / TAU) * TAU / P["N"]; inner = 6.6
            w = np.abs(ph) / P["N"] * rr * .8
            g = .6 * smooth((rr - inner) / .7) * smooth((r - 2.4 - rr) / .7) * smooth((.62 - w) / .3)
        rows.append((rr * np.ones(n), (z1 - dish) - g * np.ones(n)))
    top = np.stack([x[0] for x in rows]); zz = np.stack([x[1] for x in rows])
    low = [(.3, z0 + 2.6), (3.1, z0 + 2.6), (3.1, z0)]                    # socket for the switch's plunger
    top = np.concatenate([top, np.stack([x * np.ones(n) for x, _ in low])]); zz = np.concatenate([zz, np.stack([z * np.ones(n) for _, z in low])])
    return grid("Button cap", top, np.repeat(a[None], len(top), 0), zz, mat, 40)


# ---------------------------------------------------------------- light parts
def strip_z(f): return P["strip_z0"] + (P["strip_z1"] - P["strip_z0"]) * (f + P["strip_bias"] * np.sin(np.pi * f) / 2)


def strip_turns():
    f = np.linspace(0, 1, 2001); dz = np.gradient(strip_z(f), f)
    return float(np.mean(np.sqrt(np.maximum(P["strip_len"] ** 2 - dz ** 2, 1)))) / (TAU * (P["post_r"] + .5))


START = math.radians(100)


def build_post(mat):
    """LED post: screw flange at the bottom, a guide ridge for the strip, a shelf for the switch at the top."""
    r, w, H = P["post_r"], P["post_wall"], P["z_post"]; t = strip_turns()
    a = np.linspace(0, TAU, 180, endpoint=False); z0 = 4.4
    zz = np.r_[np.arange(z0 + 10, H - .6, .5), H - .5, H]
    Z = np.repeat(zz[:, None], 180, 1); A = np.repeat(a[None], len(zz), 0); b = np.zeros_like(Z)
    bf = ((A - START) % TAU) / TAU / t
    for k in range(int(t) + 1):
        f = bf + k / t; line = strip_z(np.clip(f, 0, 1)) - P["strip_w"] / 2 - 1.0
        b = np.maximum(b, np.where(f <= 1, .8 - np.abs(Z - line), 0))
    Ro = r + np.clip(b, 0, .8); Ro[-1] -= .5
    o = np.ones(180)
    ri = r - w; low = [(6.1, H), (6.1, H - 5), (ri, H - 5 - (ri - 6.1)), (ri, z0), (23.6, z0), (24.0, z0 + .4), (24.0, z0 + 5), (r + 0, z0 + 5 + 0.01)]
    R = np.concatenate([Ro, np.stack([x * o for x, _ in low])]); ZZ = np.concatenate([Z, np.stack([z * o for _, z in low])])
    return grid("LED post", R, np.repeat(a[None], len(R), 0), ZZ, mat, 40)


def build_diffuser(mat):
    r, w, z1 = P["diff_r"], P["diff_wall"], P["z_diff"]; z0 = 3.7
    pts = [(r, z0), (r, z1 - .5), (r - .5, z1), (21.2, z1), (21.2, z1 - 1.0), (r - w, z1 - 1.0), (r - w, z0)]
    return lathe("Diffuser", pts, mat, 256, 35)


def build_strip():
    """LED strip envelope plus 30 LEDs."""
    t = strip_turns(); f = np.linspace(0, 1, 500); a = START + f * t * TAU; z = strip_z(f)
    r0, r1 = P["post_r"] + .06, P["post_r"] + 1.0
    v = np.stack([np.stack([r * np.cos(a), r * np.sin(a), z + d], -1) for r, d in ((r0, -4), (r1, -4), (r1, 4), (r0, 4))], 1).reshape(-1, 3); n = 500
    fa = [(i * 4 + k, (i + 1) * 4 + k, (i + 1) * 4 + (k + 1) % 4, i * 4 + (k + 1) % 4) for i in range(n - 1) for k in range(4)] + [(0, 1, 2, 3), (4 * n - 1, 4 * n - 2, 4 * n - 3, 4 * n - 4)]
    s = obj("LED strip", v, fa, plain("strip", (.75, .74, .7)))
    lv, lf = [], []
    for i in range(30):
        g = (i + .5) / 30; q = START + g * t * TAU; zz = float(strip_z(np.array(g))); c_, s_ = math.cos(q), math.sin(q); r = P["post_r"] + 2.6
        for u, w in ((-1.4, -1.75), (1.4, -1.75), (1.4, 1.75), (-1.4, 1.75)): lv.append((r * c_ - u * s_, r * s_ + u * c_, zz + w))
        lf.append(tuple(range(4 * i, 4 * i + 4)))
    me = bpy.data.meshes.new("LEDs"); me.from_pydata((np.array(lv) * MM).tolist(), [], lf); o = bpy.data.objects.new("LEDs", me); bpy.context.scene.collection.objects.link(o)
    return s, o


# ---------------------------------------------------------------- bottom plate (booleans)
def volume(o):
    bm = bmesh.new(); bm.from_mesh(o.data); v = bm.calc_volume(signed=True); bm.free(); return v


def box(r0, r1, w, z0, z1, deg):
    c_, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    v = [(x * c_ - y * s_, x * s_ + y * c_, z) for z in (z0, z1) for x, y in ((r0, -w / 2), (r1, -w / 2), (r1, w / 2), (r0, w / 2))]
    return obj("cut", v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])


def pin(r, z0, z1, at=0.0, deg=0.0, n=48):
    x, y = at * math.cos(math.radians(deg)), at * math.sin(math.radians(deg)); a = np.linspace(0, TAU, n, endpoint=False) + .013
    v = np.concatenate([np.c_[x + r * np.cos(a), y + r * np.sin(a), np.full(n, z)] for z in (z0, z1)])
    return obj("cut", v, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])


def boolean(a, tools, op):
    for t in [a, *tools]: assert volume(t) > 0, t.name + " is inside out"
    for t in tools:
        m = a.modifiers.new("b", "BOOLEAN"); m.object, m.operation, m.solver = t, op, "MANIFOLD"
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(a.evaluated_get(dg), depsgraph=dg)
    assert len(me.polygons), a.name + ": empty boolean"
    a.modifiers.clear(); old = a.data; a.data = me; bpy.data.meshes.remove(old)
    for t in tools: d = t.data; bpy.data.objects.remove(t); bpy.data.meshes.remove(d)
    return a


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


POST_SCREWS = (30, 150, 270)
TURN = 10 + 20 * 2 + P["twist"] * P["z_seat"] / P["H"] - 50          # turns the hole pattern so the long screws stand under a crest of the shade
BODY_SCREWS = tuple(d + TURN for d in (50, 170, 290))
SCREW_R = 46.3
FEET, FOOT_R = tuple(d + TURN for d in (5, 65, 125, 185, 245, 305)), 44.0
CAB = 7.4                                # room for a mains lamp cable, up to 6.5 mm


def build_plate(mat):
    """White bottom, hidden inside the wood: weight tray, post screws, air slots, cable channel with a tie pocket, three pillars for the body screws."""
    R, zb = P["plate_r"], P["plate_z"]; roof = P["z_seat"] - P["ledge_h"]                # inner end of the 45 degree roof in the wood
    m = solid("Bottom", [(R - .4, zb), (R, zb + .4), (R, 4.4)], None, 256)
    ring = lambda a, b, z0, z1: lathe("ring", [(a, z0), (b, z0), (b, z1), (a, z1)], None, 192)
    top = 18.0; hw = 5.2 / SCREW_R
    add = [ring(28.6, 30.2, 4.3, top), ring(39.4, 41, 4.3, top), box(29, 40.5, 18.5, 4.3, top, 90)]
    for d in BODY_SCREWS:                                                                # pillar, its top follows the roof of the wood
        t = np.linspace(-hw, hw, 13) + math.radians(d); v, f = [], []; k = len(t)
        for r_, z_ in ((40.6, 4.3), (R - .2, 4.3), (R - .2, roof - (R - .2 - P["ledge"]) - .2), (43.6, roof - .5), (40.6, roof - .5)):
            v.append(np.c_[r_ * np.cos(t), r_ * np.sin(t), np.full(k, z_)])
        v = np.concatenate(v); f = [(i * k + j, i * k + j + 1, ((i + 1) % 5) * k + j + 1, ((i + 1) % 5) * k + j) for i in range(5) for j in range(k - 1)]
        f += [tuple(i * k for i in range(5)), tuple(i * k + k - 1 for i in range(5))[::-1]]
        add.append(obj("pillar", v, f))
    m = boolean(m, add, "UNION")
    cut = [box(12.0, R + 3, CAB, 1.9, 9.4, 90), box(26, 42, CAB + .02, 1.9, top + 1, 90), box(32.0, 37.5, 13.0, 1.9, top + 1, 90)]
    for r_, rh, zh_, up, ds in ((20.8, 3.1, 2.7, 6, POST_SCREWS), (SCREW_R, 2.9, 5.9, 20, BODY_SCREWS)):      # screw recesses; two straight steps of one layer, so no ring prints in the air
        for d in ds: cut += [pin(1.7, -1, up, r_, d, 32), pin(rh, -1, zh_, r_, d), box(r_ - 1.7, r_ + 1.7, 2 * math.sqrt(rh ** 2 - 1.7 ** 2) - .02, 0, zh_ + .2, d), box(r_ - 1.7, r_ + 1.7, 3.4, 0, zh_ + .4, d)]
    for d in FEET: cut.append(pin(5.2, -1, zb + .8, FOOT_R, d, 64))
    for k in range(12):
        d = 20 + 30 * k + TURN
        if abs((d - 90 + 180) % 360 - 180) > 16 and all(abs((d - b_ + 180) % 360 - 180) > 12 for b_ in BODY_SCREWS): cut.append(box(42.6, 47.6, 9.6, -1, 6, d))
    m = boolean(m, cut, "DIFFERENCE")
    m.data.materials.clear(); m.data.materials.append(mat); clean(m); finish(m, 35)
    return m


def finish_post(o):
    cut = [pin(1.3, 3, 8.6, 20.8, d, 32) for d in POST_SCREWS] + [pin(1.3, P["z_post"] - 7, P["z_post"] + 1, 12.2, d, 32) for d in (0, 180)]
    cut += [box(13, 20, 7, 11, 19, 90)]                                 # window for the switch wires
    boolean(o, cut, "DIFFERENCE"); clean(o); finish(o, 40); return o


def finish_diffuser(o):
    boolean(o, [box(24, 30, 9, 2, 12, 90)] + [box(24, 30, 12, 6, 11, d) for d in (0, 180, 270)], "DIFFERENCE"); clean(o); finish(o, 35); return o


def finish_plug(o):
    z = P["z_post"]
    boolean(o, [pin(1.7, z - 1, z + 4, 12.2, d, 32) for d in (0, 180)], "DIFFERENCE"); clean(o); finish(o, 40); return o


def finish_body(o):
    """Pilot holes for three screws from below, and a small arch at the back for the cable (it also keys body and plate together)."""
    w_ = CAB / 2 + .1; h_ = 5.6; arch = [(-w_ + .003, -1), (w_ + .003, -1), (w_ + .003, h_)] + [(w_ * math.cos(t) + .003, h_ + w_ * math.sin(t)) for t in np.linspace(0, math.pi, 13)[1:-1]] + [(-w_ + .003, h_)]
    k = len(arch); v = [(-x, y, z) for y in (47.0, 58.0) for x, z in arch]
    f = [tuple(range(k))[::-1], tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)]
    boolean(o, [pin(1.7, 5, P["z_seat"] + .5, SCREW_R, d, 32) for d in BODY_SCREWS] + [obj("arch", v, f)], "DIFFERENCE"); clean(o); finish(o, 50); return o


def build(tone="Black Walnut", lit=False, watts=.75, leds=True, tone_top=None):
    """All parts in place. watts = light power: a 3 W strip at about 85 lm/W."""
    W = wood(tone); W2 = white(.2, name="White top") if tone_top == "white" else wood(tone_top) if tone_top else W; Wh = white(.2, name="White PLA"); Ws = white(.16, name="Shade PLA")
    parts = dict(body=finish_body(build_body(W)), shade=build_shade(Ws), plate=build_plate(Wh), post=finish_post(build_post(Wh)),
                 diffuser=finish_diffuser(build_diffuser(Wh)), plug=finish_plug(build_plug(W2)), cap=build_cap(W2))
    if leds:
        s, l = build_strip(); area_ = 30 * 2.8 * 3.5
        m, nt, b = __import__("kit")._nodes("LED chips"); rgb = np.array(blackbody(2850)); lum = float(rgb @ [.2126, .7152, .0722])
        b.inputs["Emission Color"].default_value = (*(rgb / lum), 1); b.inputs["Emission Strength"].default_value = (watts if lit else 0) / (math.pi * area_ * 1e-6)
        b.inputs["Base Color"].default_value = (.8, .7, .3, 1); l.data.materials.append(m)
        ge = nt.nodes.new("ShaderNodeNewGeometry"); mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value = b.inputs["Emission Strength"].default_value; mr.inputs[4].default_value = 0   # LEDs shine outwards only
        nt.links.new(ge.outputs["Backfacing"], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs["Emission Strength"])
        parts["strip"], parts["leds"] = s, l
    felt = plain("felt", (.05, .045, .04), .95)
    for i, d in enumerate(FEET):
        f = pin(5, -1.2, P["plate_z"] + .8, FOOT_R, d, 64); f.name = f"felt{i}"; f.data.materials.append(felt)
    return parts


def lift(dz=1.2):
    """Stand the lamp on the floor (z = 0): the felt feet raise it."""
    for o in bpy.data.objects:
        if o.type in ("MESH", "CURVE") and o.name != "backdrop" and o.name != "Cable": o.location.z += dz * MM


def cable(mat=None):
    """USB cable, 3.6 mm, leaving through the arch at the back and lying on the table."""
    cu = bpy.data.curves.new("Cable", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 1.8 * MM; cu.bevel_resolution = 6; sp = cu.splines.new("BEZIER")
    pts = [((0, 38, 4.2), (0, 9, 0)), ((0, 62, 2.6), (0, 8, -1.2)), ((14, 105, .15), (12, 22, 0)), ((120, 165, .15), (60, 14, 0)), ((420, 150, .15), (120, -10, 0))]
    sp.bezier_points.add(len(pts) - 1)
    for b, (p, h) in zip(sp.bezier_points, pts):
        p, h = Vector(p) * MM, Vector(h) * MM; b.co = p; b.handle_left = p - h; b.handle_right = p + h
    o = bpy.data.objects.new("Cable", cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(mat or plain("cable", (.60, .52, .42), .85)); return o


# ---------------------------------------------------------------- light measured from the real LEDs
def use_profile(pr, on=True):
    """Swap post, strip and diffuser for one tube that gives exactly the light measured on the outside of the diffuser (light.npz)."""
    for n in ("LED post", "LED strip", "LEDs", "Diffuser"):
        o = bpy.data.objects.get(n)
        if o: o.hide_render = True
    M = pr["L"]; nz, na = M.shape; z = pr["z"]; a = pr["a"]
    r = P["diff_r"]; v = [(r * math.cos(t), r * math.sin(t), h) for h in z for t in a]
    f = [(i * na + j, i * na + (j + 1) % na, (i + 1) * na + (j + 1) % na, (i + 1) * na + j) for i in range(nz - 1) for j in range(na)]
    me = bpy.data.meshes.new("core"); me.from_pydata((np.array(v) * MM).tolist(), [], f); me.shade_smooth()
    at = me.attributes.new("glow", "FLOAT", "POINT"); at.data.foreach_set("value", M.ravel().astype(np.float32))
    o = bpy.data.objects.new("core", me); bpy.context.scene.collection.objects.link(o)
    m, nt, b = __import__("kit")._nodes("Diffuser glow"); b.inputs["Base Color"].default_value = (.8, .79, .76, 1)
    rgb = np.array(blackbody(2850)); lum = float(rgb @ [.2126, .7152, .0722]); b.inputs["Emission Color"].default_value = (*(rgb / lum), 1)
    n = nt.nodes.new("ShaderNodeAttribute"); n.attribute_name = "glow"; g = nt.nodes.new("ShaderNodeMath"); g.operation = "MULTIPLY"; g.inputs[1].default_value = 1.0 if on else 0.0
    nt.links.new(n.outputs["Fac"], g.inputs[0]); nt.links.new(g.outputs[0], b.inputs["Emission Strength"]); me.materials.append(m)
    o.location.z = bpy.data.objects["Shade"].location.z
    return o
