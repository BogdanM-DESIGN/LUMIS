"""LUMIS v007: the wave pattern runs to the very centre, no button.
Turn the cap by its own waves: more or less light. Tap the centre: on or off (touch sensor under the fixed part).
A pair of small magnets on the axis holds the turning part, is its pivot, and brings the touch point up to 1.3 mm below the surface."""
import sys; sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import os
import base5 as B
import base6 as S
from base6 import *
R_HUB = 17.0; S.R_HUB = R_HUB                                              # solid centre of both layers
SCREW_TOP = 9.6; B.SCREW_TOP = SCREW_TOP; BOSS_R, BOSS_H = 3.5, 1.6        # two screws hold the fixed part; their bosses are also the end stops
PIV_R, PIV_H, PIV_FIT = 4.5, 2.0, .2; MAG_R, MAG_T = 3.0, 2.0; MAG_FIT, MAG_D = .1, 2.2      # pockets 6.2 wide, 2.2 deep: whole 0.2 mm layers
PH = PIV_H - GAP      # the turning part rests on the top of the pivot, so the waves keep a 0.2 mm gap and do not rub
#             # pivot, and magnets 6 x 2 mm
MERGE = float(os.environ.get("MERGE", 9)); HUBH = float(os.environ.get("HUBH", 5.3))


def dome(r): return .8 + 2.1 * smooth((R_HUB + .2 - r) / 3.9) + (HUBH - 2.9) * smooth((13.4 - r) / 11.3)      # lowest line of the waves: starts level with the fixed valleys, climbs to the middle
def ripple(r, th):
    """0 in a valley, 1 on a crest; near the middle every second wave can sink away, so nine reach the centre."""
    ph = th - mid(np.maximum(r, .4)); a = .5 + .5 * np.cos(NW * ph)
    if not MERGE: return a
    b = .5 + .5 * np.cos(NW / 2 * ph); q = smooth((MERGE - r) / (MERGE * .6)); return (1 - q) * a + q * b
def amp(r): return np.minimum(np.maximum(TOPH[1] - dome(r), .9 + 0 * r), (.33 if not MERGE else .42) * TAU * r / NW * (1 + (1 if MERGE else 0) * smooth((MERGE - r) / max(MERGE * .6, .1)))) * smooth((r - .4) / 3.0)


def half_rib(r): return math.pi / NW / 2 + LAP / 2 / r
def waves(r, ph):
    """Height of the turning part over its flat bottom. ph: angle from the middle of a crest. Far out: single crests; from 21 mm inwards they melt into one wavy dome."""
    h = TOPH[0] + (TOPH[1] - TOPH[0]) * smooth((R_IN - r) / (R_IN - R_HUB)); d = np.abs((ph + math.pi / NW) % (TAU / NW) - math.pi / NW)
    crest_ = .85 + (h - .85) * np.cos(np.minimum(d / half_rib(r), 1) * math.pi / 2) ** 1.15
    q = smooth((R_HUB + 1 - r) / 5.5); return (1 - q) * crest_ + q * (dome(r) + amp(r) * ripple(r, ph + mid(np.maximum(r, .4))))


def centre(z):
    """The whole turning part before the gaps are cut: one continuous wave surface from the rim to the middle."""
    h_ = max(10, int(22 * L.RES)); g_ = max(5, int(12 * L.RES)); r = np.r_[np.linspace(R_TIP, R_HUB + 3, max(16, int(34 * L.RES))), np.linspace(R_HUB + 2.6, .15, max(44, int(84 * L.RES)))]; hr = half_rib(np.maximum(r, 12))[:, None]                      # columns run along the edges of the crests, so the cuts stay clean
    one = np.concatenate([np.linspace(0, .95, h_)[None] * hr, hr * 1.07 + (math.pi / NW - hr * 1.07) * np.linspace(0, 1, g_)[None]], 1); half = np.concatenate([-one[:, :0:-1], one[:, :-1]], 1)
    A = np.concatenate([half + TAU * k / NW for k in range(NW)], 1); Rr = np.repeat(r[:, None], A.shape[1], 1)
    Z = z + waves(Rr, A); TH = A + mid(np.maximum(Rr, .4)); return tri(grid("centre", np.concatenate([Rr, Rr[::-1]]), np.concatenate([TH, TH[::-1]]), np.concatenate([Z, z + 0 * Z]), None, 40))


def gap(k, z):
    """The opening between two crests, from the centre to beyond the rim, with a round inner end."""
    m, w = max(26, int(50 * L.RES)), 9; r = np.r_[R_HUB + 2.2 * (1 - np.cos(np.linspace(0, math.pi / 2, 9)))[:-1], np.linspace(R_HUB + 2.2, R_TIP + 1, m)]; s = np.linspace(-1, 1, w)
    e = np.sqrt(np.clip(1 - np.clip((R_HUB + 2.2 - r) / 2.2, 0, 1) ** 2, .004, 1)); half = (math.pi / NW - half_rib(r)) * e; m = len(r)
    TH = TAU * (k + .5) / NW + mid(r)[:, None] + half[:, None] * s[None]; Rr = np.repeat(r[:, None], w, 1); top = np.stack([Rr * np.cos(TH), Rr * np.sin(TH), 0 * Rr + z + 9], -1).reshape(-1, 3); bot = top.copy(); bot[:, 2] = z - 1; n = m * w; f = []
    for i in range(m - 1):
        for j in range(w - 1): c_ = i * w + j; f += [(c_, c_ + w, c_ + w + 1, c_ + 1), (n + c_, n + c_ + 1, n + c_ + w + 1, n + c_ + w)]
        f += [(i * w, n + i * w, n + (i + 1) * w, (i + 1) * w), (i * w + w - 1, (i + 1) * w + w - 1, n + (i + 1) * w + w - 1, n + i * w + w - 1)]
    return tri(obj("gap", np.concatenate([top, bot]), f + [(*range(w), *range(n + w - 1, n - 1, -1)), (*range(n - 1, n - w - 1, -1), *range(2 * n - w, 2 * n))]))


