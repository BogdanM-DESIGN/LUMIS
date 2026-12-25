"""The two soft lamps, as printable parts. mm. Each part is one closed solid.
Lamp 1 stands: z = 0 is the table. Lamp 2 is built standing on its small end (z = its length) and laid down with LAY.
Sections are written as (d, z): d = distance outside the groove line, z = height."""
import os
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from soft import *
WALL, NET = .8, 1.2                       # thinnest white wall (two lines), and how much the net between the dimples adds
SPD = int(8 * Q); RS = max(4, int(4 * Q)) # samples per dimple around, rows per half dimple upwards


# ---------------------------------------------------------------- profiles
def pillow(H, phi, start="groove", end="groove", rho=1.6, lip=0., n=200):
    """Pillow as (d, z, lean, length). end="lip": the wall runs straight on past the groove, inwards, by lip mm. end="mid": stops at the widest line."""
    f = math.radians(phi); r = H / (2 * math.sin(f)) - rho; a0 = np.linspace(0, f, 16)
    al = np.r_[a0[:-1], np.linspace(f, -f, n)]; rr = np.r_[np.full(15, rho), np.full(n - 1, r)]
    if end == "groove": al = np.r_[al, np.linspace(-f, 0, 16)[1:]]; rr = np.r_[rr, np.full(15, rho)]
    m = (al[1:] + al[:-1]) / 2; ds = np.abs(np.diff(al)) * rr; d, z, s = (np.r_[0, np.cumsum(x)] for x in (np.sin(m) * ds, np.cos(m) * ds, ds))
    if end == "mid": k = np.argmax(d) + 1; al, d, z, s = al[:k], d[:k], z[:k], s[:k]
    if end == "lip":                      # first back to the groove line, then lip mm further in
        q = np.linspace(0, (d[-1] + lip) / math.sin(f), 24)[1:]; d, z, s, al = np.r_[d, d[-1] - q * math.sin(f)], np.r_[z, z[-1] + q * math.cos(f)], np.r_[s, s[-1] + q], np.r_[al, np.full(23, -f)]
    return d, z, al, s


class Body:
    """Outline C with normals N, size k(z) and sideways move sh(z)."""
    def __init__(b, C, N, L, n, k, sh=None): b.C, b.N, b.L, b.n, b.k, b.sh = C, N, L, n, k, sh or (lambda z: (0., 0.)); b.cols = len(C)
    def row(b, d, z, ref=None):            # ref: height whose outline is used, for parts that must slide straight into each other
        r = z if ref is None else ref; return np.c_[b.C * b.k(r) + b.N * d + np.array(b.sh(r)), np.full(b.cols, z)]
    def rows(b, prof): return np.stack([b.row(*q) for q in prof])
    def at(b, s, d, z):                   # point at share s of the outline
        i = int(round(s * b.cols)) % b.cols; p = b.C[i] * b.k(z) + b.N[i] * d + np.array(b.sh(z)); return p, b.N[i]
    def near(b, x, y):                    # share of the outline closest to (x, y)
        return int(np.argmin(np.hypot(b.C[:, 0] - x, b.C[:, 1] - y))) / b.cols
    def skin(b, Hs, z0, phi, start_ph=0, end="lip", lip=4.5):
        """Dotted wall over several pillows: surface rows, dot phase, fade."""
        dd, zz, ph, z_, p_ = [], [], [], z0, 0; ll = []
        for i, H in enumerate(Hs):
            last = i == len(Hs) - 1; e = end if last else "groove"; d, z, al, s = pillow(H, phi, end=e, lip=lip); full = pillow(H, phi)[3][-1]
            m = max(2, round(full / (b.L * float(b.k(z_ + H / 2)) / b.n / 2) / 2) * 2); st = full / m / RS; q = np.arange(0, s[-1] + st * .3, st); q = np.minimum(q, s[-1])
            if not last: q = np.linspace(0, full, m * RS + 1)[:-1]
            dd.append(np.interp(q, s, d)); zz.append(np.interp(q, s, z) + z_); ll.append(np.interp(q, s, al)); ph.append(p_ + q / st / RS); z_ += H; p_ += m
        dd, zz, ph, b.lean = (np.concatenate(x) for x in (dd, zz, ph, ll)); return b.rows(zip(dd, zz)), ph, dd, zz
    def dome(b, E, ze, k0, r0, a0, sgn=1):
        """Soft closed end from outline E at height ze."""
        x = getattr(b, "ext", 0); c0 = np.c_[np.clip(E[:, 0], -x, x), np.zeros(len(E))] if x else (E.max(0) + E.min(0)) / 2          # a long lamp closes on a ridge, a square one on a point
        Rm = np.linalg.norm(E - c0, axis=1).mean(); a0 = math.radians(a0); R2 = (Rm - r0 * (1 - math.cos(a0))) / math.cos(a0)
        al = np.r_[np.linspace(0, a0, 200)[:-1], np.linspace(a0, math.pi / 2, 400)]; rr = np.where(al < a0, r0, R2); da = np.diff(al); mm = (al[1:] + al[:-1]) / 2; dl = da * rr[1:]
        x = np.r_[0, np.cumsum(-np.sin(mm) * dl)]; y = np.r_[0, np.cumsum(np.cos(mm) * dl)]; kk = np.clip(1 + x / Rm, 0, 1)
        x_ = getattr(b, "ext", 0); ph = np.r_[0, np.cumsum(dl / (b.L * k0 * (.45 + .55 * kk[1:] if x_ else np.maximum(kk[1:], .06)) / b.n / 2))]; q = np.arange(1, int(ph[-1] * RS)) / RS; K, Y = np.interp(q, ph, kk), np.interp(q, ph, y); w = K > .03; K, Y, q = K[w], Y[w], q[w]
        ln = np.interp(q, ph, np.r_[0, np.cumsum(dl)]); w = [0]                     # rows closer than 0.35 mm say nothing to a printer: leave them out
        for i in range(1, len(q)):
            if ln[i] - ln[w[-1]] >= .35 or i == len(q) - 1: w.append(i)
        K, Y, q = K[w], Y[w], q[w]
        return np.concatenate([c0 + (E - c0)[None] * K[:, None, None], np.repeat((ze + sgn * Y)[:, None, None], b.cols, 1)], -1), q, K


