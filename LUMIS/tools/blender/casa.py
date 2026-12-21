"""LUMIS "house at dusk": one continuous house, built and lit in Blender, baked for the website.

Four rooms in a row (metres, real scale), joined by doorways, one LUMIS lamp type each:
  salon  bottle-green limewash, Sfera Twist over a side table (the pull-cord room)
  masa   ochre, Lustra Trio over a dining table
  pat    oxblood, the Twist table lamp on a nightstand
  citit  ink blue, Litofanie on a side table, books
and `afara`: the garden and the front of the house, for the last shot.

Per room Cycles bakes, with a white lamp:
  albedo, normal   the surfaces (they also guide the denoiser)
  dusk             light from the blue-hour sky, direct and bounced
  lamp             light from that room's lamp (bounced only in `salon`, whose direct light is live)
and dusk + lamp for the lamp shades themselves (the light really passes through the 1.6 mm wall).
The browser adds dusk + lamp x level x colour(K) in linear space.

    python tools/blender/casa.py --rooms salon,masa,pat,citit,afara --size 2048 --samples 48
    python tools/blender/export_house.py
"""
import argparse
import base64
import json
import math
import os
import sys
import time

import numpy as np
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from piese import *  # noqa: E402,F401,F403
from piese import S, H, SHADE_NTH, SHADE_NZ, SHADE_NI, ROOT  # noqa: E402

OUT = os.path.join(ROOT, 'tools', 'blender', 'out', 'casa')
D, FRONT = 4.6, -0.35                 # back wall; inner face of the front wall, behind every camera
LAYOUT = {'salon': (0.0, 5.2), 'masa': (5.36, 5.0), 'pat': (10.52, 4.7), 'citit': (15.38, 4.4)}
HOUSE_W = 15.38 + 4.4
DOOR = (0.35, 1.55, 0.0, 2.25)        # y0, y1, z0, z1 in every partition
FRONT_WIN = {'salon': (1.0, 4.2, 0.0, 2.42), 'masa': (0.9, 4.1, 0.0, 2.42), 'pat': (0.9, 3.8, 0.0, 2.42), 'citit': (0.8, 3.0, 0.0, 2.42)}
DUSK = 4.0
LIGHT = {'DIRECT', 'INDIRECT'}         # light only; the surface colour is baked once and multiplied in afterwards


class Room:
    def __init__(self, rid, lamps=1):
        self.id = rid
        self.c = bpy.data.collections.new(f'camera-{rid}')
        bpy.context.scene.collection.children.link(self.c)
        self.X, self.W = LAYOUT.get(rid, (0, 0))
        self.lamps = Lamps(rid, lamps)
        self.windows, self.info = [], {}

    def __enter__(self):
        self.before = set(bpy.data.objects)
        return self

    def __exit__(self, *a):
        for ob in [o for o in bpy.data.objects if o not in self.before]:      # in a fixed order: the atlas depends on it
            for u in list(ob.users_collection):
                u.objects.unlink(ob)
            self.c.objects.link(ob)

    def shell(self, plaster, MT, left='door', right='door', back=(), side=None):
        """Floor, ceiling and four plaster skins with real openings. Windows: (x0, x1, z0, z1) from the room's edge."""
        X, x0, x1 = self.X, self.X, self.X + self.W
        add_mesh('podea', [(x0 - .08, FRONT - .2, 0), (x1 + .08, FRONT - .2, 0), (x1 + .08, D + .2, 0), (x0 - .08, D + .2, 0)], [(0, 1, 2, 3)], MT['floor'], smooth=False)
        add_mesh('tavan', [(x0 - .07, FRONT - .15, H), (x1 + .07, FRONT - .15, H), (x1 + .07, D + .15, H), (x0 - .07, D + .15, H)], [(3, 2, 1, 0)], MT['ceiling'], smooth=False)
        wall('x', x0, 1, FRONT, D, plaster, (DOOR,) if left == 'door' else ((side,) if side else ()), depth=0.08 if left == 'door' else 0.2)
        wall('x', x1, -1, FRONT, D, plaster, (DOOR,) if right == 'door' else (), depth=0.08)
        bw = [(X + a, X + b, c, d) for a, b, c, d in back]
        a, b, c, d = FRONT_WIN[self.id]
        fw = (X + a, X + b, c, d)
        wall('y', D, -1, x0, x1, plaster, bw, depth=0.2)
        wall('y', FRONT, 1, x0, x1, plaster, (fw,), depth=0.2)
        for w in bw:
            window('y', D + 0.11, *w, MT, nv=2 if w[1] - w[0] > 0.8 else 1, bar=0.74 if w[3] - w[2] > 1.6 else None)
            self.windows.append(['back', *w])
        window('y', FRONT - 0.11, *fw, MT, nv=3, bar=None)
        self.windows.append(['front', *fw])
        if side:
            window('x', x0 - 0.11, *side, MT, nv=2, bar=0.74)
            self.windows.append(['left', *side])

        def skirt(axis, c, a0, a1):
            if a1 - a0 > 0.05:
                box((0.014, a1 - a0, 0.07) if axis == 'x' else (a1 - a0, 0.014, 0.07),
                    (c, (a0 + a1) / 2, 0.035) if axis == 'x' else ((a0 + a1) / 2, c, 0.035), plaster, segs=1)
        a = x0
        for g in sorted(w for w in bw if w[2] < 0.1):
            skirt('y', D - 0.007, a, g[0]); a = g[1]
        skirt('y', D - 0.007, a, x1)
        skirt('x', x0 + 0.007, DOOR[1] if left == 'door' else FRONT, D)
        skirt('x', x1 - 0.007, DOOR[1] if right == 'door' else FRONT, D)
        if right == 'door':                          # a slim walnut lining in each doorway
            y0, y1, _, zt = DOOR
            for y in (y0 + 0.012, y1 - 0.012):
                box((0.20, 0.024, zt), (x1 + 0.08, y, zt / 2), MT['walnut_z'], bevel=0.003, segs=1)
            box((0.20, y1 - y0, 0.024), (x1 + 0.08, (y0 + y1) / 2, zt - 0.012), MT['walnut'], bevel=0.003, segs=1)


