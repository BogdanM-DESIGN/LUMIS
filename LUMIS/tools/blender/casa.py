"""LUMIS "house at dusk": one continuous house, baked in Blender for the website.

Every room is built here (metres, real scale), then for each room Cycles bakes:
  dusk   - albedo x (direct + indirect) light from the blue-hour sky only
  lamp   - albedo x light from that room's LUMIS lamp only (indirect only for the hero room,
           whose direct light and shadows are drawn live in the browser)
  albedo - only for the hero room, for the live light
The browser adds dusk + lamp x intensity x colour temperature in linear space.

The lamps themselves come from the CAD code (lampa/lustra.py, lampa/geom.py) and are exported
separately, unbaked, so the site can switch them on.

    python tools/blender/casa.py build --rooms hero --size 2048 --samples 256
    python tools/blender/casa.py poster --rooms hero
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scena as S  # noqa: E402  helpers: materials, boxes, lathe, CAD lamps

ROOT = S.ROOT
OUT = os.path.join(ROOT, 'tools', 'blender', 'out', 'casa')
WEB = os.path.join(ROOT, 'scene')
SCENES = os.path.join(ROOT, 'data', 'scenes.json')
MM = 0.001


def srgb(hexs):
    h = hexs.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


# ----------------------------------------------------------------------------- collections

def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


def put(ob, c):
    for u in list(ob.users_collection):
        u.objects.unlink(ob)
    c.objects.link(ob)
    return ob


class Room:
    """Collects what is created while it is active."""
    def __init__(self, rid):
        self.id = rid
        self.c = coll(f'room-{rid}')
        self.lamps = coll(f'lamps-{rid}')
        self.lights = []

    def __enter__(self):
        self.before = set(bpy.data.objects)
        return self

    def __exit__(self, *a):
        for ob in set(bpy.data.objects) - self.before:
            if ob.get('lamp'):
                put(ob, self.lamps)
            elif ob.type == 'LIGHT':
                self.lights.append(ob)
                put(ob, self.lamps)
            else:
                put(ob, self.c)


# ----------------------------------------------------------------------------- world

def dusk_world(strength=1.0):
    """Blue hour: ink-blue zenith, a faint warm band at the horizon."""
    w = bpy.data.worlds.get('amurg') or bpy.data.worlds.new('amurg')
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange')          # world 'Generated' is a direction, z in -1..1
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = -1.0, 1.0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.47, (0.012, 0.012, 0.016, 1)        # ground, dark
    el[1].position, el[1].color = 0.5, (0.16, 0.10, 0.12, 1)            # last warmth at the horizon
    e = el.new(0.54); e.color = (0.07, 0.075, 0.19, 1)
    e = el.new(0.7); e.color = (0.022, 0.038, 0.13, 1)                  # ink blue
    e = el.new(1.0); e.color = (0.008, 0.014, 0.05, 1)
    # Generated z of the world sphere runs 0..1 from nadir to zenith
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
    # what the camera sees through the windows is deeper than the light the sky gives the room
    lp = nt.nodes.new('ShaderNodeLightPath')
    seen = nt.nodes.new('ShaderNodeMix'); seen.data_type = 'RGBA'; seen.blend_type = 'MULTIPLY'
    seen.inputs['B'].default_value = (0.42, 0.5, 0.78, 1)
    nt.links.new(lp.outputs['Is Camera Ray'], seen.inputs['Factor'])
    nt.links.new(ramp.outputs['Color'], seen.inputs['A'])
    nt.links.new(seen.outputs['Result'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength
    nt.links.new(bg.outputs[0], out.inputs['Surface'])
    bpy.context.scene.world = w
    return bg


def black_world():
    w = bpy.data.worlds.get('negru') or bpy.data.worlds.new('negru')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0
    bpy.context.scene.world = w


# ----------------------------------------------------------------------------- pieces

def tag_lamp(ob, rid, part):
    ob['lamp'] = rid
    ob['part'] = part
    return ob


def ceiling_rose(x, y, H, r, mat):
    return S.cyl('rozeta', r, 0.025, (x, y, H - 0.0125), mat, verts=96, bevel=0.004)


def lumis_pendant(rid, kind, x, y, z_bottom, H, shade_col, brass, cord, size='m', with_light=True, watts=40, bulb=True):
    """A LUMIS Sfera from the CAD file, hung from the ceiling. Returns (shade, light)."""
    m = S.lustra.sphere_shade(kind, nth=300, nz=110, size=size)
    shade = S.tri(f'{rid}-abajur', m, S.pla(f'{rid}-pla', shade_col, lit=True), loc=(x, y, z_bottom))
    shade.rotation_euler[2] = 0.6
    tag_lamp(shade, rid, 'shade')
    h = m.bounds[1][2] * MM
    C = S.lustra.P['collar']
    col = S.tri(f'{rid}-inel', S.lustra.collar(size), brass, loc=(x, y, z_bottom + h - C['lip_height'] * MM))
    tag_lamp(col, rid, 'collar')
    top = z_bottom + h + C['thickness'] * MM
    holder = S.cyl(f'{rid}-dulie', 0.021, 0.05, (x, y, top + 0.025), cord, verts=48, bevel=0.003)
    tag_lamp(holder, rid, 'holder')
    L = H - (top + 0.05)
    cable = S.cyl(f'{rid}-cablu', 0.0032, L, (x, y, top + 0.05 + L / 2), cord, verts=12)
    tag_lamp(cable, rid, 'cord')
    light = None
    if with_light:
        cz = z_bottom + h * 0.55
        bpy.ops.object.light_add(type='POINT', location=(x, y, cz))
        light = bpy.context.active_object
        light.name = f'{rid}-bec'
        light.data.energy = watts
        light.data.shadow_soft_size = 0.03
        light.data.color = S.kelvin(2700)
        if bulb:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.028, location=(x, y, z_bottom + h * 0.48), segments=32, ring_count=16)
            b = bpy.context.active_object
            b.name = f'{rid}-glob'
            b.data.materials.append(S.principled('opal', (0.9, 0.88, 0.84), rough=0.3))
            tag_lamp(b, rid, 'bulb')
    return shade, light, (x, y, z_bottom + h * 0.55), top


def pull_cord(rid, x, y, H, z_end, cord, knob):
    """A ceiling pull switch: brass rose, thin cord, turned wooden knob."""
    S.cyl(f'{rid}-intrerupator', 0.03, 0.02, (x, y, H - 0.01), knob, verts=48, bevel=0.003)
    L = H - 0.02 - z_end
    c = S.cyl(f'{rid}-snur', 0.0014, L, (x, y, z_end + L / 2), cord, verts=8)
    tag_lamp(c, rid, 'pullcord')
    k = S.lathe(f'{rid}-buton', [(0, 0), (0.008, 0.002), (0.012, 0.012), (0.011, 0.03), (0.006, 0.045), (0.003, 0.05), (0, 0.05)],
                knob, n=48, loc=(x, y, z_end - 0.05))
    tag_lamp(k, rid, 'pullknob')


def walnut():
    return S.wood('nuc', (0.20, 0.11, 0.06), (0.09, 0.045, 0.025), scale=5, rough=0.42)


def oak_floor(dark=True):
    if dark:
        return S.wood('parchet-inchis', (0.36, 0.22, 0.13), (0.2, 0.12, 0.07), scale=5, planks=True, rough=0.38)
    return S.wood('parchet', (0.50, 0.36, 0.24), (0.33, 0.22, 0.14), scale=5, planks=True, rough=0.45)


def armchair(x, y, rot, fab, legs):
    """A low lounge chair: deep seat, rounded back, slim dark legs."""
    import mathutils
    parts = []
    parts.append(S.box('fotoliu-sezut', (0.78, 0.74, 0.16), (0, 0, 0.36), fab, bevel=0.06, segs=6))
    parts.append(S.box('fotoliu-perna', (0.66, 0.6, 0.12), (0, -0.04, 0.47), fab, bevel=0.055, segs=6))
    parts.append(S.box('fotoliu-spatar', (0.78, 0.16, 0.5), (0, 0.3, 0.62), fab, bevel=0.07, segs=6, rot=(math.radians(-10), 0, 0)))
    for sx in (-1, 1):
        parts.append(S.box('fotoliu-brat', (0.13, 0.66, 0.22), (sx * 0.33, 0.02, 0.53), fab, bevel=0.06, segs=6))
        for sy in (-1, 1):
            parts.append(S.cyl('fotoliu-picior', 0.016, 0.3, (sx * 0.3, sy * 0.28, 0.14), legs, verts=16, rot=(sy * 0.12, -sx * 0.12, 0)))
    M = mathutils.Matrix.Translation((x, y, 0)) @ mathutils.Matrix.Rotation(rot, 4, 'Z')
    for p in parts:
        p.matrix_world = M @ p.matrix_world


def books(x, y, z, n, rng, rot=0.0, cols=None):
    cols = cols or [(0.45, 0.12, 0.08), (0.75, 0.68, 0.55), (0.12, 0.18, 0.14), (0.62, 0.42, 0.18), (0.2, 0.2, 0.22)]
    zz = z
    for i in range(n):
        w, d, t = rng.uniform(0.17, 0.25), rng.uniform(0.12, 0.17), rng.uniform(0.018, 0.035)
        S.box('carte', (w, d, t), (x + rng.uniform(-0.01, 0.01), y + rng.uniform(-0.01, 0.01), zz + t / 2),
              S.principled('carte', cols[i % len(cols)], rough=0.75), bevel=0.002, rot=(0, 0, rot + rng.uniform(-0.15, 0.15)))
        zz += t


def window_wall_x(x, y0, y1, z0, z1, H, yA, yB, wallm, frame, thick=0.16, outward=-1):
    """A wall in the plane x = x, from y = yA to yB, with one window y0..y1, z0..z1."""
    xc = x + outward * thick / 2
    S.box('perete', (thick, y0 - yA, H), (xc, (yA + y0) / 2, H / 2), wallm)
    S.box('perete', (thick, yB - y1, H), (xc, (y1 + yB) / 2, H / 2), wallm)
    S.box('perete', (thick, y1 - y0, z0), (xc, (y0 + y1) / 2, z0 / 2), wallm)
    S.box('perete', (thick, y1 - y0, H - z1), (xc, (y0 + y1) / 2, (z1 + H) / 2), wallm)
    # deep reveal + slim steel frame
    for yy in (y0, (y0 + y1) / 2, y1):
        S.box('rama', (0.05, 0.045, z1 - z0), (xc, yy, (z0 + z1) / 2), frame, bevel=0.004)
    for zz in (z0, z0 + (z1 - z0) * 0.7, z1):
        S.box('rama', (0.05, y1 - y0, 0.045), (xc, (y0 + y1) / 2, zz), frame, bevel=0.004)
    S.box('pervaz', (thick + 0.06, y1 - y0 + 0.08, 0.035), (xc + 0.03 * -outward, (y0 + y1) / 2, z0 - 0.0175), frame, bevel=0.005)
    # glass, live in the browser only
    gm = S.principled('sticla', (0.95, 0.97, 1.0), rough=0.02)
    gm.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 1.0
    g = S.box('sticla', (0.006, y1 - y0, z1 - z0), (xc, (y0 + y1) / 2, (z0 + z1) / 2), gm)
    g['glass'] = 1
    return g


def window_wall_y(y, x0, x1, z0, z1, H, xA, xB, wallm, frame, thick=0.16, outward=1, mullions=3):
    """A wall in the plane y = y, from x = xA to xB, with one tall window x0..x1, z0..z1."""
    yc = y + outward * thick / 2
    S.box('perete', (x0 - xA, thick, H), ((xA + x0) / 2, yc, H / 2), wallm)
    S.box('perete', (xB - x1, thick, H), ((x1 + xB) / 2, yc, H / 2), wallm)
    if z0 > 0.001:
        S.box('perete', (x1 - x0, thick, z0), ((x0 + x1) / 2, yc, z0 / 2), wallm)
    S.box('perete', (x1 - x0, thick, H - z1), ((x0 + x1) / 2, yc, (z1 + H) / 2), wallm)
    for xx in np.linspace(x0, x1, mullions):
        S.box('rama', (0.045, 0.05, z1 - z0), (xx, yc, (z0 + z1) / 2), frame, bevel=0.004)
    for zz in (z0, z0 + (z1 - z0) * 0.78, z1):
        S.box('rama', (x1 - x0, 0.05, 0.045), ((x0 + x1) / 2, yc, zz), frame, bevel=0.004)
    gm = bpy.data.materials.get('sticla')
    g = S.box('sticla', (x1 - x0, 0.006, z1 - z0), ((x0 + x1) / 2, yc, (z0 + z1) / 2), gm)
    g['glass'] = 1
    return g


def outside_garden(x0, y0, y1):
    """Dark hedge and a few trees beyond the window, seen against the dusk sky."""
    rng = np.random.default_rng(7)
    hedge = S.principled('gard-viu', (0.005, 0.009, 0.006), rough=0.9, bump=(9, 0.6, 6))
    S.box('gard-viu', (1.2, y1 - y0 + 8, 1.6), (x0 - 4.5, (y0 + y1) / 2, 0.8), hedge, bevel=0.3, segs=4)
    ground = S.principled('iarba', (0.01, 0.016, 0.01), rough=0.95)
    S.box('gazon', (8, y1 - y0 + 12, 0.02), (x0 - 4.2, (y0 + y1) / 2, -0.03), ground)
    trunk = S.principled('trunchi', (0.02, 0.016, 0.014), rough=0.9)
    leaves = S.principled('coroana', (0.01, 0.018, 0.012), rough=0.9, bump=(6, 0.8, 8))
    S.box('gard-viu', (12, 1.2, 1.7), (x0 + 3, y1 + 5.2, 0.85), hedge, bevel=0.3, segs=4)
    S.box('gazon', (16, 10, 0.02), (x0 + 3, y1 + 5, -0.03), ground)
    spots = [(x0 - rng.uniform(9, 15), rng.uniform(y0 - 4, y1 + 4)) for _ in range(6)]
    spots += [(x0 + rng.uniform(-2, 9), y1 + rng.uniform(10, 15)) for _ in range(6)]
    for i, (tx, ty) in enumerate(spots):
        h = rng.uniform(5, 9)
        S.cyl('trunchi', 0.1, h * 0.7, (tx, ty, h * 0.35), trunk, verts=10)
        # a loose crown: many small displaced clusters, so the silhouette is ragged, not a ball
        for k in range(14):
            a, rr = rng.uniform(0, 2 * math.pi), rng.uniform(0, 1.3)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=rng.uniform(0.35, 0.8),
                                                  location=(tx + rr * math.cos(a), ty + rr * math.sin(a), h * 0.7 + rng.uniform(-1.0, 1.4)))
            c = bpy.context.active_object
            d = c.modifiers.new('rag', 'DISPLACE')
            tex = bpy.data.textures.get('rag') or bpy.data.textures.new('rag', 'CLOUDS')
            tex.noise_scale = 0.18
            d.texture = tex
            d.strength = 0.35
            c.data.materials.append(leaves)


# ----------------------------------------------------------------------------- rooms

def room_hero():
    """Living room at blue hour. Bottle-green plaster, dark walnut, linen, a Sfera Twist and a pull cord.
    Interior: x 0..5.2, y 0..4.6 (camera looks +y from the open side), z 0..2.8."""
    W, D, H = 5.2, 4.6, 2.8
    rng = np.random.default_rng(1)
    with Room('hero') as R:
        green = S.plaster('verde-sticla', srgb('#356B56'))
        ceil = S.plaster('tavan-hero', srgb('#D9D3C8'))
        floor = oak_floor(dark=True)
        frame = S.principled('otel', srgb('#1A1B1C'), rough=0.45, metal=0.6)
        S.box('podea', (W + 0.4, D + 0.4, 0.04), (W / 2, D / 2, -0.02), floor)
        S.box('tavan', (W + 0.4, D + 0.4, 0.06), (W / 2, D / 2, H + 0.03), ceil)
        S.box('perete-dreapta', (0.16, D + 0.3, H), (W + 0.08, D / 2, H / 2), green)
        # the open side behind the camera: a wall too, so the bake has a closed room
        S.box('perete-fata', (W + 0.32, 0.16, H), (W / 2, -0.08 - 0.25, H / 2), green)
        S.box('perete-st-fata', (0.16, 0.25, H), (-0.08, -0.125, H / 2), green)
        window_wall_x(0.0, 0.9, 3.5, 0.45, 2.5, H, -0.0, D + 0.16, green, frame)
        # a tall French window in the back wall: the lamp hangs against the blue hour
        window_wall_y(D, 3.85, 5.0, 0.0, 2.45, H, -0.16, W + 0.16, green, frame, mullions=3)
        # skirting and a picture rail in the same green, slightly darker
        dark_green = S.plaster('verde-inchis', srgb('#173629'))
        S.box('plinta', (3.85, 0.02, 0.09), (3.85 / 2, D - 0.01, 0.045), dark_green, bevel=0.003)
        S.box('plinta', (0.02, D, 0.09), (W - 0.01, D / 2, 0.045), dark_green, bevel=0.003)

        # sideboard in walnut along the back wall
        wal = walnut()
        brass = S.principled('alama', (0.80, 0.62, 0.36), rough=0.25, metal=1.0)
        S.box('comoda', (2.1, 0.46, 0.58), (2.3, D - 0.26, 0.15 + 0.29), wal, bevel=0.008)
        for i in range(4):
            S.box('front', (0.5, 0.012, 0.5), (2.3 - 0.79 + i * 0.527, D - 0.495, 0.15 + 0.29), wal, bevel=0.004)
        for sx in (-1, 1):
            for sy in (-1, 1):
                S.cyl('picior', 0.014, 0.15, (2.3 + sx * 0.95, D - 0.26 + sy * 0.17, 0.075), brass, verts=16)
        ceramic = S.principled('ceramica-opal', srgb('#E8E1D4'), rough=0.38, bump=(70, 0.08, 4))
        clay = S.principled('lut', srgb('#8A4B32'), rough=0.85, bump=(80, 0.15, 4))
        S.lathe('vaza-inalta', [(0, 0), (0.07, 0), (0.1, 0.12), (0.08, 0.3), (0.045, 0.42), (0.05, 0.44), (0, 0.44)], ceramic, loc=(1.5, D - 0.25, 0.73))
        S.lathe('vaza-joasa', [(0, 0), (0.06, 0), (0.11, 0.07), (0.09, 0.16), (0.05, 0.19), (0, 0.19)], clay, loc=(1.77, D - 0.3, 0.73))
        S.lathe('bol-alama', [(0, 0), (0.06, 0), (0.13, 0.04), (0.15, 0.065), (0.14, 0.067), (0, 0.02)], brass, loc=(3.05, D - 0.28, 0.73))
        books(2.5, D - 0.27, 0.73, 3, rng, rot=0.1)
        leaf = S.principled('frunza', (0.05, 0.08, 0.04), rough=0.5, sss=0.1)
        stem = S.principled('ram', (0.06, 0.04, 0.03), rough=0.8)
        S.vase_with_branches(1.5, D - 0.25, 0.73 + 0.2, ceramic, leaf, stem, seed=9, scale=0.01, height=0.75)
        # a framed print above the sideboard: soft ochre and dusk shapes (made here)
        S.frame_art(2.45, D, 1.62, 0.7, 0.9, [(0.55, 0.32, 0.12), (0.12, 0.16, 0.28), (0.72, 0.62, 0.48)], seed=12)

        # reading spot: linen armchair, round side table, rug
        linen = S.fabric('in', srgb('#CFC4B2'), 260)
        S.rug(2.9, 2.2, 3.0, 2.2, srgb('#8A7760'))
        armchair(4.25, 1.55, math.radians(-150), linen, wal)
        S.cyl('masuta', 0.27, 0.025, (3.35, 2.25, 0.5), wal, verts=96, bevel=0.006)
        S.cyl('masuta-picior', 0.035, 0.49, (3.35, 2.25, 0.245), wal, verts=32)
        S.cyl('masuta-baza', 0.18, 0.02, (3.35, 2.25, 0.01), wal, verts=64, bevel=0.005)
        books(3.28, 2.2, 0.5125, 2, rng, rot=0.6)
        S.lathe('cana', [(0, 0), (0.035, 0), (0.04, 0.08), (0.036, 0.085), (0, 0.01)], ceramic, loc=(3.47, 2.32, 0.5125))
        # a tall plant in the far corner, darkening the edge of the frame
        S.lathe('ghiveci', [(0, 0), (0.17, 0), (0.21, 0.42), (0.2, 0.43), (0, 0.4)], clay, loc=(0.55, D - 0.45, 0))
        S.vase_with_branches(0.55, D - 0.45, 0.3, clay, leaf, stem, seed=21, scale=0.01, height=1.35)

        outside_garden(0.0, 0.0, D)

        # the LUMIS lamp: Sfera Twist, opal white, over the side table; and its pull cord
        cord = S.principled('cablu', (0.02, 0.02, 0.02), rough=0.75)
        rose = S.principled('rozeta', srgb('#D9D3C8'), rough=0.55)
        ceiling_rose(3.35, 2.25, H, 0.06, rose)
        shade, light, centre, top = lumis_pendant('hero', 'twist', 3.35, 2.25, 1.32, H, srgb('#EFEAE1'), brass, cord, watts=900)
        knob = S.wood('buton', (0.45, 0.3, 0.18), (0.3, 0.19, 0.11), scale=10, rough=0.4)
        pull_cord('hero', 3.02, 2.05, H, 1.22, cord, knob)
    return R, {'lamp': centre, 'lamp_top': top, 'shade': 'twist', 'pull': (3.02, 2.05, 1.22), 'size': (W, D, H)}


ROOMS = {'hero': room_hero}


# ----------------------------------------------------------------------------- bake

def apply_and_join_static(R):
    """Apply modifiers, drop glass from the bake set, keep one object per material."""
    objs = [o for o in R.c.objects if o.type in ('MESH', 'CURVE')]
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.convert(target='MESH')          # applies modifiers, turns curves into meshes
    objs = [o for o in R.c.objects if o.type == 'MESH']
    # instanced leaf meshes share data: make single user before joining
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.ops.object.make_single_user(object=True, obdata=True)
    by_mat = {}
    for o in objs:
        if o.get('glass'):
            continue
        m = o.data.materials[0] if o.data.materials else None
        by_mat.setdefault(m.name if m else '_', []).append(o)
    joined = []
    for name, group in by_mat.items():
        bpy.ops.object.select_all(action='DESELECT')
        for o in group:
            o.select_set(True)
        bpy.context.view_layer.objects.active = group[0]
        if len(group) > 1:
            bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        ob.name = f'{R.id}|{name}'
        joined.append(ob)
    return joined


def lightmap_uv(objs, margin=0.004):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
        # one UV map only: the lightmap
        while len(o.data.uv_layers):
            o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name='lightmap')
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=1.0, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=margin, rotate=True)
    bpy.ops.object.mode_set(mode='OBJECT')


def bake_target(objs, img):
    for o in objs:
        for m in o.data.materials:
            nt = m.node_tree
            n = nt.nodes.get('BAKE') or nt.nodes.new('ShaderNodeTexImage')
            n.name = 'BAKE'
            n.image = img
            for other in nt.nodes:
                other.select = False
            n.select = True
            nt.nodes.active = n


def new_image(name, size):
    img = bpy.data.images.get(name)
    if img:
        bpy.data.images.remove(img)
    img = bpy.data.images.new(name, size, size, float_buffer=True, alpha=False)
    img.colorspace_settings.name = 'Linear Rec.709'
    return img


def bake(objs, img, passes, samples):
    sc = bpy.context.scene
    sc.cycles.samples = samples
    sc.render.bake.margin = 12
    sc.render.bake.margin_type = 'EXTEND'
    sc.render.bake.use_pass_direct = 'DIRECT' in passes
    sc.render.bake.use_pass_indirect = 'INDIRECT' in passes
    sc.render.bake.use_pass_color = 'COLOR' in passes
    bake_target(objs, img)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    t = time.time()
    r = bpy.ops.object.bake(type='DIFFUSE', pass_filter=set(passes), use_clear=True, margin=12)
    px = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    print(f'  bake {img.name} {sorted(passes)} {r} {time.time() - t:.0f} s, mean {px.reshape(-1, 4)[:, :3].mean():.4f}', flush=True)


def denoise_image(img):
    """OIDN through the compositor on a baked image (the bake itself has no denoiser)."""
    sc = bpy.context.scene
    sc.use_nodes = True
    tree = sc.compositing_node_group if hasattr(sc, 'compositing_node_group') else sc.node_tree
    if tree is None:
        tree = bpy.data.node_groups.new('denoise', 'CompositorNodeTree')
        sc.compositing_node_group = tree
    for n in list(tree.nodes):
        tree.nodes.remove(n)
    i = tree.nodes.new('CompositorNodeImage'); i.image = img
    d = tree.nodes.new('CompositorNodeDenoise')
    try:
        d.prefilter = 'ACCURATE'
    except Exception:
        pass
    o = tree.nodes.new('NodeGroupOutput') if hasattr(sc, 'compositing_node_group') else tree.nodes.new('CompositorNodeComposite')
    if o.bl_idname == 'NodeGroupOutput':
        tree.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    tree.links.new(i.outputs['Image'], d.inputs['Image'])
    tree.links.new(d.outputs['Image'], o.inputs[0])
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = img.size[0], img.size[1], 100
    r.image_settings.file_format = 'OPEN_EXR'
    r.image_settings.color_depth = '16'
    path = os.path.join(OUT, f'{img.name}-dn.exr')
    # render only the compositor: no scene objects should be rendered, so use an empty view layer pass
    sc.render.use_compositing = True
    sc.render.use_sequencer = False
    for ob in sc.objects:
        ob.hide_render = True
    sc.cycles.samples = 1
    bpy.ops.render.render(write_still=False)
    res = bpy.data.images['Render Result']
    res.save_render(path)
    for ob in sc.objects:
        ob.hide_render = False
    return path


def save_exr(img):
    path = os.path.join(OUT, f'{img.name}.exr')
    img.filepath_raw = path
    img.file_format = 'OPEN_EXR'
    img.save()
    return path


def export_glb(objs, path):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_texcoords=True,
                              export_normals=True, export_materials='EXPORT', export_apply=True, export_yup=True,
                              export_extras=True, export_lights=False, export_cameras=False)


# ----------------------------------------------------------------------------- posters

DUSK = 4.0          # blue-hour sky strength
EXPOSURE = 1.2      # the site uses the same exposure for its tone mapping
ASPECTS = {'landscape': (1600, 900), 'portrait': (900, 1600), 'ultrawide': (2520, 1080)}


def set_camera(rid, aspect):
    from mathutils import Vector
    cam_def = json.load(open(SCENES))[rid][aspect]
    cam = bpy.data.objects.get('cam')
    if not cam:
        cd = bpy.data.cameras.new('cam')
        cam = bpy.data.objects.new('cam', cd)
        bpy.context.scene.collection.objects.link(cam)
    cam.location = cam_def['pos']
    d = Vector(cam_def['target']) - Vector(cam_def['pos'])
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.angle_y = math.radians(cam_def['fov'])
    cam.data.clip_start = 0.05
    bpy.context.scene.camera = cam
    return cam


def posters(rooms, aspects, states, samples, scale):
    S.reset()
    sc = bpy.context.scene
    built = {rid: ROOMS[rid]() for rid in ROOMS}
    os.makedirs(OUT, exist_ok=True)
    lights = [o for o in bpy.data.objects if o.type == 'LIGHT']
    for o in bpy.data.objects:
        if o.get('glass'):
            o.hide_render = True        # the site draws its own faint glass
    for rid in rooms:
        R, info = built[rid]
        own = [o for o in R.lamps.objects if o.type == 'LIGHT']
        for aspect in aspects:
            set_camera(rid, aspect)
            w, h = ASPECTS[aspect]
            sc.render.resolution_x, sc.render.resolution_y = w, h
            sc.render.resolution_percentage = int(scale * 100)
            sc.cycles.samples = samples
            for st in states:
                dusk_world(DUSK)
                sc.view_settings.exposure = EXPOSURE
                sc.view_settings.look = 'None'
                for l in lights:
                    l.hide_render = not (st == 'on' and l in own)
                sc.render.filepath = os.path.join(OUT, f'poster-{rid}-{aspect}-{st}.png')
                t = time.time()
                bpy.ops.render.render(write_still=True)
                print(f'poster {rid} {aspect} {st} {time.time() - t:.0f} s', flush=True)


# ----------------------------------------------------------------------------- main

def build(rooms, size, samples, skip_bake=False):
    S.reset()
    sc = bpy.context.scene
    sc.cycles.max_bounces = 10
    sc.cycles.diffuse_bounces = 6
    sc.cycles.transmission_bounces = 6
    sc.cycles.sample_clamp_indirect = 6
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(WEB, exist_ok=True)
    built = {rid: ROOMS[rid]() for rid in ROOMS}      # the whole house is present for every bake
    meta = {}
    for rid in rooms:
        R, info = built[rid]
        static = apply_and_join_static(R)
        lightmap_uv(static)
        lamp_objs = [o for o in R.lamps.objects if o.type == 'MESH']
        lights = [o for o in bpy.data.objects if o.type == 'LIGHT']
        own = [o for o in R.lamps.objects if o.type == 'LIGHT']
        glass = [o for o in bpy.data.objects if o.get('glass')]
        for g in glass:
            g.hide_render = True
        if not skip_bake:
            # dusk: sky only
            for l in lights:
                l.hide_render = True
            dusk_world(DUSK)
            img = new_image(f'{rid}-dusk', size)
            bake(static, img, {'DIRECT', 'INDIRECT', 'COLOR'}, samples)
            save_exr(img)
            # lamp: this room's lamp only, world black
            black_world()
            for l in own:
                l.hide_render = False
            img = new_image(f'{rid}-lamp', size)
            passes = {'INDIRECT', 'COLOR'} if rid == 'hero' else {'DIRECT', 'INDIRECT', 'COLOR'}
            bake(static, img, passes, samples)
            save_exr(img)
            if rid == 'hero':
                img = new_image(f'{rid}-albedo', size)
                bake(static, img, {'COLOR'}, 1)
                save_exr(img)
        for g in glass:
            g.hide_render = False
        export_glb(static + glass, os.path.join(OUT, f'{rid}-room.glb'))
        export_glb(lamp_objs, os.path.join(OUT, f'{rid}-lamp.glb'))
        light = own[0] if own else None
        meta[rid] = {
            'lamp': [round(v, 4) for v in info['lamp']],
            'pull': [round(v, 4) for v in info.get('pull', (0, 0, 0))],
            'watts': light.data.energy if light else 0,
            'size': info['size'],
        }
    with open(os.path.join(OUT, 'meta.json'), 'w') as f:
        json.dump(meta, f, indent=1)
    print(json.dumps(meta))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['build', 'poster'])
    ap.add_argument('--aspects', default='landscape')
    ap.add_argument('--states', default='off,on')
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--rooms', default='hero')
    ap.add_argument('--size', type=int, default=1024)
    ap.add_argument('--samples', type=int, default=64)
    ap.add_argument('--skip-bake', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'build':
        build(a.rooms.split(','), a.size, a.samples, a.skip_bake)
    else:
        posters(a.rooms.split(','), a.aspects.split(','), a.states.split(','), a.samples, a.scale)