def net(b, ph, fade):
    """Height of the net. Shallower where the wall leans outwards, so the printer never has to draw a dimple in the air."""
    le = np.r_[np.degrees(b.lean), np.zeros(len(ph))][:len(ph)]; fade = fade * (1 - .5 * smooth((le - 20) / 25))
    cu = np.cos(TAU * b.n * np.arange(b.cols) / b.cols)[None]; cv = np.cos(math.pi * ph)[:, None]; return NET * (dots(cu, cv) * fade[:, None] + (1 - fade[:, None]) * .75)


def loop(name, rows, mat, sharp=40, caps=False):
    """Solid from rows of points going once around its section. caps: the section starts and ends on the axis."""
    R = np.concatenate([r if r.ndim == 3 else r[None] for r in rows]); m, k = R.shape[:2]; j = np.arange(k); j2 = (j + 1) % k
    q = lambda a, c_: np.stack([a * k + j, a * k + j2, c_ * k + j2, c_ * k + j], -1); F = [q(i, i + 1) for i in range(m - 1)]
    if not caps: F.append(q(m - 1, 0))
    return qobj(name, R, np.concatenate(F), [list(range(k))[::-1], list(range((m - 1) * k, m * k))] if caps else [], mat, sharp)


# ---------------------------------------------------------------- small solids for joints and screws
def cyl(r0, r1, z0, z1, x=0., y=0., n=40):
    a = np.linspace(0, TAU, n, endpoint=False) + .013; v = np.concatenate([np.c_[x + r * np.cos(a), y + r * np.sin(a), np.full(n, z)] for r, z in ((r0, z0), (r1, z1))])
    return obj("tool", v, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])


def prism(poly, w, P, NN, T=None):
    """Block: outline poly in (d, z), w wide along the outline, standing at point P with direction NN."""
    p = np.asarray(poly, float); T = np.array([-NN[1], NN[0]]) if T is None else T; k = len(p)
    v = np.concatenate([np.c_[P[None] + p[:, :1] * NN[None] + T[None] * s, p[:, 1]] for s in (-w / 2, w / 2)])
    return obj("tool", v, [tuple(range(k)), tuple(range(k, 2 * k))[::-1]] + [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)])