def room_salon(MT):
    R = Room('salon')
    with R:
        R.shell(mat('verde', limewash('#2F5F4B')), MT, left='wall', back=[(3.75, 4.95, 0.0, 2.42)], side=(1.4, 3.3, 0.55, 2.3))
        # a long, low walnut sideboard: five doors with shadow gaps, brass knobs, on a recessed base
        y, cx, L = D - 0.235, 1.95, 2.35
        box((L, 0.45, 0.50), (cx, y, 0.39), MT['walnut'])
        for i in range(5):
            w = (L - 0.05) / 5
            x = cx - L / 2 + 0.025 + w * (i + 0.5)
            box((w - 0.006, 0.018, 0.455), (x, y - 0.232, 0.39), MT['walnut_z'], bevel=0.0025, segs=2)
            k = lathe([(0, 0), (0.006, 0), (0.006, 0.012), (0.011, 0.016), (0.011, 0.022), (0, 0.024)], MT['brass'], (x + (w / 2 - 0.045) * (1 if i % 2 == 0 else -1), y - 0.241, 0.52), 24)
            k.rotation_euler = (math.radians(90), 0, 0)
        box((L - 0.2, 0.34, 0.14), (cx, y + 0.02, 0.07), MT['frame'], bevel=0)
        zt = 0.64
        lathe(soft([(0, 0), (0.075, 0), (0.115, 0.10), (0.105, 0.24), (0.045, 0.34), (0.032, 0.385), (0.043, 0.405)]), MT['opal'], (1.13, y, zt))
        branches((1.13, y, zt + 0.36), MT, 9, count=6, height=0.78, lean=0.55, leaf=0.085)
        lathe(soft([(0, 0), (0.06, 0), (0.105, 0.05), (0.10, 0.12), (0.045, 0.165), (0.04, 0.185)]), MT['clay'], (1.45, y - 0.03, zt))
        zb = books(2.45, y, zt, 3, 1, MT, rot=0.08)
        lathe([(0, 0.004), (0.05, 0.004), (0.105, 0.032), (0.12, 0.055), (0.117, 0.056), (0.10, 0.030), (0.045, 0), (0, 0)], MT['opal'], (2.46, y, zb))
        # reading spot under the lamp: round rug, pedestal table, tub chair
        LX, LY = 3.28, 2.42
        lathe([(0, 0.012), (1.18, 0.012), (1.2, 0.006), (1.2, 0)], MT['rug'], (3.55, 2.35, 0), 128)
        lathe([(0, 0.485), (0.236, 0.485), (0.24, 0.489), (0.24, 0.503), (0.236, 0.507), (0, 0.507)], MT['walnut'], (LX, LY, 0), 128)
        lathe(soft([(0.05, 0.035), (0.024, 0.06), (0.018, 0.30), (0.018, 0.485)], 2), MT['walnut_z'], (LX, LY, 0), 32)
        lathe([(0, 0.012), (0.15, 0.012), (0.15, 0.028), (0.145, 0.034), (0, 0.036)], MT['walnut'], (LX, LY, 0), 96)
        books(LX - 0.045, LY + 0.02, 0.507, 2, 3, MT, rot=0.5)
        cup(LX + 0.13, LY - 0.08, 0.507, MT['opal'])
        tub_chair(4.22, 2.62, math.radians(-62), MT)
        # tall branches in a clay pot, in the dark corner by the side window
        lathe(soft([(0, 0), (0.15, 0), (0.205, 0.17), (0.19, 0.36), (0.165, 0.40)]), MT['clay'], (0.42, D - 0.5, 0))
        branches((0.42, D - 0.5, 0.32), MT, 21, count=9, height=1.75, lean=0.42, leaf=0.105)
        curtain('y', D - 0.09, 3.40, 3.80, 0.02, H - 0.03, MT['sheer'], folds=6, seed=2)
        curtain('y', D - 0.09, 4.93, 5.16, 0.02, H - 0.03, MT['sheer'], folds=4, seed=3)
        rod(0.008, 1.84, (4.27, D - 0.09, H - 0.03), MT['steel'], 12, rot=(0, math.radians(90), 0))
        # the lamp, and its pull cord from a ceiling switch (the cord itself is drawn live)
        R.lamps.pendant('twist', LX, LY, 1.36, 90, MT, rose=(MT['ceiling'], 0.055))
        R.info['pull'] = dict(top=[LX - 0.33, LY - 0.12, H - 0.02], end=1.30)
        lathe([(0, 0), (0.026, 0), (0.03, 0.006), (0.03, 0.02), (0, 0.02)], MT['brass'], (LX - 0.33, LY - 0.12, H - 0.02), 40)
    return R


