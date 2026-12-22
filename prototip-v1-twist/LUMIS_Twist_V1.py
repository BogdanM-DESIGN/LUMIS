"""
LUMIS Twist V1 - first physical prototype (table lamp, Monolit base)
====================================================================
Blender 4.2 LTS or newer. No add-ons. 1 Blender unit = 1 mm.

How to run: Scripting tab > Open > this file > Run Script.
Keep the folder "source_stl" next to this file (or set SOURCE_DIR below).

The script builds the parts, checks them, saves LUMIS_Twist_V1.blend and writes one STL per part,
already lying on the plate. If any check fails, nothing is exported.
Assembled lamp: stands on z = 0, axis = z, cable leaves at the back (+Y).
"""
import math
import os
import sys
import time

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

# ----------------------------------------------------------------------------------------------
# PARAMETERS (mm, degrees)
# ----------------------------------------------------------------------------------------------
SOURCE_DIR = ""              # empty = folder "source_stl" next to this script
OUTPUT_DIR = ""              # empty = folder of this script
RENDER = []                  # e.g. ["on", "off"] writes preview images (slow)

# Shade, visible part
SHADE_R = 54.0               # nominal outer radius
SHADE_Z0, SHADE_Z1 = 36.0, 208.0
SHADE_WALL = 0.82            # measured square to the wall: exactly two 0.42 mm lines
RIBS = 14
RIB_AMPLITUDE = 0.060        # part of the radius (V0: 0.034); deeper, so the ribs stay visible when lit
RIB_TWIST_DEG = 180.0
RIB_FADE_IN = (0.03, 0.10)   # ribs start at 3 % of the height, full after another 10 %
RIB_FADE_OUT = 0.06          # ribs fade over the last 6 % below the lip

# Finished top edge
LIP_H = 6.0                  # height of the plain band
LIP_WALL = 1.61              # exactly four lines
LIP_ROUND = 0.8              # rounding of the outer top edge
LIP_ROUND_IN = 0.5

# Hidden collar with three closed grooves (twist lock)
COLLAR_Z0 = 24.0             # V0: 26
COLLAR_R_IN = 50.7           # V0: 51.6
COLLAR_SHRINK = 0.0          # joint too tight: 0.10 (more gap); too loose: -0.10 (less gap)
COLLAR_CHAMFER = 0.5         # bottom edge: lead-in, and room for elephant's foot
GROOVE_R = 52.3              # bottom of the groove; 1.6 mm of wall stays behind it
GROOVE_HALF_W = 1.9          # half width of the entry
GROOVE_FLOOR = 26.9
GROOVE_ROOF = 29.85          # at the bottom of the groove; the roof climbs outward at 45 degrees
LOCK_DROP = 0.5              # the shade drops this much onto the pins at the end of the turn
TURN_DEG = 20.0
LOCKS = 3

# Base side of the joint (unchanged, from the imported base)
PIN_Z, PIN_D, PIN_TIP_R, BORE_R = 29.2, 3.0, 52.65, 54.25

# LED post (white, separate part) and diffuser
POST_R, POST_WALL, POST_Z1 = 18.0, 1.6, 188.0
STUB_CLEAR, STUB_H, STUB_WALL = 0.2, 12.0, 2.0
STRIP_LEN, STRIP_W, STRIP_T = 500.0, 8.0, 2.6
STRIP_Z0, STRIP_Z1 = 42.0, 182.0      # centre line of the strip, first and last LED turn
STRIP_BIAS_TOP, STRIP_BIAS_ENDS = 0.20, 0.15
STRIP_START_DEG = 100.0
GUIDE_H = 0.8                # small ridge on the post; the lower edge of the strip follows it
DIFF_R, DIFF_WALL, DIFF_CAP, DIFF_Z1 = 28.0, 0.82, 1.0, 192.0

# Bottom plate (black)
PLATE_T, PLATE_R = 4.0, 57.2            # V0: 56.05; there the screw heads broke through the edge
PLATE_CHAMFER = 0.3
LIP_RING = (48.725, 50.325, 7.0)          # centering lip: r in, r out, top
BOSS_W = 8.0
SCREW_R, SCREW_HOLE_R, SCREW_HEAD_R, SCREW_HEAD_DEPTH = 53.025, 1.7, 3.0, 2.4
SCREW_ANGLES = (60.0, 180.0, 300.0)
FELT_R, FELT_HOLE_R, FELT_DEPTH = 47.0, 5.2, 0.8
TRAY = (31.0, 46.0, 1.6, 18.0)        # weight tray: r in, r out, wall, top
CABLE_DEG, CABLE_W = 90.0, 4.6
TIE_POCKET = (35.5, 41.5, 9.6)        # r from, r to, width: a zip tie on the cable sits here

# Position of the imported parts
BASE_Z, RING_Z = 4.0, 35.4

# Limits for the checks
MIN_WALL = 0.80
MAX_OVERHANG_DEG = 46.0      # from vertical
MAX_BRIDGE = 12.0
BED, BRIM = 256.0, 5.0

SEG = 192
TAG = "lumis_v1"