def vol(o):
    me = o.data; me.calc_loop_triangles(); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3) / MM; t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); t = t.reshape(-1, 3)
    return float(np.einsum("ij,ij->i", co[t[:, 0]], np.cross(co[t[:, 1]], co[t[:, 2]])).sum()) / 6


def cut(a, tools, op="DIFFERENCE"):
    """Boolean with every tool; both sides are closed and checked."""
    mats = list(a.data.materials); nm = a.name
    for t in tools: assert vol(t) > 0, "tool inside out"
    for t in tools: m = a.modifiers.new("b", "BOOLEAN"); m.object, m.operation, m.solver = t, op, "MANIFOLD"
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(a.evaluated_get(dg), depsgraph=dg); assert len(me.polygons), nm + ": empty boolean"
    a.modifiers.clear(); old = a.data; a.data = me; bpy.data.meshes.remove(old); me.name = nm; me.materials.clear(); [me.materials.append(m) for m in mats]
    if me.materials: me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32))
    for t in tools: d = t.data; bpy.data.objects.remove(t); bpy.data.meshes.remove(d)
    clean(a); finish(a, 40); return a


def white_shade(name, b, Hs, z0, phi, flange, flange_h, gap_end, mat, clampy=None):
    """Glowing part open at both ends: flange (flat, on the bed) below, leaning lip above that carries the closing piece."""
    S, ph, dd, zz = b.skin(Hs, z0, phi, end="lip"); 
    if clampy is not None: S = clampy(S)
    top = z0 + sum(Hs); u = np.arange(len(S)); i_g = np.argmax((zz > top - 6) & (dd < .6)) or len(S); fade = smooth(u / (2 * RS)) * (1 - smooth((u - i_g + 2 * RS) / (2 * RS)))
    n = normals(S); O = S + n * (net(b, ph, fade) * (1 if True else 0))[..., None]
    lipk = smooth((u - i_g + RS) / RS)[:, None, None]; O = O * (1 - lipk) + (S + n * 1.0) * lipk; O[0, :, 2] = z0             # the lip itself is thin and plain
    inn = [r for r, z in zip((S - n * WALL)[::2], zz[::2]) if z > z0 + flange_h + .6]
    return loop(name, [O, np.stack(inn[::-1]), b.row(flange, z0 + flange_h, z0), b.row(flange, z0)], mat), top


def white_lid(name, b, H, z0, phi, r0, a0, mat, clampy=None):
    """The last pillow, closed with a soft dome."""
    S, ph, dd, zz = b.skin([H], z0, phi, end="mid"); S2, q2, K = b.dome(S[-1, :, :2], zz[-1], float(b.k(zz[-1])), r0, a0); S = np.concatenate([S, S2]); ph = np.r_[ph, ph[-1] + q2]
    if clampy is not None: S = clampy(S)
    fade = np.r_[smooth(np.arange(len(dd)) / (2 * RS)), smooth((K - .16) / .5)]; n = normals(S); O = S + n * net(b, ph, fade)[..., None]; O[0, :, 2] = z0; I = (S - n * WALL)[::2]; zi = np.r_[zz, np.full(len(S2), 1e9)][::2]
    inn = I[np.argmax(zi > z0 + 3.4):]
    return loop(name, [O[::-1], b.row(-.9, z0)[None], b.row(-1.4, z0 + .7)[None], b.row(-1.4, z0 + 2.2)[None], inn], mat, caps=True)


def fins(b, zg, gap, w=1.8, count=8, off=.5):
    """Small supports on the lip: they hold the closing piece gap mm above the groove, centred, so air can pass all the way round."""
    out = []
    for i in range(count):
        P, NN = b.at((i + off) / count, 0, zg); out.append(prism([(-.35, zg - .4), (-.35, zg + gap), (-1.85, zg + gap), (-1.85, zg + 6), (-2.4, zg + 6.6), (-3.8, zg + 6.6), (-3.8, zg + 2.2), (-1.8, zg + .6)], w, P, NN))
    return out


GAP = 1.9


