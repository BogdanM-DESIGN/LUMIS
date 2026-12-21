"""Draws the sample picture used on the site for the lithophane: a family on the beach at sunset.

It is an illustration, not a photo of real people, so it can be shown and printed freely.
The figures are silhouettes on purpose: on a lithophane, dark shapes against a bright sky
read clearly from across a room, and the picture still says "family" without showing faces.

    python lampa/mostra/familie.py            # writes lampa/mostra/familie.png (2400 x 1200)
"""
import math
import random
from pathlib import Path

import cairocffi as cairo
import numpy as np
from PIL import Image, ImageFilter

W, H = 2400, 1200
HORIZON = 0.585 * H
SHORE = 0.70 * H
GROUND = 0.885 * H          # where the family stands
OUT = Path(__file__).with_name('familie.png')


def capsule(c, x1, y1, x2, y2, w):
    c.set_line_width(w)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(x1, y1)
    c.line_to(x2, y2)
    c.stroke()


def limb(c, pts, w0, w1):
    """A tapered limb through a list of joints: width w0 at the first joint, w1 at the last."""
    n = len(pts) - 1
    for i in range(n):
        a, b = pts[i], pts[i + 1]
        wa = w0 + (w1 - w0) * i / n
        wb = w0 + (w1 - w0) * (i + 1) / n
        steps = 10
        for k in range(steps):
            t0, t1 = k / steps, (k + 1) / steps
            capsule(c, a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0,
                    a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1, wa + (wb - wa) * (t0 + t1) / 2)


def ellipse(c, x, y, rx, ry, rot=0.0):
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(rx, ry)
    c.arc(0, 0, 1, 0, 2 * math.pi)
    c.restore()
    c.fill()


def torso(c, cx, ys, yh, ws, ww, wh):
    """Shoulders at ys (width ws), waist between, hips at yh (width wh)."""
    yw = ys + (yh - ys) * 0.62
    c.move_to(cx - ws / 2, ys + ws * 0.10)
    c.curve_to(cx - ws / 2, ys - ws * 0.06, cx - ws * 0.18, ys - ws * 0.08, cx, ys - ws * 0.08)
    c.curve_to(cx + ws * 0.18, ys - ws * 0.08, cx + ws / 2, ys - ws * 0.06, cx + ws / 2, ys + ws * 0.10)
    c.curve_to(cx + ws * 0.48, yw - (yw - ys) * 0.3, cx + ww / 2, yw - (yw - ys) * 0.1, cx + ww / 2, yw)
    c.curve_to(cx + ww / 2, yw + (yh - yw) * 0.4, cx + wh / 2, yh - (yh - yw) * 0.3, cx + wh / 2, yh)
    c.line_to(cx - wh / 2, yh)
    c.curve_to(cx - wh / 2, yh - (yh - yw) * 0.3, cx - ww / 2, yw + (yh - yw) * 0.4, cx - ww / 2, yw)
    c.curve_to(cx - ww / 2, yw - (yw - ys) * 0.1, cx - ws * 0.48, yw - (yw - ys) * 0.3, cx - ws / 2, ys + ws * 0.10)
    c.close_path()
    c.fill()


def head(c, cx, cy, r, tilt=0.0):
    ellipse(c, cx, cy, r * 0.86, r, tilt)
    capsule(c, cx, cy + r * 0.6, cx, cy + r * 1.45, r * 0.78)        # neck


def man(c, cx, h, left_hand=None, right_hand=None):
    """Returns the joints the caller needs (shoulder tops) and draws the man. Hands: target points."""
    yg = GROUND
    r = 0.066 * h
    ys = yg - 0.815 * h
    yh = yg - 0.50 * h
    head(c, cx, yg - h + r, r)
    torso(c, cx, ys, yh + 0.02 * h, 0.255 * h, 0.17 * h, 0.175 * h)
    # legs: slightly apart, relaxed stance
    for sgn, spread in ((-1, 0.07), (1, 0.06)):
        hip = (cx + sgn * 0.048 * h, yh)
        knee = (cx + sgn * (0.048 + spread * 0.5) * h, yg - 0.27 * h)
        ankle = (cx + sgn * (0.048 + spread) * h, yg - 0.035 * h)
        limb(c, [hip, knee, ankle], 0.092 * h, 0.04 * h)
        ellipse(c, ankle[0] + sgn * 0.012 * h, yg - 0.014 * h, 0.042 * h, 0.017 * h)
    shoulders = {}
    for sgn, target in ((-1, left_hand), (1, right_hand)):
        sh = (cx + sgn * 0.105 * h, ys + 0.03 * h)
        shoulders[sgn] = sh
        if target is None:
            elbow = (sh[0] + sgn * 0.035 * h, sh[1] + 0.17 * h)
            hand = (elbow[0] + sgn * 0.01 * h, elbow[1] + 0.165 * h)
        else:
            hand = target
            mx, my = (sh[0] + hand[0]) / 2, (sh[1] + hand[1]) / 2
            elbow = (mx + sgn * 0.045 * h, my + 0.02 * h)
        limb(c, [sh, elbow, hand], 0.056 * h, 0.034 * h)
        ellipse(c, hand[0], hand[1], 0.02 * h, 0.027 * h)
    return ys, r


