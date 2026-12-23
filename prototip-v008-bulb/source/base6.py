"""LUMIS v006 "Tide": the gentle v005 lamp with a cap in the lamp's own design.
The 18 twisted waves of the shade run on over the top to the centre. Crests turn, valleys stay: half a wave (10 degrees) opens or closes the light."""
import sys; sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import os
import base5 as B
from base5 import *
NW = int(os.environ.get("NW", 18)); STEP = 180 / NW; B.STEP = STEP; R_TIP = 41.95; B.R_TIP = R_TIP
T = 1.6; B.T = T                                                           # valley ribs; thinnest part of the turning layer
LAP = float(os.environ.get("LAP", .8))                                     # mm that crest and valley ribs overlap when closed
SLANT = .387 * float(os.environ.get("SLANT", 1.0))                         # same slope as the waves on the lamp
TOPH = [float(x) for x in os.environ.get("TOPH", "2.4,4.4").split(",")]    # height of a crest at the rim and at the centre
def z_knob(): return z_layer(1) + T
B.z_knob = z_knob
def z_layer(i): return plug_z() + i * (T + GAP)
B.z_layer = z_layer
def crest0(): return math.pi / NW + float(tw(plug_z()))                    # where the crests of the shade arrive at the top
def mid(r): return crest0() - SLANT * np.log(46.0 / np.asarray(r, float))  # and how they run on towards the centre


def rib(k, z, turn, r0, r1, valley):
    """One wave from the centre to the rim, closed solid, flat below. Crest: rounded like the lamp. Valley: low, softly hollow."""
    m, w = max(26, int(46 * L.RES)), 15; r = np.linspace(r0, r1, m); s = np.linspace(-1, 1, w); half = math.pi / NW / 2 + LAP / 2 / r
    TH = TAU * k / NW + (math.pi / NW if valley else 0) + math.radians(turn) + mid(r)[:, None] + half[:, None] * s[None]; Rr = np.repeat(r[:, None], w, 1); q = smooth((R_IN - r) / (R_IN - R_HUB))[:, None]
    if valley: Zt = z + T - .45 * np.cos(s[None] * math.pi / 2) ** 2 + 0 * Rr
    else: h = TOPH[0] + (TOPH[1] - TOPH[0]) * q; Zt = z + .85 + (h - .85) * np.cos(s[None] * math.pi / 2) ** 1.15
    top = np.stack([Rr * np.cos(TH), Rr * np.sin(TH), Zt], -1).reshape(-1, 3); bot = top.copy(); bot[:, 2] = z; n = m * w; f = []
    for i in range(m - 1):
        for j in range(w - 1): c_ = i * w + j; f += [(c_, c_ + w, c_ + w + 1, c_ + 1), (n + c_, n + c_ + 1, n + c_ + w + 1, n + c_ + w)]
        f += [(i * w, n + i * w, n + (i + 1) * w, (i + 1) * w), (i * w + w - 1, (i + 1) * w + w - 1, n + (i + 1) * w + w - 1, n + i * w + w - 1)]
    f += [(*range(w), *range(n + w - 1, n - 1, -1)), (*range(n - 1, n - w - 1, -1), *range(2 * n - w, 2 * n))]
    return tri(obj("rib", np.concatenate([top, bot]), f))


def rim_ring(z):
    """Fixed part: a rim with the wavy outline of the lamp, the 18 valleys, the centre with two screw holes, three pegs."""
    R0 = plug_r(); zt = z_layer(1) + TOPH[0] - .1; t_ = L.TAPER; n = P["N"] * 48; a = np.linspace(0, TAU, n, endpoint=False); o = np.ones(n)
    c_ = lambda r: .5 + .5 * np.cos(NW * (a - mid(r))); R = R0 + depth(z) * .47 * (.5 + .5 * np.cos(P["N"] * (a - math.pi / P["N"] - float(tw(z))))); top = lambda r: zt - .75 * (1 - c_(r))
    rows = [((R0 - t_) * o, z * o), (R, z + t_ + R - R0), (R, top(R0) - .5), (R - .3, top(R0) - .27), (R - .9, top(R0 - 1)), (.5 * (R + R_IN), top(44.5)), (R_IN + .7, top(R_IN)), (R_IN + .2, top(R_IN) - .25), (R_IN * o, top(R_IN) - .8), (R_IN * o, z * o)]
    return tri(grid("Cap rim", np.stack([x * o for x, _ in rows]), np.repeat(a[None], len(rows), 0), np.stack([y * o for _, y in rows]), None, 40))