def room_masa(MT):
    R = Room('masa', lamps=3)
    X = R.X
    with R:
        R.shell(mat('ocru', limewash('#B27B2B')), MT, back=[(3.35, 4.45, 0.95, 2.25)])
        cx, cy, L, Wd, h = X + 2.55, 2.55, 2.15, 0.94, 0.75
        box((L, Wd, 0.034), (cx, cy, h - 0.017), MT['oak'], bevel=0.012, segs=4)
        for sx in (-1, 1):
            for sy in (-1, 1):
                rod(0.021, h - 0.03, (cx + sx * (L / 2 - 0.16), cy + sy * (Wd / 2 - 0.13), (h - 0.03) / 2), MT['oak_z'], 24, 0.031)
        for sy in (-1, 1):
            box((L - 0.42, 0.03, 0.07), (cx, cy + sy * (Wd / 2 - 0.13), h - 0.075), MT['oak'])
        for i, dx in enumerate((-0.64, 0.02, 0.66)):
            dining_chair(cx + dx, cy + 0.66 + 0.02 * i, math.radians(2 - 3 * i), MT)
        for i, dx in enumerate((-0.52, 0.42)):
            dining_chair(cx + dx, cy - 0.70 - 0.05 * i, math.radians(180 + (7 if i else -5)), MT)
        # on the table: a clay bowl with pears, a jug with branches, two plates, folded napkins
        lathe(soft([(0, 0), (0.05, 0), (0.14, 0.048), (0.168, 0.084), (0.172, 0.082), (0.15, 0.05), (0.06, 0.006), (0, 0.006)], 2), MT['clay'], (cx - 0.16, cy + 0.02, h))
        pm = mat('para', plain('#8E8437', 0.55, (90, 0.05, 3)))
        for a, t in ((10, .5), (130, -.4), (250, .35)):
            pear(cx - 0.16 + 0.052 * math.cos(math.radians(a)), cy + 0.02 + 0.052 * math.sin(math.radians(a)), h + 0.022, pm, t)
        pear(cx - 0.155, cy + 0.02, h + 0.082, pm, 1.2)
        lathe(soft([(0, 0), (0.055, 0), (0.078, 0.07), (0.06, 0.17), (0.035, 0.215), (0.041, 0.235)]), MT['ink'], (cx + 0.56, cy + 0.14, h))
        branches((cx + 0.56, cy + 0.14, h + 0.21), MT, 5, count=5, height=0.42, lean=0.6, leaf=0.065)
        for dx, dy in ((-0.62, -0.24), (0.40, -0.26)):
            plate(cx + dx, cy + dy, h, 0.135, MT['opal']); plate(cx + dx, cy + dy, h + 0.006, 0.098, MT['ink'])
            box((0.09, 0.19, 0.008), (cx + dx + 0.21, cy + dy, h + 0.004), MT['linen_white'], bevel=0.003, rot=0.05)
        # two floating shelves with everyday ceramics
        for z in (1.42, 1.82):
            box((1.75, 0.24, 0.035), (X + 1.35, D - 0.12, z), MT['walnut'])
        z1, z2, x = 1.4375, 1.8375, X + 0.62
        rng = np.random.default_rng(4)
        for i in range(7):
            r, hh = rng.uniform(0.04, 0.07), rng.uniform(0.07, 0.16)
            lathe(soft([(0, 0), (r * .75, 0), (r, hh * .4), (r * .8, hh * .85), (r * .62, hh)], 2), MT[('opal', 'clay', 'ink', 'opal')[i % 4]], (x + r, D - 0.13, z1), 40)
            x += 2 * r + rng.uniform(0.03, 0.09)
        for i in range(6):
            plate(X + 0.75, D - 0.13, z2 + 0.012 * i, 0.105, MT['opal'])
        lathe(soft([(0, 0), (0.06, 0), (0.09, 0.09), (0.05, 0.2), (0.028, 0.25), (0.034, 0.265)]), MT['clay'], (X + 1.18, D - 0.13, z2), 56)
        lathe(soft([(0, 0), (0.05, 0), (0.115, 0.05), (0.12, 0.09)], 2), MT['ink'], (X + 1.55, D - 0.13, z2), 56)
        books(X + 1.98, D - 0.13, z2, 3, 8, MT)
        # Lustra Trio, as in the configurator: three spheres from one 23 cm canopy, in steps
        zb = h + 0.62
        for a, kind, dz, sp in ((210, 'ribbed', 0.0, 0.2), (330, 'twist', 0.23, 0.9), (90, 'wave', 0.46, 0.4)):
            R.lamps.pendant(kind, cx + 0.072 * math.cos(math.radians(a)), cy + 0.072 * math.sin(math.radians(a)), zb + dz, 34, MT, spin=sp)
        lathe([(0, 0), (0.112, 0), (0.115, 0.003), (0.115, 0.03), (0, 0.03)], MT['ceiling'], (cx, cy, H - 0.03), 128)
    return R


