"""LUMIS v008: the v007 lamp for a small LED bulb on a ready-made cable (E14 socket, switch and plug already attached).
No LED post and no diffuser. A clamp in the base holds the socket; three long screws from below hold plate, base and shade together; the cap rests in the shade."""
import sys; sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import os, lamp7 as V
from lamp7 import *
SOCK_D = float(os.environ.get("SOCK_D", 28.6)); SOCK_H = 56.5          # small E14 sockets are about 26.5 to 28 mm wide and 56 mm tall
Z_SHELF = float(os.environ.get("Z_SHELF", 42)); GRIP = 34.0; HW = 2.4
FOOT_H = 8.0; FOOT_IN = 43.5


def shade_foot(d):
    """Small block inside a crest at the bottom of the shade; a long screw from below goes into it. It follows the inside of the wall."""
    n, m = 15, 9; z0 = P["z_seat"]; t = np.radians(np.linspace(-1, 1, n) * 4.9 + d); z = np.linspace(z0, z0 + FOOT_H, m); TT, ZZ = np.meshgrid(t, z); Ro = shade_r(TT - tw(ZZ), ZZ) - .5; Ri = np.full_like(Ro, FOOT_IN)
    pt = lambda R: np.stack([R * np.cos(TT), R * np.sin(TT), ZZ], -1).reshape(-1, 3); v = np.concatenate([pt(Ro), pt(Ri)]); k = n * m; f = []
    for i in range(m - 1):
        for j in range(n - 1): c = i * n + j; f += [(c, c + 1, c + n + 1, c + n), (k + c, k + c + n, k + c + n + 1, k + c + 1)]
        f += [(i * n, (i + 1) * n, k + (i + 1) * n, k + i * n), (i * n + n - 1, k + i * n + n - 1, k + (i + 1) * n + n - 1, (i + 1) * n + n - 1)]
    for j in range(n - 1): f += [(j, k + j, k + j + 1, j + 1), ((m - 1) * n + j, (m - 1) * n + j + 1, k + (m - 1) * n + j + 1, k + (m - 1) * n + j)]
    return tri(obj("foot", v, f))


def build_shade8(mat):
    o = tri(build_shade(mat)); o = boolean(o, [shade_foot(d) for d in L.BODY_SCREWS], "UNION"); o = boolean(o, [pin(1.3, 20, P["z_seat"] + FOOT_H - 1.0, L.SCREW_R, d, 32) for d in L.BODY_SCREWS], "DIFFERENCE")
    o.name = "Shade"; o.data.materials.clear(); o.data.materials.append(mat); clean(o); finish(o, 45); return o


def build_holder(mat):
    """Holds the socket: a tube with an open side, so the cable goes in sideways with its plug still on. A cable tie in the groove closes it around the socket."""
    ri, ro = SOCK_D / 2, SOCK_D / 2 + HW; z0, zs, zt = 4.4, Z_SHELF, Z_SHELF + GRIP; g = zt - 9; hole = 8.5
    o = lathe("Bulb holder", [(ri, z0), (24, z0), (24, z0 + 5.6), (23.6, z0 + 6), (ro + 3, z0 + 6), (ro, z0 + 9), (ro, g), (ro - .8, g + .8), (ro - .8, g + 5), (ro, g + 5.8), (ro, zt - .4), (ro - .4, zt), (ri + .8, zt), (ri, zt - .8), (ri, zs), (hole, zs), (hole, zs - 1.2), (ri, zs - 1.2 - (ri - hole))], None, 160)
    o = boolean(o, [box(2, 30, CAB + .4, 0, zt + 1, 90)] + [pin(1.3, 3, 9.0, 20.8, d, 32) for d in L.POST_SCREWS], "DIFFERENCE"); o.name = "Bulb holder"; return dress(o, mat, 40)


CAB = L.CAB
def build_bulb(power=0.0, kind="G45"):
    """Frosted E14 LED bulb and socket, for the pictures: globe 45 mm, about 78 mm long, or candle 35 mm."""
    zt = Z_SHELF + SOCK_H; w = plain("socket", (.82, .81, .78), .5); s = lathe("Socket", [(5, Z_SHELF + .1), (12, Z_SHELF + .1), (13.4, Z_SHELF + 2), (13.8, Z_SHELF + 8), (13.8, zt - 1), (13, zt), (7.6, zt), (7.6, zt - 24), (5, zt - 24)], w, 96)
    R_, L_ = (22.5, 60.0) if kind == "G45" else (17.5, 80.0); c = zt + L_ - R_; t = np.linspace(-math.pi / 2 + .62, math.pi / 2 - .01, 40)
    pts = [(R_ * math.cos(x), c + (R_ if (kind == "G45" or x < 0) else L_ - 17.5 - 22) * math.sin(x)) for x in t]; base = lathe("Bulb neck", [(.2, zt - 18), (6.8, zt - 18), (6.8, zt + 2), (11, zt + 6), (pts[0][0], pts[0][1]), (.2, pts[0][1])], plain("neck", (.85, .85, .83), .4), 96)
    a = np.array(pts); A = float(np.sum(math.pi * (a[1:, 0] + a[:-1, 0]) * np.hypot(*(a[1:] - a[:-1]).T))); return s, base, lathe("Bulb", [(.2, pts[0][1] + .1)] + pts + [(.2, pts[-1][1])], glow(power, A, name="bulb glass"), 128)


def build8(tone="White Oak", open_=0.0, mode="wood", power=0.0, bulb=True):
    """mode: wood = wood base and cap; test = black base and turning part, white fixed part."""
    W = wood(tone); Wh = white(.2, name="White PLA"); Ws = white(.16, name="Shade PLA"); K = plain("Black PLA", (.012, .012, .013), .42)
    B_, F_ = (W, W) if mode == "wood" else (K, Wh)
    p = dict(body=finish_body(build_body(B_)), shade=build_shade8(Ws), margin=build_margin(F_), top=build_top(B_, STEP * open_), plate=build_plate(Wh if mode == "wood" else K), holder=build_holder(Wh)); p["mag1"], p["mag2"] = build_magnets()
    if bulb: p["socket"], p["neck"], p["bulb"] = build_bulb(power)
    for i, d in enumerate(L.FEET):
        f = pin(5, -1.2, P["plate_z"] + .8, L.FOOT_R, d, 64); f.name = f"felt{i}"; f.data.materials.append(plain("felt", (.05, .045, .04), .95))
    return p