def woman(c, cx, h, left_hand=None, right_hand=None, wind=0.55):
    yg = GROUND
    r = 0.068 * h
    ys = yg - 0.815 * h
    yh = yg - 0.50 * h
    hy = yg - h + r
    # shoulder-length hair, lifted a little by the breeze
    c.move_to(cx - 0.95 * r, hy - 0.1 * r)
    c.curve_to(cx - 1.05 * r, hy - 1.25 * r, cx + 0.9 * r, hy - 1.35 * r, cx + 1.05 * r, hy - 0.2 * r)
    c.curve_to(cx + 1.5 * r * wind, hy + 0.3 * r, cx + 2.1 * r * wind, hy + 0.9 * r, cx + 2.2 * r * wind, hy + 1.5 * r)
    c.curve_to(cx + 1.6 * r * wind, hy + 1.35 * r, cx + 1.2 * r, hy + 1.7 * r, cx + 0.7 * r, hy + 1.75 * r)
    c.line_to(cx - 0.8 * r, hy + 1.6 * r)
    c.curve_to(cx - 1.15 * r, hy + 1.0 * r, cx - 1.0 * r, hy + 0.4 * r, cx - 0.95 * r, hy - 0.1 * r)
    c.fill()
    head(c, cx, hy, r)
    torso(c, cx, ys, yh - 0.04 * h, 0.21 * h, 0.13 * h, 0.17 * h)
    # summer dress flaring to just below the knee, the hem lifted by the wind
    yk = yg - 0.24 * h
    c.move_to(cx - 0.075 * h, yh - 0.06 * h)
    c.line_to(cx + 0.075 * h, yh - 0.06 * h)
    c.curve_to(cx + 0.11 * h, yh + 0.05 * h, cx + 0.17 * h * wind, yk - 0.03 * h, cx + 0.2 * h * wind, yk - 0.01 * h)
    c.curve_to(cx + 0.1 * h, yk + 0.012 * h, cx - 0.04 * h, yk + 0.02 * h, cx - 0.15 * h, yk + 0.005 * h)
    c.curve_to(cx - 0.13 * h, yk - 0.06 * h, cx - 0.1 * h, yh + 0.04 * h, cx - 0.075 * h, yh - 0.06 * h)
    c.close_path()
    c.fill()
    for sgn in (-1, 1):
        knee = (cx + sgn * 0.04 * h, yk)
        ankle = (cx + sgn * 0.052 * h, yg - 0.035 * h)
        limb(c, [(cx + sgn * 0.035 * h, yk - 0.06 * h), knee, ankle], 0.058 * h, 0.04 * h)
        ellipse(c, ankle[0] + sgn * 0.01 * h, yg - 0.013 * h, 0.036 * h, 0.014 * h)
    for sgn, target in ((-1, left_hand), (1, right_hand)):
        sh = (cx + sgn * 0.088 * h, ys + 0.03 * h)
        if target is None:
            elbow = (sh[0] + sgn * 0.03 * h, sh[1] + 0.165 * h)
            hand = (elbow[0] + sgn * 0.012 * h, elbow[1] + 0.155 * h)
        else:
            hand = target
            mx, my = (sh[0] + hand[0]) / 2, (sh[1] + hand[1]) / 2
            elbow = (mx + sgn * 0.04 * h, my + 0.02 * h)
        limb(c, [sh, elbow, hand], 0.046 * h, 0.03 * h)
        ellipse(c, hand[0], hand[1], 0.021 * h, 0.026 * h)


