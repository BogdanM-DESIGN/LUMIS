"""LUMIS "Bloom" (v005): a white wavy cylinder rising from one soft wave of wood, with a flower on top that opens and closes.
All sizes in mm. Turning the middle of the flower by 30 degrees fans 8 x 3 petals out or stacks them. open_: 0 closed, 1 open."""
import sys; sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import os
import lamp4 as L
from lamp4 import *
P.update(H=262.0, R=54.0, d0=float(os.environ.get('D0', 3.0)), d1=7.4, d2=2.4, z_peak=186.0, rv=47.0, rv_top=50.8, sharp=1.0, z_post=254.6, plug_lift=.4, plug_gap=3.15, z_diff=245.0)
L.TAPER = 2.4
NP, LAY = int(os.environ.get('NP', 8)), 3; STEP = 360 / NP / LAY
SWIRL, WIDE, NECK, TIPL, VEIN = [float(x) for x in os.environ.get('PETAL', '10,25,17,14,.35').split(',')]   # degrees, degrees, degrees, mm of rounded tip, mm deep crease
T, GAP = 1.5, .2                                             # petal thickness, air between layers
R_BOSS, R_BORE, R_HUB = 10.9, 11.2, 16.0                     # fixed centre, bore of the turning layers, their hub
PEG = dict(r0=12.4, r1=14.6, half=4.0); SLOT = dict(r0=12.2, r1=14.8)
R_TIP, R_IN = 41.6, 42.3                                     # petal tips, inside of the margin ring
SCREW_TOP = 8.55
def z_layer(i): return plug_z() + i * (T + GAP)
def z_knob(): return z_layer(2) + T


def edge_line(th): return EDGE[0] + EDGE[1] * np.sin(2 * th + EDGE[3]) + EDGE[2] * np.sin(th + EDGE[4])      # height of the wood at a direction around the lamp
EDGE = tuple(float(x) for x in os.environ.get('EDGE', '43,4,17,.6,4.74').split(','))      # mean height, two-wave part, slant, and their directions
def edge(a):
    """The columns of the wall twist, so ask for every column where it meets the smooth line."""
    th = np.linspace(-1, TAU + 1, 6000); al = th - tw(edge_line(th)); assert (np.diff(al) > 0).all(), "the line is steeper than the twist"
    return edge_line(np.interp((a - al[0]) % TAU + al[0], al, th))


def build_body(mat):
    """One low wave of wood. Round at the foot; higher up it takes over the waves of the shade and gets thin, so both materials flow as one."""
    n = P["N"] * max(14, int(44 * L.RES)); a = np.linspace(0, TAU, n, endpoint=False); zt = edge(a); k = np.sqrt(1 + np.gradient(zt, a * 51) ** 2); z0, seat = P["z_body"], P["z_seat"]
    u = np.r_[np.array([0, .01, .02, .03, .04]), np.linspace(.05, .7, 40), .7 + .3 * (1 - (1 - np.linspace(0, 1, 40)[1:]) ** 1.9)][:, None]
    Z = z0 + (zt[None] - z0) * u; A = np.repeat(a[None], len(u), 0); Zi = seat + (zt[None] - seat) * u; e = .85
    cut = lambda d: e - np.sqrt(np.maximum(0, e * e - np.clip(e - d, 0, e) ** 2))
    d, di = (zt[None] - Z) / k[None], (zt[None] - Zi) / k[None]
    inner = lambda A, Z: shade_r(A, Z) + P["fit"] * np.sqrt(1 + (depth(Z) * P["N"] * .5 * np.abs(np.sin(P["N"] * A)) / P["rv"]) ** 2)
    b = smooth((Z - 7) / 30); Ro = (1 - b) * P["R"] + b * (inner(A, Z) + 1.7 + 2.2 * smooth(d / 32)); Ro = Ro - cut(d) - np.clip(z0 + 1.2 - Z, 0, 1.2)
    Ri = inner(A, Zi) + cut(di) * .85
    lh = P["ledge_h"]; low = [(P["ledge"], seat), (P["ledge"], seat - lh), (P["bore"], seat - lh - (P["bore"] - P["ledge"])), (P["bore"], z0 + .8), (P["bore"] + .8, z0)]; o = np.ones(n)
    Rr = np.concatenate([Ro, Ri[::-1], np.stack([r * o for r, _ in low])]); Zr = np.concatenate([Z, Zi[::-1], np.stack([z * o for _, z in low])])
    return grid("Wood body", Rr, a[None] + tw(Zr), Zr, mat, 50)


