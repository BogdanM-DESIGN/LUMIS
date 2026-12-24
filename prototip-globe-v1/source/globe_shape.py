"""LUMIS Globe, prototype 1: the shape. A white globe with fine twisted pleats in a low bowl base whose rim rises to the right.
The outline goes from a rounded square at the foot to a circle at the mouth. Millimetres, the table is z = 0. Needs only numpy."""
import math
import numpy as np

H, BELLY, FOOT, MOUTH = 198.0, 102.0, 68.0, 59.0      # shade height; half width at the belly, the foot, the mouth
SQUARE, TWIST = 3.3, 52.0                             # 2 = circle; twist over the height, degrees
PLEATS, DEPTH, WALL, RIM = 72, 1.4, 0.9, 1.0          # pleats, their depth, thinnest wall, extra at the two rims
SEAT, FRONT, BACK, LIP = 16.0, 23.0, 66.0, 4.4        # base: where the shade stands, rim height at its lowest and highest, wall
GAP = 2.1                                             # air between base and shade, before the pleats
SPIN, HIGH = 0.35, math.radians(38)                   # how the lamp is turned; where the rim is highest (0 = right, 90 = back)
BULB_Z, BULB_R = 108.0, 22.5                          # bulb centre above the shade's foot, frosted 45 mm globe

lo, hi = math.sqrt(1 - (FOOT / BELLY) ** 2), math.sqrt(1 - (MOUTH / BELLY) ** 2)
A = H / (lo + hi); ZC = lo * A
sm = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))


def smooth_r(th, z):
    """The calm body, without pleats."""
    t = np.clip(z / H, 0, 1)
    n = 2 + (SQUARE - 2) * (1 - sm(t * 1.02))
    ph = th - math.radians(TWIST) * t
    k = (np.abs(np.cos(ph)) ** n + np.abs(np.sin(ph)) ** n) ** (-1 / n)
    return BELLY * np.sqrt(np.clip(1 - ((z - ZC) / A) ** 2, 0, 1)) * k * (1 - 0.045 * (n - 2)), ph


def shade(per_pleat=12, step=1.5):
    """Outer wall, inner wall, thickness. The columns of points follow the pleats, so every valley stays a clean line."""
    zs = np.concatenate([np.linspace(0, 9, 13)[:-1], np.linspace(9, H - 7, round((H - 16) / step) + 1), np.linspace(H - 7, H, 10)[1:]])
    u, z = np.meshgrid(np.linspace(0, 2 * math.pi, PLEATS * per_pleat + 1), zs)
    th = u + math.radians(TWIST) * z / H
    r, ph = smooth_r(th, z)
    rim = np.maximum(sm(1 - z / 9), sm(1 - (H - z) / 7))
    ridge = np.abs(np.sin(ph * PLEATS / 2)) * DEPTH * (1 - rim)
    out, inn = r + ridge + RIM * rim, r - WALL
    g = lambda q: np.stack([q * np.cos(th), q * np.sin(th), z], -1)
    return g(out), g(inn), ridge + RIM * rim + WALL


def grid(rows, uv=True):
    V_ = np.concatenate([q.reshape(-1, 3) for q in rows]); m = sum(q.shape[0] for q in rows); n = rows[0].shape[1]
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n - 1), indexing='ij'); a = (i * n + j).ravel()
    return V_, np.stack([a, a + 1, a + n + 1, a + n], -1)


def base(nth=720):
    th = np.linspace(0, 2 * math.pi, nth + 1)
    top = (FRONT + BACK) / 2 + (BACK - FRONT) / 2 * np.cos(th + SPIN - HIGH)
    rows = []
    body = lambda z: smooth_r(th, np.maximum(z - SEAT, 0))[0]
    P = lambda r, z: np.stack([r * np.cos(th), r * np.sin(th), z * np.ones_like(th)], -1)
    zc = top - LIP / 2; ease = lambda z: 1.7 * sm(1 - (zc - z) / 12)                      # the edge stands a little free of the pleats
    foot = lambda z: 7.0 * np.clip(1 - z / SEAT, 0, 1) ** 1.6
    rows.append(P(np.zeros_like(th), 0 * th)); rows.append(P(body(0 * th) + GAP + LIP - foot(0 * th) - 1.2, 0 * th))
    for s in np.linspace(0, 1, 40):
        z = 0.8 + s * (top - LIP / 2 - 0.8); rows.append(P(body(z) + ease(z) + GAP + LIP - foot(z), z))
    for a in np.linspace(0, math.pi, 10)[1:]:
        rows.append(P(body(zc) + ease(zc) + GAP + LIP / 2 + LIP / 2 * math.cos(a), zc + LIP / 2 * math.sin(a)))
    for s in np.linspace(0, 1, 20)[1:]:
        z = zc + s * (SEAT - zc); rows.append(P(body(z) + ease(z) + GAP, z))
    rows.append(P(np.zeros_like(th), SEAT * np.ones_like(th)))
    return np.stack(rows)