def room_pat(MT):
    R = Room('pat')
    X = R.X
    with R:
        R.shell(mat('oxblood', limewash('#712F2A')), MT, back=[(3.72, 4.34, 0.75, 2.3)])
        # bed: walnut platform, upholstered headboard, mattress, duvet, pillows
        bx0, bx1, by0, by1 = X + 0.70, X + 2.38, 2.42, D - 0.16
        mx, my = (bx0 + bx1) / 2, (by0 + by1) / 2
        ocru = mat('perna-#A4742B', cloth('#A4742B'))
        box((bx1 - bx0 + 0.08, by1 - by0 + 0.05, 0.16), (mx, my, 0.20), MT['walnut'], bevel=0.008)
        for sx in (bx0 + 0.12, bx1 - 0.12):
            for sy in (by0 + 0.15, by1 - 0.15):
                box((0.06, 0.06, 0.12), (sx, sy, 0.06), MT['walnut_z'])
        box((bx1 - bx0, by1 - by0, 0.24), (mx, my, 0.40), MT['linen_white'], bevel=0.06, segs=5)
        box((bx1 - bx0 + 0.22, 0.10, 0.86), (mx, D - 0.07, 0.62), mat('tablie', cloth('#B79F7E')), bevel=0.045, segs=6)
        duvet(bx0 - 0.015, bx1 + 0.015, by0 - 0.02, by1 - 0.62, 0.555, MT['linen_white'])
        cushion((0.74, 0.50, 0.20), (mx + 0.41, by1 - 0.23, 0.66), MT['linen_white'], rot=(math.radians(38), 0, 0.03), seed=1)
        cushion((0.74, 0.50, 0.20), (mx - 0.41, by1 - 0.23, 0.66), MT['linen_white'], rot=(math.radians(36), 0, -0.04), seed=2)
        cushion((0.50, 0.50, 0.17), (mx + 0.30, by1 - 0.44, 0.70), ocru, rot=(math.radians(52), 0, -0.10), seed=3)
        # nightstand: a walnut drum with one drawer line
        nx, ny = X + 2.92, D - 0.33
        lathe([(0, 0.075), (0.228, 0.075), (0.232, 0.079), (0.232, 0.275), (0.228, 0.278), (0.228, 0.284), (0.232, 0.287), (0.232, 0.478), (0.228, 0.482), (0, 0.482)], MT['walnut'], (nx, ny, 0), 128)
        lathe([(0, 0), (0.19, 0), (0.19, 0.075), (0, 0.075)], MT['frame'], (nx, ny, 0), 64)
        R.lamps.table('twist', 'galet', nx - 0.01, ny + 0.03, 0.482, 26, MT, base_mat=mat('soclu-grafit', plain('#48484A', 0.6)))
        books(nx + 0.02, ny - 0.145, 0.482, 1, 12, MT, rot=0.15)
        cup(nx + 0.155, ny - 0.02, 0.482, MT['opal'])
        roz = mat('voal-roz', cloth('#C9A493', translucent=0.5, weave=700))
        curtain('y', D - 0.08, X + 3.42, X + 3.76, 0.02, H - 0.03, roz, folds=5, seed=5)
        curtain('y', D - 0.08, X + 4.30, X + 4.62, 0.02, H - 0.03, roz, folds=5, seed=6)
        rod(0.008, 1.24, (X + 4.02, D - 0.08, H - 0.03), MT['steel'], 12, rot=(0, math.radians(90), 0))
        # a bench at the foot of the bed with a folded blanket
        box((1.1, 0.34, 0.05), (mx, 1.94, 0.43), MT['walnut'], bevel=0.008)
        for sx in (-0.45, 0.45):
            box((0.05, 0.28, 0.405), (mx + sx, 1.94, 0.2025), MT['walnut_z'])
        for i in range(3):
            box((0.46, 0.30, 0.03), (mx - 0.2, 1.94, 0.472 + 0.029 * i), mat('patura', cloth('#3E4F63', weave=200)), bevel=0.013, segs=4, rot=0.03)
    return R