# ----------------------------------------------------------------------------------------------
# MESH HELPERS
# ----------------------------------------------------------------------------------------------
def here():
    """Folder of this script, also when it runs from Blender's text editor."""
    for t in bpy.data.texts:
        if t.name.startswith("LUMIS_Twist_V1") and t.filepath:
            return os.path.dirname(bpy.path.abspath(t.filepath))
    f = globals().get("__file__", "")
    if f and os.path.isfile(f):
        return os.path.dirname(os.path.abspath(f))
    if bpy.data.filepath:
        return os.path.dirname(bpy.data.filepath)
    return os.getcwd()


def make_mesh(name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in np.asarray(verts, dtype=float).tolist()], [],
                   [tuple(f) for f in (faces.tolist() if isinstance(faces, np.ndarray) else faces)])
    me.validate()
    me.update()
    return me


def tube(name, outer, inner):
    """Closed wall between two (rows, columns, 3) grids that wrap around the axis."""
    nz, nt, _ = outer.shape
    off = nz * nt
    v = np.vstack([outer.reshape(-1, 3), inner.reshape(-1, 3)])
    i = np.arange(nz - 1)[:, None]
    j = np.arange(nt)[None, :]
    k = (j + 1) % nt
    a, b, c, d = (i * nt + j), (i * nt + k), ((i + 1) * nt + k), ((i + 1) * nt + j)
    q_out = np.stack([a, b, c, d], -1).reshape(-1, 4)
    q_in = np.stack([a, d, c, b], -1).reshape(-1, 4) + off
    j = np.arange(nt)
    k = (j + 1) % nt
    top = (nz - 1) * nt
    r_bot = np.stack([j, j + off, k + off, k], -1)
    r_top = np.stack([top + j, top + k, top + k + off, top + j + off], -1)
    return make_mesh(name, v, np.vstack([q_out, q_in, r_bot, r_top]))


def lathe(name, profile, seg=SEG):
    """Solid of revolution from a closed (r, z) outline with r > 0 (a ring)."""
    p = np.asarray(profile, dtype=float)
    area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    if area < 0:
        p = p[::-1]
    n = len(p)
    t = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    v = np.stack([np.outer(np.cos(t), p[:, 0]), np.outer(np.sin(t), p[:, 0]),
                  np.tile(p[:, 1], (seg, 1))], -1).reshape(-1, 3)
    f = [(i * n + a, ((i + 1) % seg) * n + a, ((i + 1) % seg) * n + (a + 1) % n, i * n + (a + 1) % n)
         for i in range(seg) for a in range(n)]
    return make_mesh(name, v, f)


def disc(name, profile, seg=SEG, center=(0.0, 0.0)):
    """Full solid: (r, z) points from the bottom edge to the top edge, closed with flat caps."""
    t = np.linspace(0, 2 * np.pi, seg, endpoint=False) + (0.0137 if center != (0.0, 0.0) else 0.0)
    v = [(center[0] + r * math.cos(a), center[1] + r * math.sin(a), z) for r, z in profile for a in t]
    f = [tuple(range(seg - 1, -1, -1)), tuple(range((len(profile) - 1) * seg, len(profile) * seg))]
    for k in range(len(profile) - 1):
        f += [(k * seg + i, k * seg + (i + 1) % seg, (k + 1) * seg + (i + 1) % seg, (k + 1) * seg + i) for i in range(seg)]
    return make_mesh(name, v, f)


def radial_box(name, r0, r1, width, z0, z1, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    w = width / 2
    v = [(x * c - y * s, x * s + y * c, z) for z in (z0, z1) for x, y in ((r0, -w), (r1, -w), (r1, w), (r0, w))]
    return make_mesh(name, v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])


def boolean(a, b, op):
    """Exact boolean of two meshes; returns a new mesh."""
    oa, ob = bpy.data.objects.new("tmp_a", a), bpy.data.objects.new("tmp_b", b)
    col = bpy.context.scene.collection
    col.objects.link(oa)
    col.objects.link(ob)
    m = oa.modifiers.new("b", "BOOLEAN")
    m.operation, m.solver, m.object = op, "EXACT", ob
    dg = bpy.context.evaluated_depsgraph_get()
    out = bpy.data.meshes.new_from_object(oa.evaluated_get(dg), preserve_all_data_layers=False, depsgraph=dg)
    bpy.data.objects.remove(oa)
    bpy.data.objects.remove(ob)
    bm = bmesh.new()
    bm.from_mesh(out)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(out)
    bm.free()
    return out


def combine(first, rest, op):
    for m in rest:
        first = boolean(first, m, op)
    return first


def triangles(me):
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    idx = np.empty(n * 3, dtype=np.int64)
    me.loop_triangles.foreach_get("vertices", idx)
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3), idx.reshape(-1, 3)


