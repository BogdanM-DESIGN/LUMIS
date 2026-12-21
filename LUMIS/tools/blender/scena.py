"""LUMIS photoreal renders with Blender (Cycles, CPU).

The lamp geometry comes straight from the CAD code (lampa/lustra.py, lampa/geom.py), so every
picture shows the shapes that are printed. Rooms, furniture and materials are procedural.
These are renders, not photographs: the site labels them so.

    pip install bpy            # Blender as a Python module
    python tools/blender/scena.py --list
    python tools/blender/scena.py dining-trio-zi --samples 96
"""
import argparse
import math
import os
import sys
import time

import numpy as np
import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'lampa'))
import geom      # noqa: E402
import lustra    # noqa: E402

OUT = os.path.join(ROOT, 'tools', 'blender', 'out')
MM = 0.001


# ----------------------------------------------------------------------------- helpers

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.015
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 6
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.sample_clamp_indirect = 8
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = -0.25
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_depth = '8'
    return sc


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def mesh_obj(name, verts, faces, mat=None, smooth=True):
    me = bpy.data.meshes.new(name)
    v = np.asarray(verts, dtype=np.float32).reshape(-1)
    f = np.asarray(faces, dtype=np.int32)
    me.vertices.add(len(v) // 3)
    me.vertices.foreach_set('co', v)
    me.loops.add(f.size)
    me.loops.foreach_set('vertex_index', f.reshape(-1))
    me.polygons.add(len(f))
    me.polygons.foreach_set('loop_start', np.arange(0, f.size, f.shape[1], dtype=np.int32))
    me.polygons.foreach_set('loop_total', np.full(len(f), f.shape[1], dtype=np.int32))
    me.update()
    me.validate()
    if smooth:
        me.shade_smooth()
    ob = link(bpy.data.objects.new(name, me))
    if mat:
        ob.data.materials.append(mat)
    return ob


def tri(name, tm, mat, smooth=True, scale=MM, loc=(0, 0, 0)):
    """trimesh (mm) -> object (m)."""
    ob = mesh_obj(name, tm.vertices * scale, tm.faces, mat, smooth)
    if smooth:
        # keep the hard rims of printed parts crisp
        mod = ob.modifiers.new('angle', 'SMOOTH_BY_ANGLE') if hasattr(bpy.types, 'NodesModifier') and False else None
        ob.data.shade_smooth()
    ob.location = loc
    return ob


def box(name, size, loc, mat, bevel=0.0, rot=(0, 0, 0), segs=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        m = ob.modifiers.new('bevel', 'BEVEL')
        m.width = bevel
        m.segments = segs
        m.limit_method = 'NONE'
        bpy.ops.object.shade_smooth()
        ob.data.shade_smooth()
        ws = ob.modifiers.new('wn', 'WEIGHTED_NORMAL') if False else None
    ob.data.materials.append(mat)
    return ob


def cyl(name, r, h, loc, mat, verts=64, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=verts, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    if bevel:
        m = ob.modifiers.new('bevel', 'BEVEL')
        m.width = bevel
        m.segments = 3
        m.limit_method = 'ANGLE'
    bpy.ops.object.shade_smooth()
    ob.data.materials.append(mat)
    return ob


def lathe(name, prof, mat, n=96, loc=(0, 0, 0)):
    """Revolve a (r, z) profile in metres around z."""
    prof = np.asarray(prof)
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    V = []
    for r, z in prof:
        V += [(r * math.cos(t), r * math.sin(t), z) for t in th]
    F = []
    for i in range(len(prof) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            F.append((a, b, b + n, a + n))
    ob = mesh_obj(name, V, F, mat)
    ob.location = loc
    return ob


# ----------------------------------------------------------------------------- materials

def nodes(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    return nt, out


def principled(name, color, rough=0.5, metal=0.0, spec=0.5, bump=None, sss=0.0, coat=0.0):
    mat = bpy.data.materials.new(name)
    nt, out = nodes(mat)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    p.inputs['Specular IOR Level'].default_value = spec
    if coat:
        p.inputs['Coat Weight'].default_value = coat
    if sss:
        p.inputs['Subsurface Weight'].default_value = sss
    nt.links.new(p.outputs[0], out.inputs['Surface'])
    if bump:
        scale, strength, detail = bump
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = scale
        nz.inputs['Detail'].default_value = detail
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = strength
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], p.inputs['Normal'])
    return mat


def pla(name, color, lit=False):
    """Matte PLA, 1.6 mm wall: some light passes through, so it glows when the bulb is on."""
    mat = bpy.data.materials.new(name)
    nt, out = nodes(mat)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = 0.62
    p.inputs['Specular IOR Level'].default_value = 0.35
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent')
    tr.inputs['Color'].default_value = (*[min(1, c * 1.05) for c in color], 1)
    mix = nt.nodes.new('ShaderNodeMixShader')
    mix.inputs['Fac'].default_value = 0.42 if lit else 0.18
    nt.links.new(p.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    # faint printed layer lines, 0.2 mm apart
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    mth = nt.nodes.new('ShaderNodeMath'); mth.operation = 'SINE'
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 2 * math.pi / 0.0002
    nt.links.new(sep.outputs['Z'], mul.inputs[0]); nt.links.new(mul.outputs[0], mth.inputs[0])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.05; bp.inputs['Distance'].default_value = 0.00004
    nt.links.new(mth.outputs[0], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], p.inputs['Normal'])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return mat


def wood(name, base=(0.62, 0.45, 0.30), dark=(0.42, 0.28, 0.17), scale=6.0, planks=False, rough=0.45):
    mat = bpy.data.materials.new(name)
    nt, out = nodes(mat)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Roughness'].default_value = rough
    p.inputs['Specular IOR Level'].default_value = 0.4
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1, 14, 1)          # grain runs along x
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    wv = nt.nodes.new('ShaderNodeTexWave')
    wv.wave_type = 'BANDS'; wv.bands_direction = 'Y'
    wv.inputs['Scale'].default_value = scale
    wv.inputs['Distortion'].default_value = 7
    wv.inputs['Detail'].default_value = 3
    wv.inputs['Detail Scale'].default_value = 1.5
    nt.links.new(mp.outputs[0], wv.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; nz.inputs['Detail'].default_value = 8
    nt.links.new(mp.outputs[0], nz.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'FLOAT'; mx.inputs['Factor'].default_value = 0.35
    nt.links.new(wv.outputs['Fac'], mx.inputs['A']); nt.links.new(nz.outputs['Fac'], mx.inputs['B'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*dark, 1); ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[1].color = (*base, 1); ramp.color_ramp.elements[1].position = 0.75
    nt.links.new(mx.outputs['Result'], ramp.inputs['Fac'])
    col = ramp.outputs['Color']
    if planks:
        br = nt.nodes.new('ShaderNodeTexBrick')
        br.inputs['Scale'].default_value = 1.0
        br.inputs['Mortar Size'].default_value = 0.0025
        br.inputs['Brick Width'].default_value = 1.4
        br.inputs['Row Height'].default_value = 0.19
        br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (0.86, 0.86, 0.86, 1)
        br.inputs['Mortar'].default_value = (0.35, 0.35, 0.35, 1)
        br.offset = 0.37
        nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
        mm = nt.nodes.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.inputs['Factor'].default_value = 1
        nt.links.new(col, mm.inputs['A']); nt.links.new(br.outputs['Color'], mm.inputs['B'])
        col = mm.outputs['Result']
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25
        nt.links.new(br.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], p.inputs['Normal'])
    nt.links.new(col, p.inputs['Base Color'])
    nt.links.new(p.outputs[0], out.inputs['Surface'])
    return mat


def plaster(name, color=(0.86, 0.83, 0.78)):
    return principled(name, color, rough=0.92, spec=0.2, bump=(18, 0.18, 6))


def fabric(name, color, scale=180):
    return principled(name, color, rough=0.95, spec=0.15, bump=(scale, 0.35, 4))


def emission(name, color, strength):
    mat = bpy.data.materials.new(name)
    nt, out = nodes(mat)
    e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = (*color, 1)
    e.inputs['Strength'].default_value = strength
    nt.links.new(e.outputs[0], out.inputs['Surface'])
    return mat


def kelvin(k):
    """Approximate blackbody colour (linear sRGB), normalised."""
    t = k / 100
    r = 255 if t <= 66 else 329.7 * (t - 60) ** -0.1332
    g = 99.47 * math.log(t) - 161.1 if t <= 66 else 288.1 * (t - 60) ** -0.0755
    b = 255 if t >= 66 else (0 if t <= 19 else 138.5 * math.log(t - 10) - 305.0)
    c = [max(0, min(255, x)) / 255 for x in (r, g, b)]
    c = [x ** 2.2 for x in c]
    m = max(c)
    return tuple(x / m for x in c)


# ----------------------------------------------------------------------------- products

SHADE_COLORS = {
    'alb': (0.86, 0.84, 0.80), 'nisip': (0.70, 0.56, 0.40), 'gri': (0.50, 0.49, 0.46), 'teracota': (0.58, 0.27, 0.16),
}
BRASS = None
_cache = {}


def sphere_mesh(kind, size='m'):
    key = ('s', kind, size)
    if key not in _cache:
        _cache[key] = lustra.sphere_shade(kind, nth=540, nz=200, size=size)
    return _cache[key]


def collar_mesh(size='m'):
    key = ('c', size)
    if key not in _cache:
        _cache[key] = lustra.collar(size)
    return _cache[key]


def pendant(name, kind, x, y, z_bottom, ceiling, color='alb', lit=False, k=2700, size='m', cord_mat=None, brass=None,
            bulb_power=9.0):
    """A hanging sphere: bottom opening at z_bottom (m), cord up to the ceiling."""
    m = sphere_mesh(kind, size)
    shade = tri(f'{name}-abajur', m, pla(f'{name}-pla', SHADE_COLORS[color], lit), loc=(x, y, z_bottom))
    shade.rotation_euler[2] = (hash(name) % 360) * math.pi / 180
    h = m.bounds[1][2] * MM
    C = lustra.P['collar']
    col = tri(f'{name}-inel', collar_mesh(size), brass, loc=(x, y, z_bottom + h - C['lip_height'] * MM))
    top = z_bottom + h - C['lip_height'] * MM + C['thickness'] * MM + C['lip_height'] * MM
    # lampholder cap above the collar, then the cord
    cyl(f'{name}-dulie', 0.021, 0.05, (x, y, top + 0.025), cord_mat, verts=48, bevel=0.003)
    L = ceiling - (top + 0.05)
    cyl(f'{name}-cablu', 0.0032, L, (x, y, top + 0.05 + L / 2), cord_mat, verts=16)
    if lit:
        bpy.ops.object.light_add(type='POINT', location=(x, y, z_bottom + h * 0.52))
        L_ = bpy.context.active_object
        L_.data.energy = bulb_power * 7          # a ~9 W LED filament bulb is roughly 60 W of radiant light in Blender terms
        L_.data.shadow_soft_size = 0.025
        L_.data.color = kelvin(k)
        # the bulb itself, glowing softly
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.03, location=(x, y, z_bottom + h * 0.5), segments=32, ring_count=16)
        b = bpy.context.active_object
        b.data.materials.append(emission('bulb', kelvin(k), 6.0))
        b.visible_shadow = False
    return shade, top


def canopy(x, y, ceiling, d, mat):
    cyl('rozeta', d / 2, 0.03, (x, y, ceiling - 0.015), mat, verts=128, bevel=0.004)


# ----------------------------------------------------------------------------- rooms

def room(width=6.0, depth=4.0, height=2.75, wall_col=(0.86, 0.83, 0.78), floor='oak', window=True, back_y=2.0):
    """Floor, back wall (y = back_y), left wall with a window, right wall, ceiling.  Camera looks +y."""
    wallm = plaster('perete', wall_col)
    ceilm = plaster('tavan', (0.9, 0.89, 0.86))
    fl = wood('parchet', (0.66, 0.50, 0.36), (0.50, 0.36, 0.25), scale=5, planks=True, rough=0.5) if floor == 'oak' else \
        principled('beton', (0.62, 0.6, 0.57), rough=0.7, bump=(8, 0.1, 6))
    box('podea', (width, depth + 4, 0.02), (0, back_y - (depth + 4) / 2, -0.01), fl)
    box('perete-spate', (width, 0.12, height), (0, back_y + 0.06, height / 2), wallm)
    box('tavan', (width, depth + 4, 0.05), (0, back_y - (depth + 4) / 2, height + 0.025), ceilm)
    xl, xr = -width / 2, width / 2
    box('perete-dreapta', (0.12, depth + 4, height), (xr + 0.06, back_y - (depth + 4) / 2, height / 2), wallm)
    if window:
        # left wall with a tall window, mullions throw the shadow pattern onto the room
        y0, y1, z0, z1 = back_y - 2.4, back_y - 0.55, 0.45, 2.45
        D = depth + 4
        yb0 = back_y - D
        box('perete-st-1', (0.12, back_y - y1, height), (xl - 0.06, (y1 + back_y) / 2, height / 2), wallm)
        box('perete-st-2', (0.12, y0 - yb0, height), (xl - 0.06, (yb0 + y0) / 2, height / 2), wallm)
        box('perete-st-3', (0.12, y1 - y0, z0), (xl - 0.06, (y0 + y1) / 2, z0 / 2), wallm)
        box('perete-st-4', (0.12, y1 - y0, height - z1), (xl - 0.06, (y0 + y1) / 2, (z1 + height) / 2), wallm)
        frame = principled('rama', (0.9, 0.89, 0.86), rough=0.5)
        for yy in np.linspace(y0, y1, 3):
            box('montant', (0.08, 0.05, z1 - z0), (xl - 0.03, yy, (z0 + z1) / 2), frame)
        for zz in (z0, z0 + (z1 - z0) * 0.62, z1):
            box('traversa', (0.08, y1 - y0, 0.05), (xl - 0.03, (y0 + y1) / 2, zz), frame)
        # sheer curtain gathered at the side of the window
        curtain(xl + 0.09, y1 + 0.05, y1 + 0.45, 0.05, height - 0.05)
    else:
        box('perete-stanga', (0.12, depth + 4, height), (xl - 0.06, back_y - (depth + 4) / 2, height / 2), wallm)
    return wallm


def curtain(x, ya, yb, z0, z1, col=(0.93, 0.92, 0.89)):
    n, m = 90, 30
    ys = np.linspace(ya, yb, n)
    zs = np.linspace(z0, z1, m)
    V, F = [], []
    for zi, z in enumerate(zs):
        for yi, y in enumerate(ys):
            V.append((x + 0.035 * math.sin((y - ya) / (yb - ya) * 18 * math.pi) * (0.7 + 0.3 * zi / m), y, z))
    for zi in range(m - 1):
        for yi in range(n - 1):
            a = zi * n + yi
            F.append((a, a + 1, a + n + 1, a + n))
    mat = bpy.data.materials.new('perdea')
    nt, out = nodes(mat)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = 0.9
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); tr.inputs['Color'].default_value = (*col, 1)
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = 0.5
    nt.links.new(p.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    mesh_obj('perdea', V, F, mat)


def sun_and_sky(az_deg=62, alt_deg=28, strength=4.2, sky=0.8, k=5200):
    w = bpy.data.worlds.new('lume')
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.78, 0.86, 0.95, 1)
    bg.inputs['Strength'].default_value = sky
    bpy.ops.object.light_add(type='SUN')
    s = bpy.context.active_object
    s.data.energy = strength
    s.data.angle = math.radians(1.2)
    s.data.color = kelvin(k)
    # direction: light travels from the left wall's window into the room (towards +x), downwards
    az, al = math.radians(az_deg), math.radians(alt_deg)
    d = np.array([math.cos(al) * math.cos(az), math.cos(al) * math.sin(az), -math.sin(al)])
    s.rotation_euler = vec_to_euler(d)
    return s


def vec_to_euler(d):
    from mathutils import Vector
    return Vector(d).to_track_quat('-Z', 'Y').to_euler()


def soft_fill(loc, rot, size, energy, color=(1, 0.97, 0.93)):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot)
    a = bpy.context.active_object
    a.data.shape = 'RECTANGLE'
    a.data.size, a.data.size_y = size
    a.data.energy = energy
    a.data.color = color
    a.visible_camera = False
    a.visible_glossy = False
    return a


def night_world(strength=0.03):
    w = bpy.data.worlds.new('noapte')
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.12, 0.15, 0.25, 1)
    bg.inputs['Strength'].default_value = strength


