"""The LUMIS shades as clean grids, from the same formulas as the printed files (lampa/geom.py, lampa/lustra.py)."""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'lampa'))
import geom  # noqa: E402
import lustra  # noqa: E402

TAU, MM = 2 * math.pi, 0.001
SHADE_NTH, SHADE_NZ, SHADE_NI = 400, 88, 8


def shade_grid(kind, table=False, size='m'):
    """Outer and inner surface of a LUMIS shade as one grid, u around, v up (outer in the top 3/4)."""
    ph = np.linspace(0, TAU, SHADE_NTH + 1)
    zo, zi = np.linspace(0, 1, SHADE_NZ), np.linspace(1, 0, SHADE_NI)
    if table:
        Sp = geom.SPEC['shade']

        def ring(z, inner):
            R = np.full_like(ph, Sp['radius'] - 2 if kind == 'litho' else Sp['radius'] * 0.9) if inner else geom.shade_radius(kind, ph, np.full_like(ph, z))
            return np.stack([R * np.cos(ph), R * np.sin(ph), np.full_like(ph, Sp['z0'] + z * Sp['height'])], -1)
    else:
        P = lustra.P
        R0, (t0, t1) = P['sizes'][size], lustra.theta_range()

        def ring(z, inner):
            th = t0 + (t1 - t0) * z
            r = np.full_like(ph, R0 - P['wall']) if inner else R0 + lustra.texture(kind, ph, np.full_like(ph, z))
            return np.stack([r * math.sin(th) * np.cos(ph), r * math.sin(th) * np.sin(ph), R0 * math.cos(t0) - r * math.cos(th)], -1)
    V = np.concatenate([ring(z, False) for z in zo] + [ring(z, True) for z in zi]) * MM
    n, rows = SHADE_NTH + 1, SHADE_NZ + SHADE_NI
    UV = np.stack([np.tile(ph / TAU, rows), np.repeat(np.concatenate([0.25 + 0.75 * zo, 0.245 * zi]), n)], -1)
    F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(rows - 1) for j in range(SHADE_NTH)]
    return V, F, UV


def photo_transmission():
    """Light passed by each point of the sample lithophane, from the same map the print uses (0..1)."""
    import litofanie as L
    from PIL import Image
    v = np.asarray(L.litho_map(Image.open(os.path.join(ROOT, 'lampa', 'mostra', 'pisica.png')), 'front'), dtype=np.float32)
    return 0.04 + 0.96 * (v / 255.0) ** 1.3