def child(c, cx, h, left_hand, right_hand, yg=GROUND):
    """A child walking between the parents, holding both their hands."""
    r = 0.095 * h
    ys = yg - 0.76 * h
    yh = yg - 0.44 * h
    head(c, cx, yg - h + r, r)
    # pigtail
    ellipse(c, cx + 0.95 * r, yg - h + 0.9 * r, 0.32 * r, 0.62 * r, 0.6)
    torso(c, cx, ys, yh, 0.25 * h, 0.2 * h, 0.22 * h)
    c.move_to(cx - 0.11 * h, yh - 0.05 * h)
    c.line_to(cx + 0.11 * h, yh - 0.05 * h)
    c.line_to(cx + 0.17 * h, yg - 0.27 * h)
    c.curve_to(cx + 0.06 * h, yg - 0.25 * h, cx - 0.06 * h, yg - 0.25 * h, cx - 0.17 * h, yg - 0.27 * h)
    c.close_path()
    c.fill()
    for sgn, lift in ((-1, 0.0), (1, 0.035)):      # one foot a little off the sand: mid-step
        hip = (cx + sgn * 0.05 * h, yg - 0.3 * h)
        ankle = (cx + sgn * 0.085 * h, yg - 0.04 * h - lift * h)
        limb(c, [hip, ankle], 0.085 * h, 0.06 * h)
        ellipse(c, ankle[0] + sgn * 0.02 * h, ankle[1] + 0.022 * h, 0.05 * h, 0.022 * h)
    for sgn, hand in ((-1, left_hand), (1, right_hand)):
        sh = (cx + sgn * 0.1 * h, ys + 0.04 * h)
        mid = ((sh[0] + hand[0]) / 2 + sgn * 0.02 * h, (sh[1] + hand[1]) / 2 + 0.03 * h)
        limb(c, [sh, mid, hand], 0.075 * h, 0.055 * h)


def toddler_on_shoulders(c, cx, hf):
    """A small child sitting on the father's shoulders, arms up. hf: the father's height.

    The child's seat is just above the father's head and its thighs go out and down over his
    shoulders, so the father's head stays readable between them."""
    top = GROUND - hf                          # top of the father's head
    f_sh = GROUND - 0.815 * hf                 # father's shoulder line
    yh = top - 0.004 * hf                      # the child's seat
    ys = yh - 0.135 * hf                       # the child's shoulders
    r = 0.05 * hf
    head(c, cx + 0.006 * hf, ys - 0.065 * hf, r, 0.1)
    torso(c, cx, ys, yh + 0.012 * hf, 0.12 * hf, 0.1 * hf, 0.12 * hf)
    for sgn in (-1, 1):
        hip = (cx + sgn * 0.035 * hf, yh)
        knee = (cx + sgn * 0.112 * hf, f_sh - 0.012 * hf)
        ankle = (cx + sgn * 0.1 * hf, f_sh + 0.11 * hf)
        limb(c, [hip, knee, ankle], 0.056 * hf, 0.032 * hf)
        ellipse(c, ankle[0] + sgn * 0.004 * hf, ankle[1] + 0.012 * hf, 0.014 * hf, 0.022 * hf, sgn * 0.3)
        # arms raised in a V: the happiest pose a silhouette can have
        sh = (cx + sgn * 0.045 * hf, ys + 0.012 * hf)
        elbow = (cx + sgn * 0.1 * hf, ys - 0.06 * hf)
        hand = (cx + sgn * 0.125 * hf, ys - 0.135 * hf)
        limb(c, [sh, elbow, hand], 0.03 * hf, 0.021 * hf)
        ellipse(c, hand[0], hand[1], 0.014 * hf, 0.017 * hf)


def gull(c, x, y, s, flap=0.0):
    c.set_line_width(max(2.0, s * 0.13))
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(x - s, y - s * (0.15 + flap))
    c.curve_to(x - s * 0.6, y - s * (0.55 + flap), x - s * 0.2, y - s * 0.35, x, y)
    c.curve_to(x + s * 0.2, y - s * 0.35, x + s * 0.6, y - s * (0.55 - flap), x + s, y - s * (0.15 - flap))
    c.stroke()