def kidney(z0, z1, at, r_, a0, a1, n=24):
    """Rounded arc slot for a screw boss."""
    t = np.linspace(a0, a1, n); e = np.linspace(0, math.pi, 13); C = lambda ang, rad: np.c_[rad * np.cos(ang), rad * np.sin(ang)]
    p1 = np.array([at * math.cos(a1), at * math.sin(a1)]); p0 = np.array([at * math.cos(a0), at * math.sin(a0)])
    loop = np.concatenate([C(t, at + r_), p1 + r_ * np.c_[np.cos(a1 + e[1:-1]), np.sin(a1 + e[1:-1])], C(t[::-1], at - r_), p0 + r_ * np.c_[np.cos(a0 + math.pi + e[1:-1]), np.sin(a0 + math.pi + e[1:-1])]]); k = len(loop)
    v = np.concatenate([np.c_[loop, np.full(k, z)] for z in (z0, z1)]); return obj("kidney", v, [tuple(range(k))[::-1], tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)])


def notch(z, t):
    """Room for one tab of the shade in the underside of the rim. Its roof is a 45 degree slope, so it prints without support."""
    q = 1.6; a0 = lambda h: t + float(tw(h)); R0, t_ = plug_r(), L.TAPER; pr = [(41.0, z - 1), (52.0, z - 1), (52.0, z + 52.0 - R0 + t_ + L.TAB_UP), (46.0, z + t_ + L.TAB_UP), (R0 - t_ - L.TAB_UP, z), (41.0, z)]
    v = np.array([(r_ * math.cos(a0(h)) - s_ * q * math.sin(a0(h)), r_ * math.sin(a0(h)) + s_ * q * math.cos(a0(h)), h) for s_ in (-1, 1) for r_, h in pr]); n = len(pr)
    return tri(obj("notch", v, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]))


def build_margin(mat):
    """Fixed part: wavy rim, 18 valleys, pivot with a magnet pocket, two countersunk screws inside the bosses."""
    z = plug_z(); hub = z + T; keep = (S.pegs, S.R_BOSS)
    rg = S.rim_ring(z); rg = boolean(rg, [rib(k, z, 0, R_HUB - 1.1, R_IN + .9, True) for k in range(NW)] + [pin(R_HUB, z, hub, 0, 0, 256), pin(PIV_R, z + .3, hub + PIV_H, 0, 0, 96)] + [pin(BOSS_R, z + .3, hub + BOSS_H, SCREW_TOP, d, 64) for d in (0, 180)], "UNION"); cut = [pin(MAG_R + MAG_FIT, hub + PIV_H - MAG_D, hub + PIV_H + 1, 0, 0, 96)] + [notch(z, t) for t in tab_angles()]
    rg = boolean(rg, cut, "DIFFERENCE"); rg.name = "Cap valleys"; return dress(rg, mat, 40)


def slab(hx, hy, z0, z1):
    """Straight-sided step above the pivot hole: each layer can bridge from edge to edge instead of printing a ring in the air."""
    v = np.array([(x, y, z) for z in (z0, z1) for x, y in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))], float)
    return obj("slab", v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])


def build_top(mat, turn):
    """The part you turn: 18 crests that melt into the wavy centre."""
    z = z_layer(1); o = centre(z); o = boolean(o, [pin(.45, z, z + float(waves(np.array([.45]), np.array([0.0]))[0]) - .01, 0, 0, 24)], "UNION")      # the surface stops 0.15 mm from the axis: fill the eye
    ph = PH; m_ = MAG_R + MAG_FIT; g = -.15 / SCREW_TOP; s_ = math.radians(STEP)
    cut = [gap(k, z) for k in range(NW)] + [pin(PIV_R + PIV_FIT, z - 1, z + ph, 0, 0, 96), pin(m_, z - 1, z + ph + MAG_D, 0, 0, 96), slab(m_, math.sqrt((PIV_R + PIV_FIT) ** 2 - m_ ** 2), z + ph - .5, z + ph + .2), slab(m_, m_, z + ph - .5, z + ph + .4)] + [kidney(z - 1, z + BOSS_H - GAP + .2, SCREW_TOP, BOSS_R + .2, q - s_ - g, q + g) for q in (0, math.pi)]
    o = boolean(o, cut, "DIFFERENCE"); o.name = "Cap waves"; dress(o, mat, 40); o.rotation_euler.z = math.radians(turn); return o


def build_magnets(turn=0):
    m = plain("magnet", (.55, .56, .58), .35); a = pin(MAG_R, plug_z() + T + PIV_H - MAG_D + .02, plug_z() + T + PIV_H - MAG_D + .02 + MAG_T, 0, 0, 64); b_ = z_layer(1) + PH + MAG_D - MAG_T - .02; b = pin(MAG_R, b_, b_ + MAG_T, 0, 0, 64)
    for o, n in ((a, "Magnet low"), (b, "Magnet high")): o.name = n; o.data.materials.append(m)
    return a, b