def tri(o):
    """Flat triangles only: cuts then never have to guess how a bent face lies."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o


def petal(k, z, turn, r1, mat=None, hub=R_HUB, tail=0.0):
    """One petal, closed solid: slim at the heart, widest past the middle, round at the end, soft crease along the centre, flat below."""
    m, w = max(34, int(70 * L.RES)), 19; x = 1 - (1 - np.linspace(0, 1, m)) ** 1.7; r = hub - 1.1 + (r1 - hub + 1.1) * x; s_ = np.linspace(-1, 1, w); f_ = np.clip((r - hub + .6) / (R_TIP - hub), 0, 1)
    body = NECK + (WIDE - NECK) * smooth(f_ / .55); q = np.clip((r - (R_TIP - TIPL)) / TIPL, 0, 1); q = q if not tail else np.minimum(q, .86)
    half = np.radians(body / 2) * np.sqrt(np.maximum(1 - q ** 2.4, .002)); TH = TAU * k / NP + math.radians(turn) + math.radians(SWIRL) * f_[:, None] ** 1.2 + half[:, None] * s_[None]
    Rr = np.repeat(r[:, None], w, 1); W2 = half[:, None] * Rr; dome = np.minimum(1, 1 - s_[None] ** 2) * np.minimum(1, W2 / 2.6)
    crease = VEIN * np.exp(-(W2 * s_[None] / 1.0) ** 2) * smooth((f_[:, None] - .12) / .2) * smooth((.86 - f_[:, None]) / .3)
    Zt = z + .8 + (T - .8) * np.sqrt(np.clip(dome, 0, 1)) * (1 - .2 * q[:, None]) - crease
    top = np.stack([Rr * np.cos(TH), Rr * np.sin(TH), Zt], -1).reshape(-1, 3); bot = top.copy(); bot[:, 2] = z; n = m * w; f = []
    for i in range(m - 1):
        for j in range(w - 1): c_ = i * w + j; f += [(c_, c_ + w, c_ + w + 1, c_ + 1), (n + c_, n + c_ + 1, n + c_ + w + 1, n + c_ + w)]
        f += [(i * w, n + i * w, n + (i + 1) * w, (i + 1) * w), (i * w + w - 1, (i + 1) * w + w - 1, n + (i + 1) * w + w - 1, n + i * w + w - 1)]
    f += [(*range(w), *range(n + w - 1, n - 1, -1)), (*range(n - 1, n - w - 1, -1), *range(2 * n - w, 2 * n))]
    return tri(obj("petal", np.concatenate([top, bot]), f))


def sector(r0, r1, z0, z1, mid, half, n=14):
    """Curved block, for the pegs and their slots."""
    t = np.radians(np.linspace(mid - half, mid + half, n)); v = np.concatenate([np.c_[r * np.cos(t), r * np.sin(t), np.full(n, z)] for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1))])
    f = [(i * n + j, i * n + j + 1, ((i + 1) % 4) * n + j + 1, ((i + 1) % 4) * n + j) for i in range(4) for j in range(n - 1)] + [tuple(i * n for i in range(4)), tuple(i * n + n - 1 for i in range(4))[::-1]]
    return obj("block", v, f)


def ring(r0, r1, z0, z1, seg=256): return lathe("ring", [(r0, z0), (r1, z0), (r1, z1), (r0, z1)], None, seg)
def pegs(z, first): return [sector(PEG["r0"], PEG["r1"], z - .3, z + GAP + .9, first + 120 * k, PEG["half"]) for k in range(3)]
def slots(z, first): return [sector(SLOT["r0"], SLOT["r1"], z - .5, z + T + .5, first + 120 * k - STEP / 2, PEG["half"] + STEP / 2 + .5) for k in range(3)]


def dress(o, mat, ang):
    o.data.materials.clear(); o.data.materials.append(mat); clean(o); finish(o, ang); return o


def build_margin(mat):
    """Fixed part of the flower: margin ring, first twelve petals, centre with two screw holes, three pegs. Prints flat, no supports."""
    z, R = plug_z(), plug_r(); zt = z_knob() + .9; t_ = L.TAPER
    rg = lathe("Flower margin", [(R - t_, z), (R, z + t_), (R, zt - 1.1), (R - .35, zt - .35), (R - 1.1, zt), (R_IN + 1.0, zt), (R_IN + .3, zt - .35), (R_IN, zt - 1.1), (R_IN, z)], None, 256)
    boss_top = z_knob() + .87
    rg = boolean(rg, [petal(k, z, 0, R_IN + .9, tail=1) for k in range(NP)] + [ring(6.2, R_HUB, z, z + T), ring(6.2, R_BOSS, z + .2, boss_top)] + pegs(z + T, 20), "UNION")
    rg = boolean(rg, [pin(1.4, z - 1, boss_top + 1, SCREW_TOP, d, 32) for d in (0, 180)], "DIFFERENCE"); rg.name = "Flower margin"; return dress(rg, mat, 30)


def build_mid(mat, turn):
    z = z_layer(1); o = ring(R_BORE, R_HUB, z, z + T); o = boolean(o, [petal(k, z, turn, R_TIP) for k in range(NP)] + pegs(z + T, 80 + turn), "UNION")
    o = boolean(o, slots(z, 20 + turn), "DIFFERENCE"); o.name = "Flower middle"; return dress(o, mat, 30)


def knob_ring(turn):
    """What the fingers hold: 5.3 mm high, with a soft dimple for every finger tip."""
    z = z_knob() - .3; n = 720; a = np.linspace(0, TAU, n, endpoint=False); lob = .5 + .5 * np.cos(2 * NP * (a - math.radians(turn))); o = np.ones(n); rk = 16.0 + 1.0 * lob; rows = []
    for q in np.linspace(0, math.pi * .86, 17): rows.append((14.2 + (rk - 14.2) * math.cos(q) if q < math.pi / 2 else 14.2 + 1.2 * math.cos(q) * o, z + 2.2 + 3.4 * math.sin(q) ** .9 * (.94 + .06 * lob)))
    rows = [(rk - .3, z), (rk, z + .3)] + rows + [(12.9 * o, z + 3.0), (12.9 * o, z + .87), (R_BORE * o, z + .87), (R_BORE * o, z)]
    return tri(grid("knob", np.stack([x * o for x, _ in rows]), np.repeat(a[None], len(rows), 0), np.stack([y * o for _, y in rows]), None, 40))


def build_top(mat, turn):
    """Top petals with the turning ring: this is what the fingers move."""
    z = z_layer(2); o = ring(R_BORE, R_HUB, z, z + T); o = boolean(o, slots(z, 80 + turn), "DIFFERENCE"); 
    o = boolean(o, [petal(k, z, turn, R_TIP) for k in range(NP)] + [knob_ring(turn)], "UNION"); o.name = "Flower top"; return dress(o, mat, 30)


def build_heart(mat):
    """Small disc on the centre: its edge keeps the petals from lifting, two screws go through it into the post."""
    z = z_knob() + .87; o = lathe("Heart disc", [(6.2, z), (12.5, z), (12.5, z + 2.2), (6.2, z + 2.2)], None, 192); cone = []
    for d in (0, 180):
        c_ = solid("cut", [(1.4, z - 1), (1.4, z + .95), (2.55, z + 2.1), (2.55, z + 3)], None, 48)
        for v in c_.data.vertices: v.co.x += SCREW_TOP * MM * (1 if d == 0 else -1)
        cone.append(c_)
    return dress(boolean(o, cone, "DIFFERENCE"), mat, 30)


def build_button(mat):
    """Cap of the push button: a small dish with seeds in a sunflower spiral, pressed in 0.5 mm."""
    z0 = z_knob() + 3.75; r = 12.2; n, m = max(300, int(720 * L.RES)), max(60, int(130 * L.RES)); a = np.linspace(0, TAU, n, endpoint=False); rr = np.linspace(1, .012, m)[:, None] * (r - 1.0); A = np.repeat(a[None], m, 0)
    z = z0 + 2.6 + .8 * (1 - (rr / r) ** 2) + 0 * A; X, Y = rr * np.cos(A), rr * np.sin(A)
    for k in range(1, 50):
        q = 1.78 * math.sqrt(k - .4); t = k * 2.39996
        if q < r - 2.6: z = z - .5 * smooth((1.0 - np.hypot(X - q * math.cos(t), Y - q * math.sin(t))) / .45)
    o = np.ones(n); rows = [(r - .4, z0), (r, z0 + .4), (r, z0 + 1.9), (r - .3, z0 + 2.45)]; low = [(.3, z0 + 1.2), (2.1, z0 + 1.2), (2.1, z0)]
    return grid("Button cap", np.concatenate([np.stack([x * o for x, _ in rows]), np.repeat(rr, n, 1), np.stack([x * o for x, _ in low])]), np.repeat(a[None], m + 7, 0), np.concatenate([np.stack([y * o for _, y in rows]), z, np.stack([y * o for _, y in low])]), mat, 40)


def build_diffuser5(mat):
    r, w, z1 = P["diff_r"], P["diff_wall"], P["z_diff"]; z0 = 3.7
    return lathe("Diffuser", [(r, z0), (r, z1 - .5), (r - .5, z1), (18.4, z1), (18.4, z1 - 1.0), (r - w, z1 - 1.0), (r - w, z0)], mat, 256, 35)


def finish_post5(o):
    cut = [pin(1.3, 3, 9.0, 20.8, d, 32) for d in POST_SCREWS] + [pin(1.05, P["z_post"] - 5.2, P["z_post"] + 1, SCREW_TOP, d, 32) for d in (0, 180)] + [box(13, 20, 7, 11, 19, 90)]
    boolean(o, cut, "DIFFERENCE"); clean(o); finish(o, 40); return o


FLOWER = ("margin", "mid", "top", "heart", "button")
def build_flower(W, open_):
    """The fingers turn the top petals; after one step they pull the middle ones along. So the first half of the turn does most of the closing."""
    t = 2 * STEP * (1 - open_); return dict(margin=build_margin(W), mid=build_mid(W, max(0, t - STEP)), top=build_top(W, t), heart=build_heart(W), button=build_button(W))


def build5(tone="White Oak", open_=1.0, lit=False, inside=True):
    W = wood(tone); Wh = white(.2, name="White PLA"); Ws = white(.16, name="Shade PLA"); p = dict(body=finish_body(build_body(W)), shade=build_shade(Ws)); p.update(build_flower(W, open_))
    if inside: p.update(plate=build_plate(Wh), post=finish_post5(build_post5(Wh)), diffuser=finish_diffuser(build_diffuser5(Wh)))
    for i, d in enumerate(FEET):
        f = pin(5, -1.2, P["plate_z"] + .8, FOOT_R, d, 64); f.name = f"felt{i}"; f.data.materials.append(plain("felt", (.05, .045, .04), .95))
    return p


def build_post5(mat):
    """Same post as v004, with a smaller hole on top for a 7 mm push switch."""
    o = build_post(mat); me = o.data; H = P["z_post"]
    for v in me.vertices:
        r = math.hypot(v.co.x, v.co.y) * 1000
        if abs(r - 6.1) < .01: k = 3.6 / 6.1; v.co.x *= k; v.co.y *= k
        elif abs(r - (P["post_r"] - P["post_wall"])) < .01 and v.co.z > .2: v.co.z -= 2.6 * MM        # keeps the cone under the hole at 45 degrees
    return o