# ================================================================ lamp 1, vertical
def lamp1(dark="Black Walnut", light="White Oak", power=.75, parts=None):
    A, H, phi, n = 75, 44., 52, 120; Z0 = 10.; RING = 2.8; C, N, L = plan(a=A, b=A, p=3.1, cols=n * SPD); k = lambda z: 1 - .05 * np.clip((np.asarray(z, float) - Z0) / (H * 5), 0, 1.2); b = Body(C, N, L, n, k)
    Wd, Wl, Wh, Wf = wood(dark), wood(light), matte_white(), white(.2, name="PLA Matte inside"); p = {}; zt = Z0 + H; zs = zt + RING; half = lambda s: s
    # --- base pillow, hollow: d, z of the outside; inside 2.4 mm in; deck and collar that centre the shade
    d, z, al, s = pillow(H, phi); T = 2.4; di, zi = d - (T - .9) * np.cos(al), z + (T - .9) * np.sin(al); o_ = [(x + .9 * math.cos(a), y + Z0 - .9 * math.sin(a)) for x, y, a in zip(d[::3], z[::3], al[::3])]
    inner = [(x, y + Z0) for x, y in zip(di, zi)]; line = lambda y: -9.7 + (zt - y)                    # 45 degree underside of the deck
    keep = [(x, y) for x, y in inner if y > Z0 + 3.6 and x < line(y)]; keep = [q for i, q in enumerate(keep) if i % 3 == 0]; keep = [q for q in keep if q[1] < zt - 4]
    ytop = keep[-1][1]; sec = o_ + [(-7.3, zt), (-7.3, zt + 9.4, zt), (-7.9, zt + 10, zt), (-9.1, zt + 10, zt), (-9.7, zt + 9.4, zt), (-9.7, zt)] + [(line(ytop + .5), ytop + .5)] + keep[::-1] + [(-10, Z0 + 3.2), (-10, Z0)]
    B = loop("Base", [b.rows(sec)], Wd); FR = 74.; feet = [(FR * math.cos(math.radians(45 + 90 * i)), FR * math.sin(math.radians(45 + 90 * i))) for i in range(4)]
    cut(B, [cyl(6.3, 6.3, Z0, Z0 + 14, x, y) for x, y in feet], "UNION"); SC = [b.at((i + .5) / 4, -3.6, zt)[0] for i in range(4)]; SC = [b.at(i / 4, -3.6, zt)[0] for i in range(4)]
    cut(B, [cyl(1.3, 1.3, Z0 - 1, Z0 + 11, x, y) for x, y in feet] + [cyl(1.7, 1.7, zt - 9, zt + 1, *q) for q in SC] + [cyl(3.3, 3.3, zt - 22, zt - 3.2, *q) for q in SC] + [prism([(-30, Z0 - 1), (12, Z0 - 1), (12, Z0 + 7.4), (-30, Z0 + 7.4)], 7.4, *b.at(.25, 0, Z0))])
    p["base"] = B
    # --- bottom plate with the four feet
    P = solid2("Bottom plate", b.rows([(-3, Z0 - 3), (-3, Z0)]), Wd); cut(P, [cyl(5.6, 7, 0, Z0 - 2.9, x, y) for x, y in feet], "UNION")
    HS = [(20.8 * math.cos(math.radians(a)), 20.8 * math.sin(math.radians(a))) for a in (30, 150, 270)]; slots = [cyl(3, 3, Z0 - 5, Z0 + 1, *q) for q in [(0., 0.)] + [(7.6 * math.cos(x), 7.6 * math.sin(x)) for x in np.radians(np.arange(6) * 60)]]      # air comes in under the holder, where no light leaks out
    cut(P, [cyl(1.7, 1.7, -1, Z0 + 1, x, y) for x, y in feet] + [cyl(3.4, 3.4, -1, Z0 - 4.4, x, y) for x, y in feet] + [cyl(1.7, 1.7, 0, Z0 + 1, *q) for q in HS] + slots + [prism([(-1, Z0 - 5), (1, Z0 - 5), (1, Z0 + 1), (-1, Z0 + 1)], 4.4, np.array([x, 60.]), np.array([1., 0.])) for x in (-6.2, 6.2)]); p["plate"] = P
    # --- thin light line between wood and white
    r_ = 1.2; q = [(-7, zt), (1.6, zt), (2.4, zt + .5)] + [(2.8 - r_ + r_ * math.cos(a), zt + RING - r_ + r_ * math.sin(a)) for a in np.linspace(0, math.pi / 2, 7)] + [(-7, zt + RING)]
    R = loop("Light line", [b.rows(q)], Wl); cut(R, [cyl(1.7, 1.7, zt - 1, zs + 1, *v) for v in SC]); p["ring"] = R
    # --- shade: three pillows, open; and the closed top pillow
    S, zg = white_shade("Shade", b, [H] * 3, zs, phi, -7., 2.4, GAP, Wh); cut(S, fins(b, zg, GAP) + [cyl(3.4, 3.4, zs, zs + 6.4, *v) for v in SC], "UNION"); cut(S, [cyl(1.3, 1.3, zs - 1, zs + 5.4, *v) for v in SC]); p["shade"] = S
    p["top"] = white_lid("Top pillow", b, H, zg + GAP, phi, 24., 64, Wh)
    p["holder"] = holder(Z0, 46., Wf, HS); hard = bulb1(46., power); p.update(hard); p["cable"] = wire([((0, 0, 40), (0, 0, -8)), ((0, 26, 15), (0, 12, 0)), ((0, 74, 13.6), (0, 10, 0)), ((3, 100, 3.3), (4, 16, -1)), ((70, 190, 3.3), (50, 30, 0)), ((420, 170, 3.3), (120, -10, 0))])
    for i, (x, y) in enumerate(feet): f = cyl(5, 5, -1.2, 0, x, y); f.name = f"Felt {i}"; f.data.materials.append(plain("felt", (.05, .045, .04), .95)); p[f"felt{i}"] = f
    p["_b"] = b; p["_pose"] = {"plate": Matrix.Rotation(math.pi, 4, "X")}; return p