def room_citit(MT):
    R = Room('citit')
    X = R.X
    with R:
        R.shell(mat('albastru', limewash('#2C405F')), MT, right='wall', back=[(0.55, 1.75, 0.0, 2.42)])
        # built-in walnut shelves, floor to ceiling, on the right of the back wall
        sx0, sx1, dp = X + 2.35, X + 4.3, 0.30
        yb, mid = D - dp, X + 3.325
        for z in (0.08, 0.46, 0.84, 1.22, 1.60, 1.98, 2.36, 2.70):
            box((sx1 - sx0, dp, 0.028), (mid, D - dp / 2, z), MT['walnut'], bevel=0.002, segs=1)
        for x in (sx0, mid, sx1):
            box((0.028, dp, 2.72), (x, D - dp / 2, 1.36), MT['walnut_z'], bevel=0.002, segs=1)
        seed = 30
        for i, z in enumerate((0.094, 0.474, 0.854, 1.234, 1.614, 1.994, 2.374)):
            for j in range(2):
                a, b = (sx0 + 0.02, mid - 0.02) if j == 0 else (mid + 0.02, sx1 - 0.02)
                seed += 1
                if (i + j) % 5 == 2:                    # an open bay: a pot and a short row
                    lathe(soft([(0, 0), (0.06, 0), (0.095, 0.08), (0.06, 0.17), (0.04, 0.2)]), (MT['clay'], MT['opal'], MT['ink'])[seed % 3], (a + 0.16, D - 0.16, z), 48)
                    row_of_books(a + 0.36, b, yb + 0.03, z, seed)
                elif (i + j) % 7 == 4:
                    row_of_books(a, b - 0.34, yb + 0.03, z, seed)
                    books(b - 0.17, D - 0.16, z, 4, seed, MT)
                else:
                    row_of_books(a, b, yb + 0.03, z, seed)
        # chair, tripod table, the lamp with the photo
        tub_chair(X + 3.22, 2.52, math.radians(-28), MT, mat('catifea', cloth('#6E2A28', weave=900)))
        lathe([(0, 0.012), (1.05, 0.012), (1.07, 0.006), (1.07, 0)], MT['rug'], (X + 2.9, 2.35, 0), 128)
        tx, ty, th = X + 2.33, 2.62, 0.56
        lathe([(0, th - 0.022), (0.206, th - 0.022), (0.21, th - 0.018), (0.21, th - 0.004), (0.206, th), (0, th)], MT['walnut'], (tx, ty, 0), 128)
        for a in (90, 210, 330):
            rod(0.011, th - 0.02, (tx + 0.13 * math.cos(math.radians(a)), ty + 0.13 * math.sin(math.radians(a)), (th - 0.02) / 2), MT['walnut_z'], 16, 0.015)
        R.lamps.table('litho', 'galet', tx, ty, th, 30, MT, spin=math.radians(-20), base_mat=mat('soclu-champagne', plain('#CDB68C', 0.6)), litho=photo_transmission())
        books(X + 3.95, 1.75, 0, 5, 77, MT, rot=0.4)
        curtain('y', D - 0.08, X + 0.22, X + 0.58, 0.02, H - 0.03, MT['sheer'], folds=5, seed=8)
        curtain('y', D - 0.08, X + 1.72, X + 2.1, 0.02, H - 0.03, MT['sheer'], folds=5, seed=9)
        rod(0.008, 2.0, (X + 1.16, D - 0.08, H - 0.03), MT['steel'], 12, rot=(0, math.radians(90), 0))
    return R


def outside(MT):
    """Front of the house, roof, terrace, garden; dark trees and hedges all around."""
    R = Room('afara')
    with R:
        yf, zr = FRONT - 0.22, H + 0.14
        x0, x1 = -0.32, HOUSE_W + 0.32
        holes = [(LAYOUT[r][0] + a, LAYOUT[r][0] + b, c, d) for r, (a, b, c, d) in FRONT_WIN.items()]
        wall('y', yf, -1, x0, x1, MT['facade'], holes, depth=0.08, z1=zr)
        wall('x', x0, -1, yf, D + 0.3, MT['facade'], [(1.4, 3.3, 0.55, 2.3)], depth=0.1, z1=zr)
        wall('x', x1, 1, yf, D + 0.3, MT['facade'], (), z1=zr)
        # flat roof, deep timber soffit over a stone terrace, slim posts
        xa, xb, ya, yb_ = x0 - .5, x1 + .5, yf - 1.55, D + .8
        add_mesh('acoperis', [(xa, ya, zr + .3), (xb, ya, zr + .3), (xb, yb_, zr + .3), (xa, yb_, zr + .3)], [(0, 1, 2, 3)], MT['stone'], smooth=False)
        add_mesh('streasina', [(xa, ya, zr), (xb, ya, zr), (xb, yf, zr), (xa, yf, zr)], [(3, 2, 1, 0)], MT['soffit'], smooth=False)
        box((xb - xa + 0.04, 0.04, 0.34), ((xa + xb) / 2, ya - 0.02, zr + 0.15), MT['frame'], segs=1)
        for sx in (xa - .02, xb + .02):
            box((0.04, yb_ - ya, 0.34), (sx, (ya + yb_) / 2, zr + 0.15), MT['frame'], segs=1)
        for px in (-0.1, *[LAYOUT[r][0] - 0.08 for r in ('masa', 'pat', 'citit')], HOUSE_W + 0.1):
            box((0.09, 0.09, zr), (px, yf - 1.42, zr / 2), MT['frame'], segs=1)
        n = 14
        w = (x1 - x0 + 0.6) / n
        for i in range(n):
            box((w - 0.015, 2.1, 0.10), (x0 - 0.3 + w * (i + 0.5), yf - 1.04, -0.052), MT['stone'], bevel=0.008, segs=2)
        rng = np.random.default_rng(11)
        for i in range(9):
            box((1.05, 0.52, 0.06), (9.6 + 0.16 * math.sin(i * 1.3), yf - 2.75 - 0.95 * i, -0.075), MT['stone'], bevel=0.012, segs=2, rot=rng.uniform(-.06, .06))
        add_mesh('gazon', [(-22, -32, -0.10), (42, -32, -0.10), (42, 22, -0.10), (-22, 22, -0.10)], [(0, 1, 2, 3)], MT['lawn'], smooth=False)
        hm = mat('gard-viu', flat((0.012, 0.020, 0.013), 1), 'live')
        tm = mat('coroana', flat((0.010, 0.016, 0.011), 1), 'live')
        grasses(hm, -3, HOUSE_W + 3, yf - 2.2, (8.7, 10.5))
        for i, (tx, ty, h, s) in enumerate([(-6.5, 9, 9.5, 1), (-1.5, 13.5, 11, 1.15), (3.6, 11.5, 8.5, .9), (8.2, 14.5, 12, 1.2), (12.8, 11.2, 9, 1), (17.4, 13.2, 11, 1.1),
                                            (22.5, 10.5, 9.5, 1), (27, 5, 10, 1.1), (-8.5, 2.2, 8.5, .95), (-11, -6, 10, 1.1), (31, -7, 10.5, 1.1)]):
            tree(tx, ty, h, s, 40 + i, MT, tm)
        hedge('y', 7.2, -14, 34, 1.65, hm, 5)
        hedge('x', -5.6, -3, 7.2, 1.5, hm, 6)
    return R