def write_stl(path, me):
    co, tri = triangles(me)
    p = co[tri].astype(np.float32)
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20)
    rec = np.zeros(len(tri), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, p
    with open(path, "wb") as fh:
        fh.write(b"LUMIS Twist V1, millimetres".ljust(80, b" "))
        fh.write(np.uint32(len(tri)).tobytes())
        fh.write(rec.tobytes())


def read_stl(path, name):
    with open(path, "rb") as fh:
        fh.seek(80)
        n = int(np.frombuffer(fh.read(4), "<u4")[0])
        rec = np.frombuffer(fh.read(), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")], count=n)
    v = rec["v"].reshape(-1, 3)
    uniq, inv = np.unique(np.round(v, 4), axis=0, return_inverse=True)
    f = inv.reshape(-1, 3)
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    return make_mesh(name, uniq, f)


def moved(me, dz=0.0, rot_deg=0.0, flip=False, dx=0.0, dy=0.0):
    out = me.copy()
    m = Matrix.Translation((dx, dy, dz)) @ Matrix.Rotation(math.radians(rot_deg), 4, "Z")
    if flip:
        m = m @ Matrix.Rotation(math.pi, 4, "X")
    out.transform(m)
    out.update()
    return out


def bounds(me):
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    return co.min(0), co.max(0)


def on_bed(me, flip=False):
    m = moved(me, flip=flip)
    return moved(m, dz=-float(bounds(m)[0][2]))


# ----------------------------------------------------------------------------------------------
# PARTS
# ----------------------------------------------------------------------------------------------
def smooth(x):
    t = np.clip(x, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def rib_envelope(h):
    top = 1.0 - LIP_H / (SHADE_Z1 - SHADE_Z0)
    return smooth((h - RIB_FADE_IN[0]) / RIB_FADE_IN[1]) * smooth((top - h) / RIB_FADE_OUT)


def shade_columns():
    """Column angles: ribs fall exactly on columns, plus pairs of columns 0.01 mm apart at the vertical groove edges."""
    n = RIBS * 52
    even = np.arange(n) * 360.0 / n
    mm = math.degrees(1 / SHADE_R)
    extra, edges = [], []
    for k in range(LOCKS):
        a = k * 360.0 / LOCKS
        edges += [a - GROOVE_HALF_W * mm, a + GROOVE_HALF_W * mm, a + TURN_DEG + GROOVE_HALF_W * mm]
        extra += [a + TURN_DEG + x * mm for x in (-1.4, -1.15, -0.9, 0.0, 0.9, 1.15, 1.4)]
    pairs = [e + s * 0.005 * mm for e in edges for s in (-1, 1)]
    special = np.array(extra + pairs) % 360.0
    gap = np.abs((even[:, None] - special[None, :] + 180) % 360 - 180).min(1)
    crest = np.arange(n) % 26 == 0
    return np.sort(np.concatenate([even[(gap > 0.08) | (crest & (gap > 0.004))], special]))


def groove_radius(deg, z):
    """Outer radius of the collar: closed grooves whose roof climbs outward at 45 degrees, so nothing hangs in the air."""
    mm = math.degrees(1 / SHADE_R)
    r = np.full(np.broadcast(deg, z).shape, SHADE_R)
    for k in range(LOCKS):
        d = (deg - k * 360.0 / LOCKS + 180.0) % 360.0 - 180.0
        entry = np.abs(d) < GROOVE_HALF_W * mm
        leg = (d > -GROOVE_HALF_W * mm) & (d < TURN_DEG + GROOVE_HALF_W * mm)
        x = np.abs(d - TURN_DEG) / mm
        roof = GROOVE_ROOF + LOCK_DROP * np.clip((1.4 - x) / 0.5, 0, 1)
        cut = np.clip(GROOVE_R + (z - roof), GROOVE_R, SHADE_R)
        r = np.where(entry | (leg & (z > GROOVE_FLOOR)), np.minimum(r, cut), r)
    return r


def build_shade(name, z_top=None):
    """One continuous wall: collar, ribs and lip. z_top cuts it flat (for the joint test piece)."""
    col = shade_columns()
    zc = np.concatenate([[COLLAR_Z0, COLLAR_Z0 + COLLAR_CHAMFER, GROOVE_FLOOR - 0.005, GROOVE_FLOOR + 0.005],
                         np.arange(GROOVE_ROOF - 0.15, GROOVE_ROOF + LOCK_DROP + 1.9, 0.1), [33.5, 34.75]])
    z_lip = SHADE_Z1 - LIP_H
    a = np.linspace(0, math.pi / 2, 7)
    zt = np.concatenate([[z_lip, z_lip + LIP_WALL - SHADE_WALL, SHADE_Z1 - LIP_ROUND],
                         SHADE_Z1 - LIP_ROUND + LIP_ROUND * np.sin(a[1:])])
    zb = np.linspace(SHADE_Z0, z_lip, 134)[:-1]
    z = np.unique(np.round(np.concatenate([zc, zb, zt]), 4))
    if z_top:
        z = np.concatenate([z[z < z_top - 0.05], [z_top]])
    Z, D = np.meshgrid(z, col, indexing="ij")
    h = (Z - SHADE_Z0) / (SHADE_Z1 - SHADE_Z0)
    body = Z >= SHADE_Z0
    phi = np.radians(D) * RIBS
    tri = 1 - 2 * np.arccos(np.clip(np.cos(phi), -1, 1)) / np.pi
    amp = SHADE_R * RIB_AMPLITUDE * np.where(body, rib_envelope(h), 0.0)
    r_out = SHADE_R + amp * (0.75 * tri + 0.25 * np.cos(phi))
    slope = amp * RIBS * (0.75 * 2 / np.pi + 0.25 * np.abs(np.sin(phi))) / r_out
    r_in = r_out - SHADE_WALL * np.sqrt(1 + slope ** 2)          # same thickness everywhere, square to the wall
    # collar
    g_out = groove_radius(D, Z)
    plain = SHADE_R - COLLAR_SHRINK * np.clip(SHADE_Z0 - Z, 0, 1)
    r_out = np.where(body, r_out, np.where(g_out >= SHADE_R - 1e-9, plain, np.minimum(g_out, plain)))
    r_out = np.minimum(r_out, np.maximum(SHADE_R - COLLAR_CHAMFER + (Z - COLLAR_Z0), 0))
    r_in = np.where(body, r_in, np.clip(SHADE_R - SHADE_WALL - (SHADE_Z0 - Z), COLLAR_R_IN, None))
    # lip: the wall thickens inward at 45 degrees, then two rounded edges
    lip = np.clip(Z - z_lip, 0, LIP_WALL - SHADE_WALL)
    r_in = r_in - lip
    t = np.clip(Z - (SHADE_Z1 - LIP_ROUND), 0, LIP_ROUND)
    r_out = r_out - (LIP_ROUND - np.sqrt(np.maximum(LIP_ROUND ** 2 - t ** 2, 0)))
    t = np.clip(Z - (SHADE_Z1 - LIP_ROUND_IN), 0, LIP_ROUND_IN)
    r_in = r_in + (LIP_ROUND_IN - np.sqrt(np.maximum(LIP_ROUND_IN ** 2 - t ** 2, 0)))
    # columns follow the ribs
    ang = np.radians(D) - np.where(body, math.radians(RIB_TWIST_DEG) * h, 0.0)
    g = lambda r: np.stack([r * np.cos(ang), r * np.sin(ang), Z], -1)
    return tube(name, g(r_out), g(r_in))


def strip_z(f):
    """Height of the strip's centre line; f = 0..1 along the strip. Turns are closer together near the top."""
    s = f + STRIP_BIAS_TOP / 2 * np.sin(np.pi * f) - STRIP_BIAS_ENDS / 2 * np.sin(2 * np.pi * f)
    return STRIP_Z0 + (STRIP_Z1 - STRIP_Z0) * s


def strip_turns():
    f = np.linspace(0, 1, 2001)
    dz = np.gradient(strip_z(f), f)
    return float(np.mean(np.sqrt(np.maximum(STRIP_LEN ** 2 - dz ** 2, 1)))) / (2 * math.pi * (POST_R + 0.5))


def build_post():
    turns = strip_turns()
    th = np.linspace(0, 360, 180, endpoint=False)
    z = np.concatenate([[PLATE_T, PLATE_T + 0.4], np.arange(PLATE_T + 1.5, POST_Z1 - 0.2, 0.5), [POST_Z1]])
    Z, D = np.meshgrid(z, th, indexing="ij")
    bump = np.zeros_like(Z)
    base_f = ((D - STRIP_START_DEG) % 360.0) / 360.0 / turns
    for n in range(int(turns) + 1):
        f = base_f + n / turns
        ok = f <= 1.0
        line = strip_z(np.clip(f, 0, 1)) - STRIP_W / 2 - 0.5
        bump = np.maximum(bump, np.where(ok, GUIDE_H - np.abs(Z - line), 0.0))
    r_out = POST_R + np.clip(bump, 0, GUIDE_H)
    r_out = np.where(Z < PLATE_T + 0.2, POST_R - 0.3, r_out)      # small bevel on the first layer
    a = np.radians(D)
    g = lambda r: np.stack([r * np.cos(a), r * np.sin(a), Z], -1)
    return tube("V1_white_post", g(r_out), g(np.full_like(Z, POST_R - POST_WALL)))


def build_diffuser():
    z0 = PLATE_T - 0.8
    r, w, c = DIFF_R, DIFF_WALL, 0.4
    # cap and wall in one outline: outside up, over the cap, inside down
    outer = disc("d_out", [(r, z0), (r, DIFF_Z1 - c), (r - c, DIFF_Z1)])
    inner = disc("d_in", [(r - w, z0 - 1), (r - w, DIFF_Z1 - DIFF_CAP)])
    notch = radial_box("d_notch", r - w - 3, r + 3, 7.0, z0 - 1, 10.0, CABLE_DEG)
    m = combine(outer, [inner, notch], "DIFFERENCE")
    m.name = "V1_white_diffuser"
    return m


def build_bottom():
    t, e = PLATE_T, 0.1
    plate = disc("plate", [(PLATE_R - PLATE_CHAMFER, 0), (PLATE_R, PLATE_CHAMFER), (PLATE_R, t)])
    ring = lambda n, a, b, z1: lathe(n, [(a, t - e), (b, t - e), (b, z1), (a, z1)])
    lip = ring("lip", *LIP_RING)
    lip = combine(lip, [radial_box("lc", LIP_RING[0] - 4, LIP_RING[1] + 4, BOSS_W + 2, t - 1, LIP_RING[2] + 1, a)
                        for a in SCREW_ANGLES], "DIFFERENCE")
    r_stub = POST_R - POST_WALL - STUB_CLEAR
    stub = lathe("stub", [(r_stub - STUB_WALL, t - e), (r_stub, t - e), (r_stub, t + STUB_H - 1),
                          (r_stub - 1, t + STUB_H), (r_stub - STUB_WALL, t + STUB_H)])
    a, b, w, top = TRAY
    tray = [ring("t1", a, a + w, top), ring("t2", b - w, b, top)]
    block = radial_box("block", a + 0.5, b - 0.5, TIE_POCKET[2] + 4, t - e, top, CABLE_DEG)
    solid = combine(plate, [lip, stub, *tray, block], "UNION")
    cuts = [radial_box("channel", a - 2, b + 1, CABLE_W, t, top + 1, CABLE_DEG),
            radial_box("exit", b - 2, PLATE_R + 3, CABLE_W, -1, top + 1, CABLE_DEG),
            radial_box("pocket", TIE_POCKET[0], TIE_POCKET[1], TIE_POCKET[2], t, top + 1, CABLE_DEG),
            lathe("groove", [(DIFF_R - DIFF_WALL - 0.2, t - 1), (DIFF_R + 0.2, t - 1),
                             (DIFF_R + 0.2, t + 0.4), (DIFF_R - DIFF_WALL - 0.2, t + 0.4)])]
    for ang in SCREW_ANGLES:
        c = (SCREW_R * math.cos(math.radians(ang)), SCREW_R * math.sin(math.radians(ang)))
        cuts += [disc("hole", [(SCREW_HOLE_R, -1), (SCREW_HOLE_R, t + 2)], 32, c),
                 disc("head", [(SCREW_HEAD_R, -1), (SCREW_HEAD_R, SCREW_HEAD_DEPTH)], 48, c)]
    for k in range(4):
        q = math.radians(45 + 90 * k)
        cuts.append(disc("felt", [(FELT_HOLE_R, -1), (FELT_HOLE_R, FELT_DEPTH)], 64,
                         (FELT_R * math.cos(q), FELT_R * math.sin(q))))
    m = combine(solid, cuts, "DIFFERENCE")
    m.name = "V1_black_bottom"
    return m


def build_strip():
    """LED strip as an envelope (for collisions) and its LEDs (for the picture)."""
    turns = strip_turns()
    f = np.linspace(0, 1, 400)
    a = np.radians(STRIP_START_DEG) + f * turns * 2 * np.pi
    zc = strip_z(f)
    r0, r1 = POST_R + 0.05, POST_R + STRIP_T
    pts = [(r, z) for r, z in ((r0, -4), (r1, -4), (r1, 4), (r0, 4))]
    v = np.stack([np.stack([r * np.cos(a), r * np.sin(a), zc + dz], -1) for r, dz in pts], 1).reshape(-1, 3)
    n = len(f)
    faces = [(i * 4 + k, (i + 1) * 4 + k, (i + 1) * 4 + (k + 1) % 4, i * 4 + (k + 1) % 4) for i in range(n - 1) for k in range(4)]
    faces += [(0, 1, 2, 3), ((n - 1) * 4 + 3, (n - 1) * 4 + 2, (n - 1) * 4 + 1, (n - 1) * 4)]
    strip = make_mesh("led_strip", v, faces)
    lv, lf = [], []
    for i in range(30):
        g = (i + 0.5) / 30
        q = math.radians(STRIP_START_DEG) + g * turns * 2 * math.pi
        z = float(strip_z(np.array(g)))
        c, s, r = math.cos(q), math.sin(q), POST_R + STRIP_T + 0.05
        for u, w in ((-1.4, -1.75), (1.4, -1.75), (1.4, 1.75), (-1.4, 1.75)):
            lv.append((r * c - u * s, r * s + u * c, z + w))
        lf.append(tuple(range(4 * i, 4 * i + 4)))
    return strip, make_mesh("led_chips", lv, lf)


# ----------------------------------------------------------------------------------------------
# CHECKS
# ----------------------------------------------------------------------------------------------
class Report:
    def __init__(self):
        self.ok = True
        self.lines = []

    def add(self, part, check, good, info):
        self.ok &= bool(good)
        self.lines.append(f"{'PASS' if good else 'FAIL'}  {part:24s} {check:22s} {info}")
        print(self.lines[-1])


def overhang_report(bm):
    """Steep faces off the plate, grouped. Returns the largest distance a line must cross in the air.
    Only edges with a wall going DOWN from them count as support, so a long slot open on both sides is not missed."""
    zmin = min(v.co.z for v in bm.verts)
    lim = -math.sin(math.radians(MAX_OVERHANG_DEG))
    bad = {f for f in bm.faces if f.normal.z < lim and f.calc_center_median().z > zmin + 0.3 and f.calc_area() > 1e-6}
    worst, where, area = 0.0, None, 0.0
    seen = set()
    for f0 in bad:
        if f0 in seen:
            continue
        comp, todo = [], [f0]
        seen.add(f0)
        while todo:
            f = todo.pop()
            comp.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g in bad and g not in seen:
                        seen.add(g)
                        todo.append(g)
        a = sum(f.calc_area() for f in comp)
        sup, pts = [], []
        for f in comp:
            pts += [v.co.copy() for v in f.verts]
            for e in f.edges:
                o = [g for g in e.link_faces if g not in bad]
                if o:
                    m = (e.verts[0].co + e.verts[1].co) / 2
                    if min(v.co.z for v in o[0].verts) < min(e.verts[0].co.z, e.verts[1].co.z) - 1e-3:
                        n = max(1, int(e.calc_length() / 0.5))
                        sup += [e.verts[0].co.lerp(e.verts[1].co, i / n) for i in range(n + 1)] + [m]
        if a < 0.5:
            continue
        area += a
        if sup:
            kd = KDTree(len(sup))
            for i, p in enumerate(sup):
                kd.insert(p, i)
            kd.balance()
            pts += [f.calc_center_median() for f in comp]
            # large flat faces: sample the inside too
            for f in comp:
                if len(f.verts) > 8:
                    c = f.calc_center_median()
                    pts += [c.lerp(v.co, t) for v in f.verts for t in (0.25, 0.5, 0.75)]
            span = 2 * max(kd.find(p)[2] for p in pts)
        else:
            span = 999.0
        if span > worst:
            worst, where = span, comp[0].calc_center_median().copy()
    return worst, where, area


def wall_thickness(me, samples=30000):
    """Thinnest place between two faces that look away from each other. Upright and leaning walls are measured
    inside the layer (horizontally), because that is the width the slicer has to fill with lines."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.faces.ensure_lookup_table()
    tree = BVHTree.FromBMesh(bm)
    big = [f for f in bm.faces if f.calc_area() > 0.02]
    step = max(1, len(big) // samples)
    best, at = 1e9, None
    for f in big[::step]:
        c, n = f.calc_center_median(), f.normal
        n = Vector((n.x, n.y, 0)).normalized() if abs(n.z) < 0.75 else Vector((0, 0, math.copysign(1, n.z)))
        hit, hn, _, d = tree.ray_cast(c - n * 1e-3, -n)
        if hit is not None and hn.dot(n) < -0.85 and d + 1e-3 < best:
            best, at = d + 1e-3, c.copy()
    bm.free()
    return best, at


def check_part(rep, me, size, wall=True, small_overhang_ok=0.0):
    n = me.name
    bm = bmesh.new()
    bm.from_mesh(me)
    open_edges = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    flipped = sum(1 for e in bm.edges if len(e.link_faces) == 2 and not e.is_contiguous)
    vol = bm.calc_volume(signed=True)
    rep.add(n, "watertight", open_edges == 0, f"{len(bm.faces)} faces, {open_edges} open edges")
    rep.add(n, "normals", flipped == 0 and vol > 0, f"volume {vol / 1000:.1f} cm3")
    todo, bodies = set(bm.verts), 0
    while todo:
        stack = [todo.pop()]
        bodies += 1
        while stack:
            for e in stack.pop().link_edges:
                for v in e.verts:
                    if v in todo:
                        todo.discard(v)
                        stack.append(v)
    rep.add(n, "single body", bodies == 1, f"{bodies}")
    lo, hi = bounds(me)
    d = hi - lo
    rep.add(n, "size", all(abs(a - b) < 0.15 for a, b in zip(d, size)), "%.2f x %.2f x %.2f mm" % tuple(d))
    rep.add(n, "fits P2S with brim", d[0] + 2 * BRIM < BED and d[1] + 2 * BRIM < BED and d[2] < BED, f"height {d[2]:.1f} mm")
    if wall:
        t, at = wall_thickness(me)
        rep.add(n, "minimum wall", t >= MIN_WALL - 0.005, "%.2f mm at (%.0f, %.0f, %.0f)" % (t, *at))
    span, at, area = overhang_report(bm)
    info = "none" if at is None else "longest line in the air %.1f mm at (%.0f, %.0f, %.1f), %.0f mm2" % (span, *at, area)
    rep.add(n, "overhangs", span <= MAX_BRIDGE, info)
    bm.free()


def overlap_volume(a, b):
    m = boolean(a.copy(), b.copy(), "INTERSECT")
    bm = bmesh.new()
    bm.from_mesh(m)
    v = abs(bm.calc_volume()) if bm.faces else 0.0
    bm.free()
    return v


# ----------------------------------------------------------------------------------------------
# SCENE
# ----------------------------------------------------------------------------------------------
def clean_scene():
    for o in list(bpy.data.objects):
        if o.get(TAG) or o.name in {"Cube", "Light", "Camera"}:
            bpy.data.objects.remove(o)
    for c in list(bpy.data.collections):
        if c.get(TAG):
            bpy.data.collections.remove(c)
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    s.unit_settings.scale_length = 0.001
    s.unit_settings.length_unit = "MILLIMETERS"


def collection(name):
    c = bpy.data.collections.new(name)
    c[TAG] = True
    bpy.context.scene.collection.children.link(c)
    return c


def add(col, name, data, loc=(0, 0, 0), mat=None):
    o = bpy.data.objects.new(name, data)
    o[TAG] = True
    o.location = loc
    col.objects.link(o)
    if mat and hasattr(data, "materials"):
        data.materials.clear()
        data.materials.append(mat)
    return o


def principled(name, color, rough):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    m.diffuse_color = (*color, 1)
    return m


def thin_white(name, translucent):
    """White PLA that lets light through: part of the light scatters back, part comes out the other side."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, mix = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeMixShader")
    d, t = nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeBsdfTranslucent")
    d.inputs["Color"].default_value = (0.86, 0.85, 0.82, 1)
    t.inputs["Color"].default_value = (0.95, 0.90, 0.82, 1)
    mix.inputs[0].default_value = translucent
    nt.links.new(d.outputs[0], mix.inputs[1])
    nt.links.new(t.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    m.diffuse_color = (0.9, 0.89, 0.86, 1)
    return m


def emitter(name, strength):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    e, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    e.inputs["Color"].default_value = (1.0, 0.66, 0.36, 1)      # about 2700-3000 K
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs[0], out.inputs[0])
    return m


def light_switch(on):
    """LED on: evening. LED off: daylight."""
    for n in bpy.data.materials["LUMIS LED"].node_tree.nodes:
        if n.type == "EMISSION":
            n.inputs["Strength"].default_value = 1300.0 if on else 0.0
    w = bpy.context.scene.world
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.35, 0.45, 0.70, 1) if on else (0.90, 0.94, 1.0, 1)
    bg.inputs[1].default_value = 0.05 if on else 1.1
    key = bpy.data.objects["LUMIS window"]
    key.data.energy = 8.0e4 if on else 9.0e6
    bpy.context.scene.view_settings.exposure = 0.0


def studio():
    col = collection("3 Studio (camera, table, light)")
    s = bpy.context.scene
    wall = principled("LUMIS wall", (0.42, 0.39, 0.34), 0.9)
    wood = principled("LUMIS table", (0.20, 0.12, 0.07), 0.5)
    add(col, "Table", make_mesh("table", [(-900, -700, -1.5), (900, -700, -1.5), (900, 260, -1.5), (-900, 260, -1.5)], [(0, 1, 2, 3)]), mat=wood)
    add(col, "Wall", make_mesh("wall", [(-900, 260, -400), (900, 260, -400), (900, 260, 1200), (-900, 260, 1200)], [(3, 2, 1, 0)]), mat=wall)
    l = bpy.data.lights.new("LUMIS window", "AREA")
    l.size, l.color = 500, (0.92, 0.96, 1.0)
    o = add(col, "LUMIS window", l, (-700, -500, 650))
    o.rotation_euler = (Vector((0, 0, 110)) - Vector(o.location)).to_track_quat("-Z", "Y").to_euler()
    c = bpy.data.cameras.new("LUMIS camera")
    c.lens, c.clip_end = 70, 10000
    cam = add(col, "LUMIS camera", c, (150, -640, 215))
    cam.rotation_euler = (Vector((0, 0, 108)) - Vector(cam.location)).to_track_quat("-Z", "Y").to_euler()
    s.camera = cam
    s.world = s.world or bpy.data.worlds.new("World")
    s.world.use_nodes = True
    if not any(n.type == "BACKGROUND" for n in s.world.node_tree.nodes):
        nt = s.world.node_tree
        nt.links.new(nt.nodes.new("ShaderNodeBackground").outputs[0], nt.nodes.new("ShaderNodeOutputWorld").inputs[0])
    s.render.engine = "CYCLES"
    s.render.resolution_x, s.render.resolution_y = 1000, 1250
    s.cycles.samples = 256
    s.cycles.use_denoising = True
    s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.transmission_bounces = 24, 24, 24
    s.cycles.sample_clamp_indirect = 0


# ----------------------------------------------------------------------------------------------
# MAIN
# ----------------------------------------------------------------------------------------------
def main():
    t0 = time.time()
    folder = OUTPUT_DIR or here()
    src = SOURCE_DIR or os.path.join(folder, "source_stl")
    clean_scene()

    print("\nLUMIS Twist V1: building parts")
    shade = build_shade("V1_white_shade")
    collar = build_shade("V1_test_white_collar", z_top=41.0)
    post, diffuser, bottom = build_post(), build_diffuser(), build_bottom()
    base = moved(read_stl(os.path.join(src, "2-negru-soclu-monolit.stl"), "base_in"), dz=BASE_Z)
    ring = moved(read_stl(os.path.join(src, "5-alb-inel.stl"), "ring_in"), dz=RING_Z)
    socket = boolean(base.copy(), disc("cut", [(90, 21), (90, 60)]), "INTERSECT")
    socket.name = "V1_test_black_socket"
    strip, chips = build_strip()
    for m, n in ((shade, "shade"), (collar, "collar"), (post, "post"), (diffuser, "diffuser"), (bottom, "bottom"), (base, "base"),
                 (ring, "ring"), (socket, "socket"), (strip, "led strip"), (chips, "led chips")):
        m.name = "Lamp " + n

    # parts as they lie on the plate: mesh, expected size
    r2 = 2 * SHADE_R * (1 + RIB_AMPLITUDE)
    parts = {
        "V1_white_shade": (on_bed(shade), (r2, r2, SHADE_Z1 - COLLAR_Z0)),
        "V1_white_diffuser": (on_bed(diffuser, flip=True), (2 * DIFF_R, 2 * DIFF_R, DIFF_Z1 - PLATE_T + 0.8)),
        "V1_white_post": (on_bed(post), (2 * (POST_R + GUIDE_H),) * 2 + (POST_Z1 - PLATE_T,)),
        "V1_white_ring": (on_bed(ring), (114.6, 114.6, 3.7)),
        "V1_black_base": (on_bed(base), (128, 128, 32)),
        "V1_black_bottom": (on_bed(bottom), (2 * PLATE_R, 2 * PLATE_R, TRAY[3])),
        "V1_test_white_collar": (on_bed(collar), (2 * (SHADE_R + max(0, -COLLAR_SHRINK)),) * 2 + (17,)),
        "V1_test_black_socket": (on_bed(socket), (128, 128, 15)),
    }
    rep = Report()
    print("\nChecks, part by part")
    for name, (me, size) in parts.items():
        me.name = name
        check_part(rep, me, size, wall=name not in {"V1_black_base", "V1_white_ring", "V1_test_black_socket"})

    print("\nChecks, assembled lamp")
    pairs = [("shade / base, locked", collar, base), ("shade / ring", collar, ring), ("ring / base", ring, base),
             ("bottom / base", moved(bottom, dz=-0.02), base), ("post / bottom", moved(post, dz=0.02), bottom),
             ("diffuser / bottom", diffuser, bottom),  # 0.02 mm apart: faces that only touch are not a collision
            
             ("LED strip / diffuser", strip, diffuser), ("diffuser / base", diffuser, base),
             ("shade / base, turning", moved(collar, dz=LOCK_DROP + 0.05, rot_deg=TURN_DEG / 2), base),
             ("shade / base, going in", moved(collar, dz=LOCK_DROP + 0.05, rot_deg=TURN_DEG), base),
             ("shade / base, 5 mm up", moved(collar, dz=5.0, rot_deg=TURN_DEG), base)]
    for label, a, b in pairs:
        v = overlap_volume(a, b)
        rep.add("assembly", label[:22], v < 1.0, f"{label}: overlap {v:.2f} mm3")
    v = overlap_volume(moved(collar, dz=1.5), base)
    rep.add("assembly", "lock holds when lifted", v > 0.5, f"lifted 1.5 mm without turning: blocked by the pins ({v:.1f} mm3)")

    white = thin_white("LUMIS white PLA (thin)", 0.62)
    solid = principled("LUMIS white PLA", (0.86, 0.85, 0.82), 0.55)
    black = principled("LUMIS black PLA", (0.022, 0.022, 0.024), 0.5)
    led = emitter("LUMIS LED", 0.0)

    c1 = collection("1 Assembled lamp")
    for me, mat in ((shade, white), (diffuser, white), (post, solid), (ring, white), (base, black), (bottom, black), (strip, solid), (chips, led)):
        o = add(c1, me.name, me, mat=mat)
        if me in (shade, diffuser, post):
            for p in me.polygons:
                p.use_smooth = False

    c2 = collection("2 Print plates P2S")
    plates = [("Plate 1 test WHITE", [("V1_test_white_collar", 0, 0)]), ("Plate 2 test BLACK", [("V1_test_black_socket", 0, 0)]),
              ("Plate 3 shade WHITE", [("V1_white_shade", 0, 0)]),
              ("Plate 4 inside WHITE", [("V1_white_ring", -55, 55), ("V1_white_diffuser", 65, -20), ("V1_white_post", -30, -75)]),
              ("Plate 5 BLACK", [("V1_black_base", -55, -55), ("V1_black_bottom", 62, 62)])]
    for i, (label, items) in enumerate(plates):
        x0 = 700 + i * 300
        q = BED / 2
        add(c2, label, make_mesh(label, [(x0 - q, -q, -0.2), (x0 + q, -q, -0.2), (x0 + q, q, -0.2), (x0 - q, q, -0.2)], [(0, 1, 2, 3)]),
            mat=principled("LUMIS plate", (0.25, 0.25, 0.25), 0.8))
        for n, dx, dy in items:
            add(c2, n, parts[n][0], (x0 + dx, dy, 0), black if "black" in n else white if n != "V1_white_post" else solid)
        txt = bpy.data.curves.new(label, "FONT")
        txt.body, txt.size = label, 16
        add(c2, label + " label", txt, (x0 - q, -q - 24, 0))
    studio()
    light_switch(True)
    if not any(t.name.startswith("LUMIS_Twist_V1") for t in bpy.data.texts) and os.path.isfile(globals().get("__file__", "")):
        bpy.data.texts.load(os.path.abspath(__file__))              # the script travels inside the .blend too
    for scr in bpy.data.screens:                                    # open the file looking at the lamp
        for area in scr.areas:
            if area.type == "VIEW_3D":
                sp = area.spaces.active
                sp.clip_end, sp.shading.type = 10000, "MATERIAL"
                if sp.region_3d:
                    sp.region_3d.view_perspective = "CAMERA"

    turns = strip_turns()
    f = np.array([0, .25, .5, .75, 1.0])
    print("\nLED strip: %.2f turns, centre line at z = %s mm" % (turns, ", ".join("%.0f" % v for v in strip_z(f))))
    print("\n%s: %d checks, %.0f s" % ("ALL PASS" if rep.ok else "SOMETHING FAILED, NOTHING EXPORTED", len(rep.lines), time.time() - t0))
    if not rep.ok:
        return False
    for name, (me, _) in parts.items():
        write_stl(os.path.join(folder, name + ".stl"), me)
    with open(os.path.join(folder, "V1_checks.txt"), "w", encoding="utf-8") as fh:
        fh.write("LUMIS Twist V1, checked in Blender %s\n" % bpy.app.version_string + "\n".join(rep.lines) + "\n")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "LUMIS_Twist_V1.blend"), compress=True)
    for state in RENDER:
        light_switch(state == "on")
        bpy.context.scene.render.filepath = os.path.join(folder, f"V1_preview_{state}.png")
        bpy.ops.render.render(write_still=True)
    print("Saved in", folder)
    return True


if __name__ == "__main__":
    main()