def draw():
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surf)
    c.set_antialias(cairo.ANTIALIAS_BEST)
    sun_x, sun_y = 0.515 * W, HORIZON - 0.06 * H

    # sky: warm and bright at the horizon, deeper at the top
    g = cairo.LinearGradient(0, 0, 0, HORIZON)
    g.add_color_stop_rgb(0, 0.46, 0.42, 0.44)
    g.add_color_stop_rgb(0.55, 0.78, 0.66, 0.56)
    g.add_color_stop_rgb(1, 0.98, 0.86, 0.66)
    c.set_source(g)
    c.rectangle(0, 0, W, HORIZON + 2)
    c.fill()
    for rad, a in ((0.55 * H, 0.35), (0.25 * H, 0.45), (0.1 * H, 0.6)):
        rg = cairo.RadialGradient(sun_x, sun_y, 0, sun_x, sun_y, rad)
        rg.add_color_stop_rgba(0, 1, 0.97, 0.88, a)
        rg.add_color_stop_rgba(1, 1, 0.95, 0.85, 0)
        c.set_source(rg)
        c.rectangle(0, 0, W, HORIZON)
        c.fill()
    c.set_source_rgb(1, 0.99, 0.95)
    c.arc(sun_x, sun_y, 0.045 * H, 0, 2 * math.pi)
    c.fill()

    # a few long, soft clouds
    rnd = random.Random(7)
    for i in range(9):
        cx = rnd.uniform(0, W)
        cy = rnd.uniform(0.12, 0.42) * H
        rx, ry = rnd.uniform(160, 420), rnd.uniform(9, 22)
        c.set_source_rgba(0.42, 0.37, 0.4, rnd.uniform(0.18, 0.32))
        ellipse(c, cx, cy, rx, ry)

    # sea, with the sun's path on the water
    g = cairo.LinearGradient(0, HORIZON, 0, SHORE)
    g.add_color_stop_rgb(0, 0.62, 0.56, 0.54)
    g.add_color_stop_rgb(1, 0.44, 0.4, 0.4)
    c.set_source(g)
    c.rectangle(0, HORIZON, W, SHORE - HORIZON + 2)
    c.fill()
    for i in range(70):
        t = rnd.random()
        y = HORIZON + 4 + t * t * (SHORE - HORIZON - 8)
        half = (18 + 110 * t) * rnd.uniform(0.5, 1.4)
        x = sun_x + rnd.gauss(0, 20 + 90 * t)
        c.set_source_rgba(1, 0.95, 0.82, 0.5 + 0.4 * (1 - t))
        capsule(c, x - half, y, x + half, y, 2.5 + 5 * t)
    # foam line and wet sand
    g = cairo.LinearGradient(0, SHORE, 0, H)
    g.add_color_stop_rgb(0, 0.72, 0.64, 0.58)
    g.add_color_stop_rgb(0.25, 0.62, 0.56, 0.52)
    g.add_color_stop_rgb(1, 0.5, 0.45, 0.42)
    c.set_source(g)
    c.rectangle(0, SHORE, W, H - SHORE)
    c.fill()
    c.set_source_rgba(0.95, 0.9, 0.82, 0.75)
    c.move_to(0, SHORE)
    for x in range(0, W + 40, 40):
        c.line_to(x, SHORE + 7 * math.sin(x / 95.0) + 4 * math.sin(x / 31.0))
    c.line_to(W, SHORE + 16)
    for x in range(W, -40, -40):
        c.line_to(x, SHORE + 14 + 6 * math.sin(x / 80.0))
    c.close_path()
    c.fill()

    # the family, facing the sea and the viewer, in the middle of the picture (the side of the shade you see)
    ink = (0.07, 0.06, 0.06)
    fx, mx = 0.452 * W, 0.578 * W
    hf, hm, hc = 0.5 * H, 0.46 * H, 0.27 * H
    kx = (fx + mx) / 2 + 0.005 * W
    hand_f = (fx + 0.155 * hf, GROUND - 0.43 * hf)
    hand_m = (mx - 0.15 * hm, GROUND - 0.425 * hm)
    # reflection on the wet sand: the same figures, flipped and faint
    refl = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    rc = cairo.Context(refl)
    rc.set_source_rgb(*ink)
    figs = []
    for ctx in (rc, c):
        ctx.set_source_rgb(*ink)
        ys, r = man(ctx, fx, hf, left_hand=None, right_hand=hand_f)
        toddler_on_shoulders(ctx, fx, hf)
        woman(ctx, mx, hm, left_hand=hand_m, right_hand=None)
        child(ctx, kx, hc, left_hand=hand_f, right_hand=hand_m)
    c.save()
    c.translate(0, 2 * GROUND)
    c.scale(1, -1)
    c.set_source_surface(refl, 0, 0)
    c.paint_with_alpha(0.18)
    c.restore()
    # redraw the figures on top of their reflection
    c.set_source_rgb(*ink)
    man(c, fx, hf, left_hand=None, right_hand=hand_f)
    toddler_on_shoulders(c, fx, hf)
    woman(c, mx, hm, left_hand=hand_m, right_hand=None)
    child(c, kx, hc, left_hand=hand_f, right_hand=hand_m)

    # gulls
    c.set_source_rgb(0.2, 0.18, 0.18)
    for x, y, s, f in ((0.3, 0.2, 26, 0.1), (0.34, 0.25, 18, -0.1), (0.7, 0.16, 22, 0.05), (0.74, 0.22, 15, 0.12),
                       (0.12, 0.3, 14, 0.0), (0.9, 0.33, 17, -0.08)):
        gull(c, x * W, y * H, s, f)

    buf = np.ndarray((H, W, 4), dtype=np.uint8, buffer=surf.get_data())
    img = Image.fromarray(buf[:, :, [2, 1, 0]].copy())
    # a touch of softness and grain so it reads like a photograph through the wall, not like vector art
    img = img.filter(ImageFilter.GaussianBlur(1.2))
    arr = np.asarray(img).astype(np.int16)
    arr += np.random.default_rng(3).normal(0, 3.0, arr.shape[:2])[..., None].astype(np.int16)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


if __name__ == '__main__':
    draw().save(OUT)
    print(OUT)