def build_margin(mat):
    """Fixed part: a rim with the wavy outline of the lamp, the 18 valleys, the centre with two screw holes, three pegs."""
    z, R0 = plug_z(), plug_r(); zt = z_layer(1) + TOPH[0] - .1; t_ = L.TAPER; n = P["N"] * 48; a = np.linspace(0, TAU, n, endpoint=False); o = np.ones(n)
    c_ = lambda r: .5 + .5 * np.cos(NW * (a - mid(r))); R = R0 + depth(z) * .47 * (.5 + .5 * np.cos(P["N"] * (a - math.pi / P["N"] - float(tw(z))))); top = lambda r: zt - .75 * (1 - c_(r))
    rows = [((R0 - t_) * o, z * o), (R, z + t_ + R - R0), (R, top(R0) - .5), (R - .3, top(R0) - .27), (R - .9, top(R0 - 1)), (.5 * (R + R_IN), top(44.5)), (R_IN + .7, top(R_IN)), (R_IN + .2, top(R_IN) - .25), (R_IN * o, top(R_IN) - .8), (R_IN * o, z * o)]
    rg = tri(grid("Cap rim", np.stack([x * o for x, _ in rows]), np.repeat(a[None], len(rows), 0), np.stack([y * o for _, y in rows]), None, 40)); boss = z_knob() + .87
    rg = boolean(rg, [rib(k, z, 0, R_HUB - 1.1, R_IN + .9, True) for k in range(NW)] + [ring(6.2, R_HUB, z, z + T), ring(6.2, R_BOSS, z + .2, boss)] + pegs(z + T, 20), "UNION")
    rg = boolean(rg, [pin(1.4, z - 1, boss + 1, SCREW_TOP, d, 32) for d in (0, 180)], "DIFFERENCE"); rg.name = "Cap rim"; return dress(rg, mat, 40)


def knob_ring(turn):
    """Low ring in the middle: the crests of the waves run up into it, so there is a dimple for every finger."""
    z = z_knob() - .3; n = NW * 48; a = np.linspace(0, TAU, n, endpoint=False); o = np.ones(n); rows = []; lob = lambda r: .5 + .5 * np.cos(NW * (a - math.radians(turn) - mid(r)))
    for q in np.linspace(0, math.pi * .86, 17):
        x = 14.2 + (16.6 - 14.2) * math.cos(q) if q < math.pi / 2 else 14.2 + 1.2 * math.cos(q); w_ = max(0, math.cos(q)) if q < math.pi / 2 else 0; l_ = lob(max(x, 13)); rows.append((x + w_ * 1.1 * (l_ - .4), z + 1.9 + 2.9 * math.sin(q) ** .9 * (.90 + .10 * l_)))
    x0 = rows[0][0]; rows = [(x0 - .3, z * o), (x0, z + .3)] + rows + [(12.9 * o, z + 3.0), (12.9 * o, z + .87), (R_BORE * o, z + .87), (R_BORE * o, z)]
    return tri(grid("knob", np.stack([x * o for x, _ in rows]), np.repeat(a[None], len(rows), 0), np.stack([y * o for _, y in rows]), None, 40))


def build_top(mat, turn):
    """The crests with their ring: this is what the hand turns."""
    z = z_layer(1); o = ring(R_BORE, R_HUB, z, z + T); o = boolean(o, slots(z, 20 + turn), "DIFFERENCE")
    o = boolean(o, [rib(k, z, turn, R_HUB - 1.1, R_TIP, False) for k in range(NW)] + [knob_ring(turn)], "UNION"); o.name = "Cap waves"; return dress(o, mat, 40)


def build_button(mat):
    """Push button: the same waves meet in the centre, engraved 0.7 mm."""
    z0 = z_knob() + 3.75; r = 12.2; n, m = max(360, int(1080 * L.RES)), max(50, int(100 * L.RES)); a = np.linspace(0, TAU, n, endpoint=False); rr = np.linspace(1, .012, m)[:, None] * (r - 1.0); A = np.repeat(a[None], m, 0); nb = NW // 2
    c_ = .5 + .5 * np.cos(nb * (A - mid(np.maximum(rr, .3)) * 1.0)); z = z0 + 2.6 + .8 * (1 - (rr / r) ** 2) - .7 * (1 - c_) * smooth((rr - 1.6) / 3) * smooth((r - .8 - rr) / 1.8)
    o = np.ones(n); rows = [(r - .4, z0), (r, z0 + .4), (r, z0 + 1.9), (r - .3, z0 + 2.45)]; low = [(.3, z0 + 1.2), (2.1, z0 + 1.2), (2.1, z0)]
    return grid("Button cap", np.concatenate([np.stack([x * o for x, _ in rows]), np.repeat(rr, n, 1), np.stack([x * o for x, _ in low])]), np.repeat(a[None], m + 7, 0), np.concatenate([np.stack([y * o for _, y in rows]), z, np.stack([y * o for _, y in low])]), mat, 40)


CAP = ("margin", "top", "heart", "button")
def build_cap(W, open_, F=None):
    """open_ 1: crests lie over the valleys. open_ 0: crests between the valleys, the waves of the lamp run through."""
    return dict(margin=build_margin(F or W), top=build_top(W, STEP * open_), heart=build_heart(W), button=build_button(W))


def build6(tone="White Oak", open_=1.0, inside=True, mode="wood"):
    W = wood(tone); Wh = white(.2, name="White PLA"); Ws = white(.16, name="Shade PLA"); C = white(.2, name="Cap white")
    p = dict(body=finish_body(build_body(W)), shade=build_shade(Ws)); p.update(build_cap(*{"wood": (W, open_), "mix": (W, open_, C), "white": (C, open_)}[mode]))
    if mode == "white": p["button"].data.materials[0] = W
    if inside: p.update(plate=build_plate(Wh), post=finish_post5(build_post5(Wh)), diffuser=finish_diffuser(build_diffuser5(Wh)))
    for i, d in enumerate(FEET):
        f = pin(5, -1.2, P["plate_z"] + .8, FOOT_R, d, 64); f.name = f"felt{i}"; f.data.materials.append(plain("felt", (.05, .045, .04), .95))
    return p