# ----------------------------------------------------------------------------- furniture

def dining_table(cx, cy, mat, length=2.0, width=0.95, h=0.75):
    box('masa', (length, width, 0.04), (cx, cy, h - 0.02), mat, bevel=0.008)
    for sx in (-1, 1):
        # trestle legs
        box('picior', (0.07, width * 0.78, h - 0.04), (cx + sx * (length / 2 - 0.28), cy, (h - 0.04) / 2), mat, bevel=0.01)
        box('talpa', (0.09, width * 0.8, 0.05), (cx + sx * (length / 2 - 0.28), cy, 0.025), mat, bevel=0.01)
    box('traversa', (length - 0.6, 0.05, 0.06), (cx, cy, 0.3), mat, bevel=0.008)


def chair(x, y, face, wood_m, seat_m):
    """face: +1 chair faces +y (sits on the near side), -1 faces -y."""
    s = face
    sh = 0.46
    box('sezut', (0.46, 0.44, 0.05), (x, y, sh), seat_m, bevel=0.02)
    for dx in (-0.19, 0.19):
        for dy in (-0.18, 0.18):
            box('picior', (0.035, 0.035, sh - 0.02), (x + dx, y + dy, (sh - 0.02) / 2), wood_m, bevel=0.006)
    # backrest
    yb = y - s * 0.2
    for dx in (-0.19, 0.19):
        box('spatar-stalp', (0.035, 0.035, 0.36), (x + dx, yb, sh + 0.2), wood_m, bevel=0.006)
    box('spatar', (0.44, 0.03, 0.13), (x, yb, sh + 0.33), wood_m, bevel=0.012)