def holder(z0, shelf, mat, HS, name="Bulb holder", ri=14.3, grip=34., flat=True):
    """Tube with an open side: the socket goes in with its cable and plug still on; a cable tie in the groove closes it."""
    ro = ri + 2.4; zt = shelf + grip; g = zt - 9; hole = 8.5
    o = lathe(name, [(ri, z0), (24.5, z0), (24.5, z0 + 5.4), (24, z0 + 6), (ro + 3, z0 + 6), (ro, z0 + 9), (ro, g), (ro - .8, g + .8), (ro - .8, g + 5), (ro, g + 5.8), (ro, zt - .4), (ro - .4, zt), (ri + .8, zt), (ri, zt - .8), (ri, shelf), (hole, shelf), (hole, shelf - 1.2), (ri, shelf - 1.2 - (ri - hole))], None, 128)
    o.data.materials.append(mat); cut(o, [prism([(2, z0 - 1), (30, z0 - 1), (30, zt + 1), (2, zt + 1)], 7.8, np.zeros(2), np.array([0., 1.]))] + [cyl(1.3, 1.3, z0 - 1, z0 + 4.6, *q) for q in HS]); return o


def bulb1(shelf, power):
    """Bought parts: E14 socket on a ready-made cable and a frosted 45 mm LED globe."""
    zt = shelf + 56.5; w = plain("socket", (.82, .81, .78), .5); s = lathe("Socket", [(5, shelf + .1), (12, shelf + .1), (13.4, shelf + 2), (13.8, shelf + 8), (13.8, zt - 1), (13, zt), (7.6, zt), (7.6, zt - 24), (5, zt - 24)], w, 64)
    c_ = zt + 37.5; t = np.linspace(-math.pi / 2 + .62, math.pi / 2 - .01, 40); pts = [(22.5 * math.cos(x), c_ + 22.5 * math.sin(x)) for x in t]; a = np.array(pts); A = float(np.sum(math.pi * (a[1:, 0] + a[:-1, 0]) * np.hypot(*(a[1:] - a[:-1]).T)))
    nk = lathe("Bulb neck", [(.2, zt - 18), (6.8, zt - 18), (6.8, zt + 2), (11, zt + 6), (pts[0][0], pts[0][1]), (.2, pts[0][1])], plain("neck", (.85, .85, .83), .4), 64)
    return dict(socket=s, neck=nk, bulb=lathe("Bulb", [(.2, pts[0][1] + .1)] + pts + [(.2, pts[-1][1])], glow(power, A, name="bulb glass"), 96))