BUILDERS = {'salon': room_salon, 'masa': room_masa, 'pat': room_pat, 'citit': room_citit, 'afara': outside}


# ----------------------------------------------------------------------------- sky

def dusk_world():
    """Blue hour. The same stops are in js/casa/house.js, which draws the visible sky."""
    w = bpy.data.worlds.get('amurg') or bpy.data.worlds.new('amurg')
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out, bg = nt.nodes.new('ShaderNodeOutputWorld'), nt.nodes.new('ShaderNodeBackground')
    tc, sep, ramp = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ'), nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, (0.15, 0.115, 0.155, 1)       # the last warmth at the horizon
    el[1].position, el[1].color = 0.10, (0.075, 0.092, 0.21, 1)
    e = el.new(0.42); e.color = (0.027, 0.048, 0.145, 1)
    e = el.new(1.0); e.color = (0.012, 0.022, 0.075, 1)
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])                # direction z
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = DUSK
    nt.links.new(bg.outputs[0], out.inputs['Surface'])
    bpy.context.scene.world = w


def black_world():
    w = bpy.data.worlds.get('negru') or bpy.data.worlds.new('negru')
    w.use_nodes = True
    w.node_tree.nodes.clear()
    out, bg = w.node_tree.nodes.new('ShaderNodeOutputWorld'), w.node_tree.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = 0.0
    w.node_tree.links.new(bg.outputs[0], out.inputs['Surface'])
    bpy.context.scene.world = w


# ----------------------------------------------------------------------------- grouping, atlas, bake