def vase_with_branches(x, y, z, mat, leaf_m, stem_m, seed=3, scale=1.0, height=0.55):
    rng = np.random.default_rng(seed)
    prof = [(0.0, 0), (0.05, 0.0), (0.075, 0.04), (0.085, 0.10), (0.07, 0.17), (0.035, 0.22), (0.03, 0.25), (0.036, 0.26), (0.0, 0.26)]
    prof = [(r * scale, zz * scale) for r, zz in prof]
    lathe('vaza', prof, mat, loc=(x, y, z))
    top = z + 0.25 * scale
    for i in range(6):
        ang = rng.uniform(0, 2 * math.pi)
        lean = rng.uniform(0.15, 0.55)
        L = height * rng.uniform(0.7, 1.1)
        pts = []
        for t in np.linspace(0, 1, 12):
            pts.append((x + math.cos(ang) * lean * L * t ** 1.3, y + math.sin(ang) * lean * L * t ** 1.3,
                        top + L * t - 0.12 * L * t ** 2))
        curve_stem(pts, stem_m)
        for t in np.linspace(0.25, 1, 14):
            i0 = min(int(t * 11), 10)
            p0 = np.array(pts[i0]); p1 = np.array(pts[i0 + 1])
            p = p0 + (p1 - p0) * (t * 11 - i0)
            leaf(p, rng, leaf_m)