def wire(pts, r=3.2, col=(.62, .57, .50)):
    cu = bpy.data.curves.new("Cable", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r * MM; cu.bevel_resolution = 6; sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1)
    for q, (a, h) in zip(sp.bezier_points, pts): a, h = Vector(a) * MM, Vector(h) * MM; q.co = a; q.handle_left = a - h; q.handle_right = a + h
    o = bpy.data.objects.new("Cable", cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(plain("cable", col, .85)); return o


# ================================================================ lamp 2, horizontal: lamp 1 pulled long, like a brick or a flower box
def stretch(b, ext, p, cols):
    """The rounded square of lamp 1 with a straight piece in the middle."""
    t = np.linspace(0, TAU, 40001)[:-1]; x = b * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / p); y = b * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / p); x = x + ext * np.sign(x) * (np.abs(x) > 1e-6)
    xy = np.c_[x, y]; e = np.r_[xy, xy[:1]]; u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]; w = np.linspace(0, u[-1], cols, endpoint=False); P = np.c_[np.interp(w, u, e[:, 0]), np.interp(w, u, e[:, 1])]
    T = np.roll(P, -2, 0) - np.roll(P, 2, 0); N = np.c_[T[:, 1], -T[:, 0]]; return P, N / np.linalg.norm(N, axis=1)[:, None], u[-1]