def sel(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    if objs:
        bpy.context.view_layer.objects.active = objs[0]


def group_by_material(R):
    """Apply modifiers and join into one object per material. Returns {kind: [objects]}."""
    bpy.context.view_layer.update()
    objs = [o for o in R.c.objects if o.type == 'MESH']
    shades = [o for o in objs if o.data.materials[0].get('kind') == 'shade']
    rest = [o for o in objs if o not in shades]
    sel(rest)
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in rest:
        if o.data.materials[0].get('kind', 'bake') in ('bake', 'gloss') and not o.data.uv_layers:
            box_map(o)
    by = {}
    for o in rest:
        by.setdefault(o.data.materials[0].name, []).append(o)
    kinds = {'shade': shades}
    for name, group in by.items():
        sel(group)
        if len(group) > 1:
            bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        ob.name = f'{R.id}|{name}'
        kinds.setdefault(bpy.data.materials[name].get('kind', 'bake'), []).append(ob)
    return kinds


# lightmap detail, relative: much for what stands near the camera, little for ceilings and big plain walls
DETAIL = {'tavan': 0.32, 'parchet': 0.80, 'verde': 0.50, 'ocru': 0.50, 'oxblood': 0.50, 'albastru': 0.50, 'toc': 0.45, 'covor': 0.9, 'voal': 0.9, 'voal-roz': 0.9,
          'gazon': 0.10, 'acoperis': 0.12, 'fatada': 0.6, 'streasina': 0.55, 'piatra': 0.6}
PROPS = 1.75


def box_map(ob, size_m=0.010):
    """UV islands by dominant axis, in metres: a bevelled box gives six clean rectangles, a vase six patches.
    Anything thinner than `size_m` is widened, so every face owns some texels."""
    me = ob.data
    nf, nl = len(me.polygons), len(me.loops)
    N = np.empty(nf * 3, np.float32); me.polygons.foreach_get('normal', N); N = N.reshape(-1, 3)
    ls = np.empty(nf, np.int32); me.polygons.foreach_get('loop_start', ls)
    lt = np.empty(nf, np.int32); me.polygons.foreach_get('loop_total', lt)
    ei = np.empty(nl, np.int32); me.loops.foreach_get('edge_index', ei)
    vi = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', vi)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    ax = np.abs(N).argmax(1)
    side = ax * 2 + (N[np.arange(nf), ax] > 0)
    parent = list(range(nf))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    first = {}
    face = np.repeat(np.arange(nf), lt)
    for f, e in zip(face.tolist(), ei.tolist()):
        g = first.setdefault((e, int(side[f])), f)
        if g != f:
            parent[find(f)] = find(g)
    root = np.array([find(f) for f in range(nf)])
    _, comp = np.unique(root, return_inverse=True)
    P = co[vi]
    A = ax[face]
    uv = np.where((A == 0)[:, None], P[:, [1, 2]], np.where((A == 1)[:, None], P[:, [0, 2]], P[:, [0, 1]])).astype(np.float64)
    c = comp[face]
    n = comp.max() + 1
    lo, hi = np.full((n, 2), 1e9), np.full((n, 2), -1e9)
    np.minimum.at(lo, c, uv); np.maximum.at(hi, c, uv)
    sc = np.maximum(1.0, size_m / np.maximum(hi - lo, 1e-6))
    uv = (uv - lo[c]) * np.minimum(sc[c], 1e4)
    uv[:, 0] += (c % 64) * 8.0                       # apart from each other: the packer moves them anyway
    uv[:, 1] += (c // 64) * 8.0
    lay = me.uv_layers.new(name='lightmap') if not me.uv_layers else me.uv_layers[0]
    lay.data.foreach_set('uv', uv.astype(np.float32).ravel())


def atlas(objs, margin):
    """Pack all islands of a room into one square. Their sizes are in metres, weighted by DETAIL."""
    for o in objs:
        f = DETAIL.get(o.data.materials[0].name, PROPS)
        lay = o.data.uv_layers[0].data
        co = np.empty(len(lay) * 2, np.float32)
        lay.foreach_get('uv', co)
        lay.foreach_set('uv', co * f)
    sel(objs)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(margin=margin, margin_method='FRACTION', rotate=True, shape_method='AABB', scale=True)
    bpy.ops.object.mode_set(mode='OBJECT')


def bake(objs, name, size, passes, samples, kind='DIFFUSE'):
    w, h = (size, size) if isinstance(size, int) else size
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    img = bpy.data.images.new(name, w, h, float_buffer=True, alpha=False)
    img.colorspace_settings.name = 'Linear Rec.709'
    bpy.context.scene.cycles.samples = samples
    for m in {m for o in objs for m in o.data.materials}:
        nt = m.node_tree
        n = nt.nodes.get('BAKE') or nt.nodes.new('ShaderNodeTexImage')
        n.name, n.image = 'BAKE', img
        for other in nt.nodes:
            other.select = False
        n.select = True
        nt.nodes.active = n
    sel(objs)
    t = time.time()
    kw = dict(pass_filter=set(passes)) if kind == 'DIFFUSE' else dict(normal_space='OBJECT')
    r = bpy.ops.object.bake(type=kind, use_clear=True, margin=10, margin_type='EXTEND', **kw)
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    a = px.reshape(h, w, 4)[:, :, :3]
    np.save(os.path.join(OUT, f'{name}.npy'), a)
    print(f'  bake {name} {w}x{h} {kind} {sorted(passes)} {r} {time.time() - t:.0f} s  mean {a.mean():.5f} max {a.max():.3f}', flush=True)


# ----------------------------------------------------------------------------- geometry for the browser

def b64(a):
    return base64.b64encode(a.tobytes()).decode()


def export_mesh(ob):
    """Triangles with split normals and the lightmap UV, y up, quantised to 16 / 8 bits, for JSON."""
    me = ob.data
    me.calc_loop_triangles()
    nl = len(me.loops)
    vi = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', vi)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
    nr = np.empty(nl * 3, np.float32); me.corner_normals.foreach_get('vector', nr)
    P, N = co.reshape(-1, 3)[vi], nr.reshape(-1, 3)
    uv = np.zeros((nl, 2), np.float32)
    if me.uv_layers:
        u = np.empty(nl * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', u); uv = u.reshape(-1, 2)
    tri = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('loops', tri)
    P = np.stack([P[:, 0], P[:, 2], -P[:, 1]], -1)
    N = np.stack([N[:, 0], N[:, 2], -N[:, 1]], -1)
    lo, hi = P.min(0), P.max(0)
    span = np.maximum(hi - lo, 1e-5)
    qp = np.round((P - lo) / span * 65535).astype(np.uint16)
    qn = np.round(np.clip(N, -1, 1) * 127).astype(np.int8)
    qu = np.round(np.clip(np.stack([uv[:, 0], 1 - uv[:, 1]], -1), 0, 1) * 65535).astype(np.uint16)
    key = np.concatenate([qp.astype(np.int32), qn.astype(np.int32), qu.astype(np.int32)], 1)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    idx = inv.reshape(-1)[tri]
    seen = idx[np.sort(np.unique(idx, return_index=True)[1])]       # first-use order compresses better
    order = np.empty(len(first), np.int64); order[seen] = np.arange(len(seen))
    idx, pick = order[idx], first[seen]
    big, m = len(seen) > 65535, me.materials[0]
    kind = m.get('kind', 'bake')
    pad = np.zeros((len(pick), 1))
    out = dict(name=m.name, kind=kind, n=len(seen), t=len(idx) // 3, big=int(big),
               lo=[round(float(v), 5) for v in lo], span=[round(float(v), 5) for v in span],
               p=b64(np.concatenate([qp[pick], pad.astype(np.uint16)], 1)), nr=b64(np.concatenate([qn[pick], pad.astype(np.int8)], 1)),
               i=b64(idx.astype(np.uint32 if big else np.uint16)))
    if kind in ('bake', 'gloss'):
        out['uv'] = b64(qu[pick])
    if m.name in ('coroana', 'gard-viu'):
        del out['nr']                   # flat silhouettes
    if kind in ('metal', 'live'):
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        out['color'] = [round(float(v), 4) for v in bsdf.inputs['Base Color'].default_value[:3]]
    if 'rough' in m:
        out['rough'] = round(float(m['rough']), 3)
    return out


# ----------------------------------------------------------------------------- main

def build(rooms, size, samples, geometry_only=False):
    S.reset()
    sc = bpy.context.scene
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.transmission_bounces = 9, 6, 6
    sc.cycles.sample_clamp_indirect, sc.cycles.sample_clamp_direct = 4, 0
    sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    MT = materials()
    built = {rid: BUILDERS[rid](MT) for rid in BUILDERS}          # the whole house stands for every bake
    kinds = {rid: group_by_material(built[rid]) for rid in BUILDERS}
    print(f'  built in {time.time() - t0:.0f} s', flush=True)
    for o in bpy.data.objects:                                    # panes would only add noise
        if o.type == 'MESH' and o.data.materials and o.data.materials[0].get('kind') == 'glass':
            o.hide_render = True
    lights = [o for o in bpy.data.objects if o.type == 'LIGHT']
    for job in rooms:                                             # "salon" or "salon:3072:24" (size, samples)
        rid, *opt = job.split(':')
        if opt:
            size, samples = int(opt[0]), int(opt[1])
        R, K = built[rid], kinds[rid]
        baked = K.get('bake', []) + K.get('gloss', [])
        atlas(baked, margin=0.0011)
        meshes = [export_mesh(o) for k in ('bake', 'gloss', 'metal', 'live', 'glass') for o in K.get(k, [])]
        if rid == 'afara':              # the garden is seen from every room, so it loads before the facade
            leafy = [m for m in meshes if m['name'] in ('coroana', 'gard-viu', 'ram', 'ierburi')]
            json.dump(dict(room='gradina', meshes=leafy), open(os.path.join(OUT, 'gradina.json'), 'w'))
            meshes = [m for m in meshes if m not in leafy]
        json.dump(dict(room=rid, meshes=meshes), open(os.path.join(OUT, f'{rid}.json'), 'w'))
        json.dump(dict(x=R.X, w=R.W, h=H, d=D, front=FRONT, windows=R.windows, lamps=R.lamps.items, info=R.info,
                       shade=dict(nth=SHADE_NTH, nz=SHADE_NZ, ni=SHADE_NI, tiles=R.lamps.count)), open(os.path.join(OUT, f'{rid}-meta.json'), 'w'), indent=1)
        print(f'  {rid}: {sum(m["n"] for m in meshes)} vertices, {sum(m["t"] for m in meshes)} triangles', flush=True)
        if geometry_only:
            continue
        bake(baked, f'{rid}-albedo', size, {'COLOR'}, 8)
        bake(baked, f'{rid}-normal', size, set(), 1, kind='NORMAL')
        shade_size = (1024, 512) if R.lamps.count == 1 else (2048, 512)
        for l in lights:
            l.hide_render = True
        dusk_world()
        bake(baked, f'{rid}-dusk', size, LIGHT, samples)
        if K['shade']:
            bake(K['shade'], f'{rid}-shade-dusk', shade_size, LIGHT | {'COLOR'}, samples)
        black_world()
        if rid == 'afara':
            for other in LAYOUT:
                for l in lights:
                    l.hide_render = l not in built[other].lamps.lights
                bake(baked, f'afara-lamp-{other}', size // 2, LIGHT, samples)
            continue
        for l in R.lamps.lights:
            l.hide_render = False
        bake(baked, f'{rid}-lamp', size, {'INDIRECT'} if rid == 'salon' else LIGHT, samples)
        bake(K['shade'], f'{rid}-shade-lamp', shade_size, LIGHT | {'COLOR'}, samples * 2)
    print(f'  total {time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--rooms', default='salon')
    ap.add_argument('--size', type=int, default=1024)
    ap.add_argument('--samples', type=int, default=32)
    ap.add_argument('--geometry', action='store_true')
    a = ap.parse_args()
    build(a.rooms.split(','), a.size, a.samples, a.geometry)