def curve_stem(pts, mat, r=0.0022):
    cu = bpy.data.curves.new('ram', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = 2
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
    ob = link(bpy.data.objects.new('ram', cu))
    ob.data.materials.append(mat)


_leaf = None


def leaf(p, rng, mat):
    global _leaf
    if _leaf is None:
        # olive-like leaf: a thin bent ellipse
        n = 14
        V, F = [], []
        for i in range(n + 1):
            t = i / n
            w = 0.011 * math.sin(math.pi * t) ** 0.8
            zz = 0.006 * math.sin(math.pi * t)
            V += [(t * 0.075, -w, zz), (t * 0.075, w, zz)]
        for i in range(n):
            a = 2 * i
            F.append((a, a + 2, a + 3, a + 1))
        _leaf = bpy.data.meshes.new('frunza')
        _leaf.from_pydata(V, [], F)
        _leaf.shade_smooth()
        _leaf.materials.append(mat)
    ob = link(bpy.data.objects.new('frunza', _leaf))
    ob.location = p
    ob.rotation_euler = (rng.uniform(-0.6, 0.6), rng.uniform(-1.2, 0.4), rng.uniform(0, 2 * math.pi))
    s = rng.uniform(0.8, 1.2)
    ob.scale = (s, s, s)


def sideboard(cx, y, mat, top_m, length=1.8, h=0.62, d=0.42):
    box('comoda', (length, d, h - 0.12), (cx, y, 0.12 + (h - 0.12) / 2), mat, bevel=0.004)
    for i in range(1, 4):
        box('rost', (0.004, 0.005, h - 0.16), (cx - length / 2 + i * length / 4, y - d / 2 - 0.001, 0.12 + (h - 0.12) / 2),
            principled('rost', (0.2, 0.15, 0.1), 0.7))
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl('picior', 0.015, 0.12, (cx + sx * (length / 2 - 0.08), y + sy * (d / 2 - 0.06), 0.06), top_m, verts=16)


def sofa(cx, cy, col, length=2.3):
    f = fabric('canapea', col, 260)
    box('baza', (length, 0.95, 0.42), (cx, cy, 0.25), f, bevel=0.06, segs=5)
    box('spatar', (length, 0.24, 0.42), (cx, cy + 0.36, 0.62), f, bevel=0.09, segs=6)
    for sx in (-1, 1):
        box('brat', (0.22, 0.95, 0.24), (cx + sx * (length / 2 - 0.11), cy, 0.56), f, bevel=0.09, segs=6)
    for i in range(2):
        box('perna', (length / 2 - 0.25, 0.72, 0.16), (cx - length / 4 + i * length / 2 + (0.02 if i else -0.02), cy - 0.08, 0.53), f,
            bevel=0.07, segs=6)
    for sx, c in ((-1, (0.62, 0.42, 0.3)), (1, (0.78, 0.74, 0.66))):
        b = box('pernuta', (0.42, 0.14, 0.42), (cx + sx * (length / 2 - 0.45), cy + 0.2, 0.75), fabric('pernuta', c, 300),
                bevel=0.08, segs=6, rot=(math.radians(-12), 0, math.radians(sx * 8)))


def coffee_table(cx, cy, mat):
    cyl('masuta', 0.5, 0.05, (cx, cy, 0.37), mat, verts=128, bevel=0.012)
    cyl('masuta-picior', 0.17, 0.35, (cx, cy, 0.175), mat, verts=96, bevel=0.01)


def rug(cx, cy, sx, sy, col):
    box('covor', (sx, sy, 0.012), (cx, cy, 0.006), fabric('covor', col, 120), bevel=0.004)


def frame_art(x, y, z, w, h, colors, seed=1):
    """An abstract print: soft colour fields in a thin oak frame (original, made here)."""
    oak = wood('rama-art', (0.6, 0.45, 0.3), (0.45, 0.32, 0.2), scale=10)
    box('rama', (w + 0.04, 0.025, h + 0.04), (x, y - 0.013, z), oak, bevel=0.003)
    paper = principled('hartie', (0.93, 0.91, 0.87), 0.9)
    box('hartie', (w, 0.004, h), (x, y - 0.027, z), paper)
    rng = np.random.default_rng(seed)
    for i, c in enumerate(colors):
        r = rng.uniform(0.15, 0.3) * w
        cyl('forma', r, 0.002, (x + rng.uniform(-0.2, 0.2) * w, y - 0.031 - 0.003 * i, z + rng.uniform(-0.2, 0.2) * h),
            principled('forma', c, 0.9), verts=96, rot=(math.pi / 2, 0, 0))


def bed(cx, cy, linen, wood_m):
    box('pat-cadru', (1.7, 2.1, 0.3), (cx, cy, 0.17), wood_m, bevel=0.01)
    box('saltea', (1.62, 2.02, 0.2), (cx, cy, 0.42), fabric('saltea', (0.92, 0.91, 0.88), 200), bevel=0.06, segs=5)
    box('tablie', (1.8, 0.08, 0.95), (cx, cy + 1.08, 0.6), fabric('tablie', (0.74, 0.66, 0.55), 160), bevel=0.035, segs=5)
    box('pilota', (1.72, 1.45, 0.1), (cx, cy - 0.3, 0.55), linen, bevel=0.05, segs=6)
    for sx in (-1, 1):
        box('perna', (0.65, 0.42, 0.16), (cx + sx * 0.4, cy + 0.78, 0.6), linen, bevel=0.07, segs=6,
            rot=(math.radians(-15), 0, 0))


def nightstand(x, y, mat):
    box('noptiera', (0.48, 0.4, 0.5), (x, y, 0.25), mat, bevel=0.006)


# ----------------------------------------------------------------------------- camera

def camera(loc, target, lens=50, fstop=2.8, focus=None, shift=(0, 0)):
    from mathutils import Vector
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.active_object
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    cam.data.sensor_width = 36
    cam.data.shift_x, cam.data.shift_y = shift
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = fstop
    cam.data.dof.focus_distance = focus or d.length
    bpy.context.scene.camera = cam
    return cam


# ----------------------------------------------------------------------------- scenes

def common_mats():
    global BRASS
    BRASS = principled('alama', (0.80, 0.62, 0.36), rough=0.28, metal=1.0)
    return dict(
        brass=BRASS,
        cord=principled('cablu', (0.02, 0.02, 0.02), rough=0.75),
        cord_white=principled('cablu-alb', (0.85, 0.84, 0.82), rough=0.75),
        canopy=principled('rozeta', (0.9, 0.89, 0.86), rough=0.55),
        oak=wood('stejar', (0.64, 0.47, 0.32), (0.46, 0.32, 0.2)),
        oak_light=wood('stejar-deschis', (0.74, 0.6, 0.45), (0.58, 0.44, 0.31), scale=7),
        ceramic=principled('ceramica', (0.82, 0.78, 0.71), rough=0.35, bump=(60, 0.08, 4)),
        clay=principled('lut', (0.62, 0.36, 0.24), rough=0.8, bump=(80, 0.15, 4)),
        leaf=principled('frunza', (0.18, 0.22, 0.13), rough=0.5, sss=0.1),
        stem=principled('tulpina', (0.25, 0.2, 0.14), rough=0.8),
    )


TRIO = [(-0.072 * math.cos(math.radians(a)), 0.072 * math.sin(math.radians(a))) for a in (90, 210, 330)]


def scene_dining(trio=('ribbed', 'twist', 'wave'), color='alb', lit=False, k=2700, landscape=False, single=None):
    sc = reset()
    M = common_mats()
    H = 2.75
    room(height=H, wall_col=(0.84, 0.80, 0.74))
    if lit:
        night_world(0.02)
        soft_fill((0, -2.5, 2.2), (math.radians(70), 0, 0), (3, 1.5), 3, (1, 0.85, 0.7))
    else:
        sun_and_sky(az_deg=18, alt_deg=24, strength=4.8, sky=1.0)
        soft_fill((0.5, -4.2, 1.8), (math.radians(82), 0, 0), (3.5, 2.0), 120)
    tx, ty = 0.0, 0.45
    dining_table(tx, ty, M['oak'])
    for sx in (-0.55, 0.0, 0.55):
        chair(tx + sx, ty + 0.72, -1, M['oak'], fabric('sezut', (0.78, 0.72, 0.62)))
    for sx in (-0.55, 0.55):
        chair(tx + sx, ty - 0.72, 1, M['oak'], fabric('sezut', (0.78, 0.72, 0.62)))
    vase_with_branches(tx + 0.42, ty + 0.05, 0.75, M['ceramic'], M['leaf'], M['stem'], seed=5, scale=0.9, height=0.45)
    lathe('bol', [(0, 0), (0.07, 0.0), (0.12, 0.04), (0.14, 0.07), (0.13, 0.072), (0, 0.02)], M['clay'], loc=(tx - 0.5, ty - 0.05, 0.75))
    sideboard(0.0, 1.78, M['oak_light'], M['oak'])
    lathe('vaza2', [(0, 0), (0.06, 0), (0.09, 0.08), (0.07, 0.24), (0.04, 0.3), (0, 0.3)], M['clay'], loc=(-0.55, 1.75, 0.62))
    lathe('vaza3', [(0, 0), (0.05, 0), (0.055, 0.18), (0.03, 0.2), (0, 0.2)], M['ceramic'], loc=(-0.38, 1.8, 0.62))
    frame_art(0.45, 1.995, 1.45, 0.62, 0.8, [(0.78, 0.6, 0.45), (0.62, 0.66, 0.6), (0.85, 0.78, 0.66)], seed=4)
    rug(tx, ty, 2.8, 2.2, (0.8, 0.76, 0.68))
    zb = 0.75 + 0.62          # lowest sphere ~62 cm above the table
    if single:
        pendant('L', single, tx, ty, zb, H, color, lit, k, cord_mat=M['cord'], brass=M['brass'])
        canopy(tx, ty, H, 0.12, M['canopy'])
    else:
        drops = (0.0, 0.2, 0.4)
        for (dx, dy), kind, dz in zip(TRIO, trio, drops):
            pendant(f'L{kind}', kind, tx + dx, ty + dy, zb + dz, H, color, lit, k, cord_mat=M['cord'], brass=M['brass'])
        canopy(tx, ty, H, 0.23, M['canopy'])
    tgt = (tx, ty, zb + 0.32)
    if landscape:
        camera((1.25, -2.9, 1.55), (tx - 0.1, ty + 0.2, 1.3), lens=35, fstop=3.2, focus=3.55)
    else:
        camera((0.85, -1.75, 1.5), (tx, ty + 0.1, 1.55), lens=45, fstop=2.4, focus=2.45)
    return sc


def scene_living(kind='wave', color='alb', lit=False, k=2700, landscape=False):
    sc = reset()
    M = common_mats()
    H = 2.75
    room(height=H, wall_col=(0.87, 0.84, 0.79))
    if lit:
        night_world(0.02)
        soft_fill((0, -2.5, 2.2), (math.radians(70), 0, 0), (3, 1.5), 5, (1, 0.8, 0.6))
    else:
        sun_and_sky(az_deg=24, alt_deg=30, strength=3.6, sky=0.8)
        soft_fill((0.4, -4.4, 1.8), (math.radians(82), 0, 0), (3.5, 2.0), 70)
    sofa(0.2, 1.38, (0.82, 0.78, 0.7))
    rug(0.1, 0.45, 2.9, 2.0, (0.73, 0.66, 0.56))
    coffee_table(0.1, 0.35, M['oak'])
    lathe('bol', [(0, 0), (0.06, 0.0), (0.11, 0.035), (0.125, 0.06), (0.115, 0.062), (0, 0.02)], M['ceramic'], loc=(0.25, 0.3, 0.395))
    for i, (bx, by) in enumerate([(-0.12, 0.42), (-0.1, 0.45)]):
        box('carte', (0.24, 0.17, 0.03), (bx, by, 0.41 + i * 0.03), principled('carte', [(0.55, 0.32, 0.22), (0.8, 0.76, 0.68)][i], 0.8),
            bevel=0.003, rot=(0, 0, 0.1 * i))
    lathe('ghiveci', [(0, 0), (0.16, 0), (0.2, 0.36), (0.19, 0.37), (0, 0.33)], M['clay'], loc=(-1.75, 1.45, 0))
    vase_with_branches(-1.75, 1.45, 0.25, M['clay'], M['leaf'], M['stem'], seed=11, scale=0.01, height=1.15)
    frame_art(0.25, 1.995, 1.55, 0.9, 0.6, [(0.83, 0.72, 0.58), (0.7, 0.55, 0.47)], seed=7)
    tx, ty = 0.1, 0.35
    if kind == 'trio':
        for (dx, dy), kk, dz in zip(TRIO, ('ribbed', 'twist', 'wave'), (0.0, 0.24, 0.48)):
            pendant(f'L{kk}', kk, tx + dx, ty + dy, 1.42 + dz, H, color, lit, k, cord_mat=M['cord'], brass=M['brass'])
        canopy(tx, ty, H, 0.23, M['canopy'])
    else:
        pendant('L', kind, tx, ty, 1.45, H, color, lit, k, cord_mat=M['cord'], brass=M['brass'])
        canopy(tx, ty, H, 0.12, M['canopy'])
    if landscape:
        camera((0.6, -3.1, 1.35), (tx - 0.1, ty + 0.6, 1.25), lens=32, fstop=3.5, focus=3.4)
    else:
        camera((0.75, -1.55, 1.3), (tx, ty + 0.25, 1.35), lens=48, fstop=2.2, focus=2.05)
    return sc


def scene_bedroom(kind='twist', color='alb', lit=False, k=2700):
    sc = reset()
    M = common_mats()
    H = 2.7
    room(height=H, wall_col=(0.73, 0.55, 0.45))
    if lit:
        night_world(0.02)
        soft_fill((0, -2.5, 2.2), (math.radians(70), 0, 0), (3, 1.5), 4, (1, 0.8, 0.6))
    else:
        sun_and_sky(az_deg=20, alt_deg=22, strength=3.6, sky=0.8)
        soft_fill((0.4, -4.2, 1.8), (math.radians(82), 0, 0), (3.5, 2.0), 70)
    bed(0.25, 0.9, fabric('lenjerie', (0.9, 0.88, 0.84), 220), M['oak'])
    nightstand(-0.9, 1.65, M['oak_light'])
    lathe('vaza', [(0, 0), (0.05, 0), (0.07, 0.1), (0.04, 0.2), (0.0, 0.2)], M['ceramic'], loc=(-0.95, 1.65, 0.5))
    pendant('L', kind, -0.9, 1.55, 1.05, H, color, lit, k, cord_mat=M['cord'], brass=M['brass'])
    canopy(-0.9, 1.55, H, 0.12, M['canopy'])
    camera((0.15, -0.25, 1.25), (-0.85, 1.5, 1.05), lens=42, fstop=2.2, focus=2.05)
    return sc


def scene_studio(kind='twist', color='alb', lit=False, k=2700, backdrop=(0.72, 0.62, 0.50), trio=False, size='m'):
    """Product shot on a seamless warm backdrop, soft window light from the left."""
    sc = reset()
    M = common_mats()
    bg = principled('fundal', backdrop, rough=0.95, spec=0.1)
    # seamless sweep: floor that curves up into the wall
    V, F = [], []
    R, n = 1.0, 24
    prof = [(-4.0, 0.0)] + [(1.5 + R * math.sin(a), R - R * math.cos(a)) for a in np.linspace(0, math.pi / 2, n)] + [(1.5 + R, 6.0)]
    xs = np.linspace(-4, 4, 2)
    for y, z in prof:
        V += [(x, y, z) for x in xs]
    for i in range(len(prof) - 1):
        F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    mesh_obj('fundal', V, F, bg)
    w = bpy.data.worlds.new('studio'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (*backdrop, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.1 if not lit else 0.01
    H = 3.2
    if trio:
        for (dx, dy), kk, dz in zip(TRIO, ('ribbed', 'twist', 'wave'), (0.0, 0.24, 0.48)):
            pendant(f'L{kk}', kk, dx, 1.2 + dy, 0.85 + dz, H, color, lit, k, cord_mat=M['cord'], brass=M['brass'], size=size)
        tgt, dist = (0, 1.2, 1.2), 2.5
    else:
        pendant('L', kind, 0, 1.2, 1.0, H, color, lit, k, cord_mat=M['cord'], brass=M['brass'], size=size)
        tgt, dist = (0, 1.2, 1.1), 1.55
    if lit:
        soft_fill((-1.6, 0.2, 2.0), (0, math.radians(-60), 0), (1.2, 1.2), 25, (1, 0.85, 0.7))
    else:
        # big soft window on the left, a weaker bounce on the right, a little from above
        soft_fill((-2.2, 0.6, 1.6), (0, math.radians(-75), math.radians(-10)), (1.6, 2.2), 190)
        soft_fill((2.4, 0.2, 1.2), (0, math.radians(75), 0), (2, 2), 30)
        soft_fill((0, 1.2, 3.0), (0, 0, 0), (2, 2), 20)
    camera((0.0, tgt[1] - dist, tgt[2] + 0.05), tgt, lens=85, fstop=5.6 if not trio else 6.3, focus=dist)
    return sc


def scene_table(kind='twist', base='galet', base_col=(0.07, 0.07, 0.072), lit=False, backdrop=(0.76, 0.69, 0.60), ring_col=None):
    """A table lamp on a low oak plinth, on the seamless backdrop."""
    sc = scene_studio_base(backdrop, lit)
    M = common_mats()
    z0 = 0.30
    box('plinta', (0.9, 0.5, z0), (0, 1.2, z0 / 2), wood('plinta', (0.66, 0.5, 0.35), (0.5, 0.36, 0.24), scale=6), bevel=0.006)
    lam = principled('soclu', base_col, rough=0.55, spec=0.3)
    tri('soclu', geom.base(base), lam, loc=(0, 1.2, z0))
    tri('inel', geom.ring(), M['brass'], loc=(0, 1.2, z0))
    sh = tri('abajur', geom.shade(kind), pla('abajur-pla', SHADE_COLORS['alb'], lit), loc=(0, 1.2, z0))
    sh.rotation_euler[2] = 0.4
    tri('capac', geom.bottom_plate(base), lam, loc=(0, 1.2, z0)) if False else None
    if lit:
        bpy.ops.object.light_add(type='POINT', location=(0, 1.2, z0 + 0.11))
        L = bpy.context.active_object; L.data.energy = 30; L.data.shadow_soft_size = 0.02; L.data.color = kelvin(2700)
    vase = lathe('vaza', [(0, 0), (0.045, 0), (0.06, 0.07), (0.035, 0.16), (0.022, 0.2), (0.026, 0.21), (0, 0.21)], M['clay'], loc=(0.2, 1.3, z0))
    cyl('carte', 0.001, 0.001, (5, 5, 5), M['clay'])
    box('carte1', (0.2, 0.15, 0.025), (-0.21, 1.16, z0 + 0.0125), principled('carte', (0.78, 0.74, 0.66), 0.85), bevel=0.003, rot=(0, 0, 0.15))
    box('carte2', (0.18, 0.13, 0.02), (-0.2, 1.17, z0 + 0.035), principled('carte2', (0.55, 0.32, 0.22), 0.85), bevel=0.003, rot=(0, 0, -0.05))
    camera((0.0, 1.2 - 1.25, z0 + 0.2), (0, 1.2, z0 + 0.11), lens=85, fstop=5.6, focus=1.25)
    return sc


def scene_studio_base(backdrop, lit):
    sc = reset()
    bg = principled('fundal', backdrop, rough=0.95, spec=0.1)
    V, F = [], []
    R, n = 1.0, 24
    prof = [(-4.0, 0.0)] + [(1.5 + R * math.sin(a), R - R * math.cos(a)) for a in np.linspace(0, math.pi / 2, n)] + [(1.5 + R, 6.0)]
    for y, z in prof:
        V += [(x, y, z) for x in (-4, 4)]
    for i in range(len(prof) - 1):
        F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    mesh_obj('fundal', V, F, bg)
    w = bpy.data.worlds.new('studio'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (*backdrop, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.1 if not lit else 0.01
    if lit:
        soft_fill((-1.6, 0.2, 2.0), (0, math.radians(-60), 0), (1.2, 1.2), 6, (1, 0.85, 0.7))
    else:
        soft_fill((-2.2, 0.6, 1.6), (0, math.radians(-75), math.radians(-10)), (1.6, 2.2), 190)
        soft_fill((2.4, 0.2, 1.2), (0, math.radians(75), 0), (2, 2), 30)
        soft_fill((0, 1.2, 3.0), (0, 0, 0), (2, 2), 20)
    return sc


JOBS = {
    'masa-twist': (scene_table, {'kind': 'twist', 'base': 'galet'}, (1200, 1500)),
    'masa-ribbed': (scene_table, {'kind': 'ribbed', 'base': 'monolit', 'base_col': (0.62, 0.5, 0.32), 'backdrop': (0.64, 0.66, 0.6)}, (1200, 1500)),
    'masa-wave': (scene_table, {'kind': 'wave', 'base': 'con', 'base_col': (0.72, 0.7, 0.66), 'backdrop': (0.74, 0.62, 0.52)}, (1200, 1500)),
    'masa-twist-seara': (scene_table, {'kind': 'twist', 'base': 'galet', 'lit': True, 'backdrop': (0.5, 0.42, 0.34)}, (1200, 1500)),
    # name: (builder, kwargs, (w, h))
    'dining-trio-zi': (scene_dining, {}, (1200, 1500)),
    'dining-trio-seara': (scene_dining, {'lit': True}, (1200, 1500)),
    'dining-ribbed-zi': (scene_dining, {'single': 'ribbed', 'color': 'nisip'}, (1200, 1500)),
    'living-wave-zi': (scene_living, {'kind': 'wave'}, (1200, 1500)),
    'living-trio-zi': (scene_living, {'kind': 'trio', 'color': 'nisip'}, (1200, 1500)),
    'living-trio-seara': (scene_living, {'kind': 'trio', 'color': 'nisip', 'lit': True}, (1200, 1500)),
    'dormitor-twist-zi': (scene_bedroom, {'kind': 'twist', 'color': 'alb'}, (1200, 1500)),
    'dormitor-twist-seara': (scene_bedroom, {'kind': 'twist', 'color': 'alb', 'lit': True}, (1200, 1500)),
    'hero-dining': (scene_dining, {'landscape': True}, (2560, 1440)),
    'hero-dining-mobil': (scene_dining, {}, (1200, 1800)),
    'studio-twist': (scene_studio, {'kind': 'twist'}, (1200, 1500)),
    'studio-ribbed': (scene_studio, {'kind': 'ribbed', 'color': 'nisip', 'backdrop': (0.62, 0.64, 0.58)}, (1200, 1500)),
    'studio-wave': (scene_studio, {'kind': 'wave', 'color': 'gri', 'backdrop': (0.76, 0.66, 0.55)}, (1200, 1500)),
    'studio-trio': (scene_studio, {'trio': True, 'backdrop': (0.70, 0.60, 0.48)}, (1200, 1500)),
    'studio-twist-teracota': (scene_studio, {'kind': 'twist', 'color': 'teracota', 'backdrop': (0.78, 0.72, 0.62)}, (1200, 1500)),
    'studio-twist-seara': (scene_studio, {'kind': 'twist', 'lit': True, 'backdrop': (0.5, 0.42, 0.34)}, (1200, 1500)),
    'k2700': (scene_dining, {'lit': True, 'k': 2700}, (1200, 1500)),
    'k4000': (scene_dining, {'lit': True, 'k': 4000}, (1200, 1500)),
    'k5000': (scene_dining, {'lit': True, 'k': 5000}, (1200, 1500)),
}


def render(name, samples, scale, out=None):
    builder, kw, (w, h) = JOBS[name]
    t = time.time()
    sc = builder(**kw)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = int(scale * 100)
    sc.cycles.samples = samples
    os.makedirs(OUT, exist_ok=True)
    sc.render.filepath = out or os.path.join(OUT, f'{name}.png')
    bpy.ops.render.render(write_still=True)
    print(f'{name}: {time.time() - t:.0f} s -> {sc.render.filepath}', flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('jobs', nargs='*')
    ap.add_argument('--samples', type=int, default=96)
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--out')
    a = ap.parse_args()
    if a.list or not a.jobs:
        print('\n'.join(JOBS))
        sys.exit()
    for j in a.jobs:
        render(j, a.samples, a.scale, a.out if len(a.jobs) == 1 else None)