def lamp2(dark="Black Walnut", light="White Oak", power=.75, H=30., mid=2, half=113., B_=47., a0=70, xb=4.):
    """mid = number of open white tiers between the base and the closed one. half = half the length at the grooves, B_ = half the depth."""
    phi, Z0, RING = 52, 10., 2.8; ext = half - B_; C, N, L = stretch(B_, ext, 3.1, 8); n = int(round(L / 4.23 / 2) * 2); C, N, L = stretch(B_, ext, 3.1, n * SPD); tot = H * (mid + 2); k = lambda z: 1 - .03 * np.clip((np.asarray(z, float) - Z0) / tot, 0, 1.2); b = Body(C, N, L, n, k); b.ext = ext
    Wd, Wl, Wh, Wf = wood(dark), wood(light), matte_white(), white(.2, name="PLA Matte inside"); p = {}; zt = Z0 + H; zs = zt + RING; T = 2.4
    d, z, al, s = pillow(H, phi); di, zi = d - (T - .9) * np.cos(al), z + (T - .9) * np.sin(al); o_ = [(x + .9 * math.cos(a), y + Z0 - .9 * math.sin(a)) for x, y, a in zip(d[::3], z[::3], al[::3])]
    line = lambda y: -9.7 + (zt - y); keep = [(x, y + Z0) for x, y in zip(di, zi) if y > 3.6 and x < line(y + Z0) and y < H - 4][::3]; yt = keep[-1][1]
    sec = o_ + [(-7.3, zt), (-7.3, zt + 9.4, zt), (-7.9, zt + 10, zt), (-9.1, zt + 10, zt), (-9.7, zt + 9.4, zt), (-9.7, zt)] + [(line(yt + .5), yt + .5)] + keep[::-1] + [(-10, Z0 + 3.2), (-10, Z0)]
    Bs = loop("Base", [b.rows(sec)], Wd); q = (B_ * 1.1307 - 10.8) / 2 ** .5; feet = [(x * (ext + q), y * q) for x in (-1, 1) for y in (-1, 1)]; cut(Bs, [cyl(6.3, 6.3, Z0, Z0 + 14, x, y) for x, y in feet], "UNION")
    SC = [b.at(b.near(x, y), -3.6, zt)[0] for x, y in ((-58, -B_), (58, -B_), (-58, B_), (58, B_), (-half, 0), (half, 0))]; xc = -78. if ext > 40 else 0.; bk = b.at(b.near(xc + 14, B_), 0, Z0)
    cut(Bs, [cyl(1.3, 1.3, Z0 - 1, Z0 + 11, x, y) for x, y in feet] + [cyl(1.7, 1.7, zt - 9, zt + 1, *v) for v in SC] + [cyl(3.3, 3.3, zt - 22, zt - 3.2, *v) for v in SC] + [prism([(-30, Z0 - 1), (12, Z0 - 1), (12, Z0 + 7.4), (-30, Z0 + 7.4)], 7.4, *bk)]); p["base"] = Bs
    P = solid2("Bottom plate", b.rows([(-3, Z0 - 3), (-3, Z0)]), Wd); cut(P, [cyl(5.6, 7, 0, Z0 - 2.9, x, y) for x, y in feet], "UNION")
    zc = (zs + zs + H * mid + GAP + H / 2 + 16) / 2 - 3; zc = max(zc, zt + 14); x0 = xb - 94                 # height of the lying bulb; where its socket starts
    KX = (x0 - 3, x0 + 34); KS = [(x, y) for x in (KX[0] + 7, KX[1] - 7) for y in (-12.5, 12.5)]
    cut(P, [cyl(1.7, 1.7, -1, Z0 + 1, x, y) for x, y in feet] + [cyl(3.4, 3.4, -1, Z0 - 4.4, x, y) for x, y in feet] + [cyl(1.7, 1.7, 0, Z0 + 1, *v) for v in KS] + [prism([(-1, Z0 - 5), (1, Z0 - 5), (1, Z0 + 1), (-1, Z0 + 1)], 4.4, np.array([bk[0][0] + x, 26.]), np.array([1., 0.])) for x in (-6.2, 6.2)]); p["plate"] = P
    r_ = 1.2; e = [(-7, zt), (1.6, zt), (2.4, zt + .5)] + [(2.8 - r_ + r_ * math.cos(a), zt + RING - r_ + r_ * math.sin(a)) for a in np.linspace(0, math.pi / 2, 7)] + [(-7, zt + RING)]
    R = loop("Light line", [b.rows(e)], Wl); cut(R, [cyl(1.7, 1.7, zt - 1, zs + 1, *v) for v in SC]); p["ring"] = R
    S, zg = white_shade("Shade", b, [H] * mid, zs, phi, -7., 2.4, GAP, Wh); cut(S, fins(b, zg, GAP, count=12) + [cyl(3.4, 3.4, zs, zs + 6.4, *v) for v in SC], "UNION"); cut(S, [cyl(1.3, 1.3, zs - 1, zs + 5.4, *v) for v in SC]); p["shade"] = S
    p["top"] = white_lid("Top pillow", b, H, zg + GAP, phi, 24. * H / 44, a0, Wh)
    # --- cradle for the lying socket: a block with an open round channel; a cable tie goes round the waist
    A2 = np.array([1., 0.]); O_ = np.zeros(2); w = 35.; K_ = prism([(KX[0], Z0), (KX[1], Z0), (KX[1], zc + 2), (KX[0], zc + 2)], w, O_, A2); K_.name = "Bulb holder"; K_.data.materials.append(Wf)
    M = Matrix.Translation((x0 * MM, 0, zc * MM)) @ Matrix.Rotation(math.pi / 2, 4, "Y"); ch = cyl(14.3, 14.3, 0, 60, n=96); hole = cyl(8.5, 8.5, -20, 5, n=64); [o.data.transform(M) for o in (ch, hole)]
    up = [prism([(x0, zc), (x0 + 60, zc), (x0 + 60, zc + 20), (x0, zc + 20)], 28.6, O_, A2), prism([(x0 - 20, zc), (x0 + 1, zc), (x0 + 1, zc + 20), (x0 - 20, zc + 20)], 7.8, O_, A2)]
    tie = [prism([(KX[1] - 14, zc - 21), (KX[1] - 8, zc - 21), (KX[1] - 8, zc - 17), (KX[1] - 14, zc - 17)], w + 2, O_, A2)]
    cut(K_, [ch, hole] + up + tie + [cyl(1.3, 1.3, Z0 - 1, Z0 + 9, *v) for v in KS]); p["holder"] = K_
    B2 = bulb1(0., power); [o.data.transform(M) for o in B2.values()]; p.update(B2)
    cx, cy = bk[0]; p["cable"] = wire([((x0 + 4, 0, zc), (-8, 0, 0)), ((x0 - 11, 5, zc - 17), (0, 1, -12)), ((cx, 30, Z0 + 5), (3, 14, -3)), ((cx, cy + 4, Z0 + 3.6), (0, 10, 0)), ((cx + 6, cy + 34, 3.3), (6, 16, -1)), ((cx + 110, cy + 110, 3.3), (60, 14, 0)), ((cx + 520, cy + 90, 3.3), (120, -10, 0))])
    for i, (x, y) in enumerate(feet): f = cyl(5, 5, -1.2, 0, x, y); f.name = f"Felt {i}"; f.data.materials.append(plain("felt", (.05, .045, .04), .95)); p[f"felt{i}"] = f
    p["_b"] = b; p["_pose"] = {"plate": Matrix.Rotation(math.pi, 4, "X")}; return p
