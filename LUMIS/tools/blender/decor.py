"""Real-home parts for the interior photographs (foto.py): scanned CC0 furniture and surfaces, simulated cloth,
small things people leave around. Metres, z up, the camera looks towards +y.

Scans come from Poly Haven and ambientCG (CC0), see CREDITS.md; tools/blender/out/cc0 holds them unpacked.
"""
import math
import os

import bpy
import numpy as np
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
CC0 = os.path.join(HERE, 'out', 'cc0')
ACG = os.path.join(HERE, 'out', 'cc0', 'acg')          # ambientCG, 2K
TAU = 2 * math.pi
_mat = {}


def reset():
    _mat.clear()
    _lib.clear()


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def image(path, data=False):
    im = bpy.data.images.load(path, check_existing=True)
    im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
    return im


# ----------------------------------------------------------------------------- surfaces

class Nodes:
    """Small helper to keep node trees readable."""
    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.out = self.t.nodes.new('ShaderNodeOutputMaterial')

    def n(self, kind, **kw):
        x = self.t.nodes.new('ShaderNode' + kind)
        for k, v in kw.items():
            setattr(x, k, v)
        return x

    def link(self, a, b):
        self.t.links.new(a, b)

    def math(self, op, a, b=0.0, c=None):
        x = self.n('Math', operation=op)
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if hasattr(v, 'links'):
                self.link(v, x.inputs[i])
            else:
                x.inputs[i].default_value = v
        return x.outputs[0]

    def mix(self, kind, fac, a, b):
        x = self.n('Mix', data_type='RGBA', blend_type=kind)
        for i, v in ((0, fac), (6, a), (7, b)):
            if hasattr(v, 'links'):
                self.link(v, x.inputs[i])
            else:
                x.inputs[i].default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 else v
        return x.outputs[2]

    def principled(self, **kw):
        b = self.n('BsdfPrincipled')
        for k, v in kw.items():
            s = b.inputs[k.replace('_', ' ')]
            if hasattr(v, 'links'):
                self.link(v, s)
            else:
                s.default_value = (*v, 1) if s.type == 'RGBA' and len(v) == 3 else v
        return b

    def finish(self, shader):
        self.link(shader.outputs[0] if hasattr(shader, 'outputs') else shader, self.out.inputs['Surface'])
        return self.m


def once(name, make):
    if name not in _mat:
        _mat[name] = make()
    return _mat[name]


def tex(n, path, vec, data=False, box=False):
    t = n.n('TexImage')
    t.image = image(path, data)
    if box:
        t.projection, t.projection_blend = 'BOX', 0.15
    n.link(vec, t.inputs['Vector'])
    return t.outputs['Color']


def coords(n, size, box, rot=0.0):
    """UV (already in metres) or object coordinates, divided by the real size of the texture."""
    c = n.n('TexCoord')
    mp = n.n('Mapping')
    mp.inputs['Scale'].default_value = (1 / size, 1 / size, 1 / size)
    mp.inputs['Rotation'].default_value = (rot, 0, 0) if box else (0, 0, rot)
    n.link(c.outputs['Object' if box else 'UV'], mp.inputs['Vector'])
    return mp.outputs[0]


def scan(id, size, tint=None, amount=1.0, rough=None, bump=0.4, box=False, rot=0.0, spec=0.5, sat=1.0, val=1.0, fine=None, name=None, coat=0.0):
    """A scanned surface. `size`: how many metres one repeat covers. `tint`: paint it that colour, keeping the scan's
    variation in proportion `amount`."""
    key = name or f'{id}-{size}-{tint}-{box}-{rot}-{val}-{sat}'

    def make():
        n = Nodes(key)
        v = coords(n, size, box, rot)
        if id.startswith('acg:'):
            d = os.path.join(ACG, id[4:] + '_2K')
            P = {k: f'{d}_{s}.jpg' for k, s in (('base', 'Color'), ('normal', 'Normal'), ('orm', 'Roughness'))}
        else:
            P = {k: os.path.join(CC0, 'tex', f'{id}-{k}.png') for k in ('base', 'normal', 'orm')}
        base = tex(n, P['base'], v, box=box)
        if tint is not None:
            a = np.array(image(P['base']).pixels[:], np.float32).reshape(-1, 4)[:, :3]
            mean = float((np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4) @ [0.21, 0.72, 0.07]).mean())
            bw = n.n('RGBToBW'); n.link(base, bw.inputs[0])
            f = n.math('POWER', n.math('DIVIDE', bw.outputs[0], mean), amount)
            c = n.n('CombineColor')
            for i in range(3):
                n.link(n.math('MULTIPLY', f, tint[i]), c.inputs[i])
            base = c.outputs[0]
        elif sat != 1.0 or val != 1.0:
            h = n.n('HueSaturation'); h.inputs['Saturation'].default_value, h.inputs['Value'].default_value = sat, val
            n.link(base, h.inputs['Color']); base = h.outputs[0]
        ro = tex(n, P['orm'], v, True, box)
        if not id.startswith('acg:'):
            sp = n.n('SeparateColor'); n.link(ro, sp.inputs[0]); ro = sp.outputs[1]
        if rough is not None:
            ro = n.math('ADD', n.math('MULTIPLY', ro, 0.45), rough - 0.25)
        nrm = None
        if box:
            bw = n.n('RGBToBW'); n.link(tex(n, P['base'], v, box=True), bw.inputs[0])
            b = n.n('Bump'); b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = bump, 0.0015
            n.link(bw.outputs[0], b.inputs['Height']); nrm = b.outputs[0]
        else:
            nm = n.n('NormalMap'); nm.inputs['Strength'].default_value = bump
            n.link(tex(n, P['normal'], v, True), nm.inputs['Color']); nrm = nm.outputs[0]
        if fine:                                    # what the scan is too coarse to hold
            ns = n.n('TexNoise'); ns.inputs['Scale'].default_value, ns.inputs['Detail'].default_value = fine[0], 8
            c = n.n('TexCoord'); n.link(c.outputs['Object'], ns.inputs['Vector'])
            b = n.n('Bump'); b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = fine[1], fine[2]
            n.link(ns.outputs[0], b.inputs['Height']); n.link(nrm, b.inputs['Normal']); nrm = b.outputs[0]
        p = n.principled(Base_Color=base, Roughness=ro, Specular_IOR_Level=spec, Coat_Weight=coat, Coat_Roughness=0.25)
        n.link(nrm, p.inputs['Normal'])
        return n.finish(p)
    return once(key, make)


def plaster(hexs, size=1.7, amount=0.9, bump=0.7):
    """Painted plaster: the scan's trowel marks, colour drifting a little over the wall, hand-height scuffs."""
    def make():
        n = Nodes(f'tencuiala-{hexs}')
        v = coords(n, size, False)
        c = n.n('TexCoord')
        a = tex(n, os.path.join(CC0, 'tex', 'wall.plaster-clay-base.png'), v)
        bw = n.n('RGBToBW'); n.link(a, bw.inputs[0])
        big = n.n('TexNoise'); big.inputs['Scale'].default_value, big.inputs['Detail'].default_value = 1.1, 7
        big.inputs['Distortion'].default_value = 0.8
        n.link(c.outputs['Object'], big.inputs['Vector'])
        im = np.array(image(os.path.join(CC0, 'tex', 'wall.plaster-clay-base.png')).pixels[:], np.float32).reshape(-1, 4)[:, :3]
        mean = float((np.where(im <= 0.04045, im / 12.92, ((im + 0.055) / 1.055) ** 2.4) @ [0.21, 0.72, 0.07]).mean())
        f = n.math('POWER', n.math('DIVIDE', bw.outputs[0], mean), amount)
        f = n.math('MULTIPLY', f, n.math('ADD', n.math('MULTIPLY', big.outputs[0], 0.5), 0.75))
        col = n.n('CombineColor')
        t = srgb(hexs)
        for i in range(3):
            n.link(n.math('MULTIPLY', f, t[i]), col.inputs[i])
        nm = n.n('NormalMap'); nm.inputs['Strength'].default_value = bump
        n.link(tex(n, os.path.join(CC0, 'tex', 'wall.plaster-clay-normal.png'), v, True), nm.inputs['Color'])
        ns = n.n('TexNoise'); ns.inputs['Scale'].default_value, ns.inputs['Detail'].default_value = 140, 6
        n.link(c.outputs['Object'], ns.inputs['Vector'])
        b = n.n('Bump'); b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = 0.35, 0.0008
        n.link(ns.outputs[0], b.inputs['Height']); n.link(nm.outputs[0], b.inputs['Normal'])
        ro = n.math('ADD', n.math('MULTIPLY', ns.outputs[0], 0.15), 0.72)
        p = n.principled(Base_Color=col.outputs[0], Roughness=ro, Specular_IOR_Level=0.35)
        n.link(b.outputs[0], p.inputs['Normal'])
        return n.finish(p)
    return once(f'tencuiala-{hexs}', make)


def paint(hexs, rough=0.45, bump=0.12, spec=0.5, coat=0.0, metal=0.0, scale=90):
    """Painted wood, ceramic, plastic, metal: a plain colour whose gloss and surface are never perfectly even."""
    key = f'vopsea-{hexs}-{rough}-{metal}-{coat}-{bump}'

    def make():
        n = Nodes(key)
        c = n.n('TexCoord')
        ns = n.n('TexNoise'); ns.inputs['Scale'].default_value, ns.inputs['Detail'].default_value = scale, 6
        n.link(c.outputs['Object'], ns.inputs['Vector'])
        sm = n.n('TexNoise'); sm.inputs['Scale'].default_value, sm.inputs['Detail'].default_value = 7, 5
        n.link(c.outputs['Object'], sm.inputs['Vector'])
        ro = n.math('ADD', n.math('MULTIPLY', sm.outputs[0], 0.26), max(0.02, rough - 0.13))
        t = srgb(hexs)
        k = n.math('ADD', n.math('MULTIPLY', sm.outputs[0], 0.16), 0.92)
        col = n.n('CombineColor')
        for i in range(3):
            n.link(n.math('MULTIPLY', k, t[i]), col.inputs[i])
        b = n.n('Bump'); b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = bump, 0.0006
        n.link(ns.outputs[0], b.inputs['Height'])
        p = n.principled(Base_Color=col.outputs[0], Roughness=ro, Specular_IOR_Level=spec, Metallic=metal, Coat_Weight=coat, Coat_Roughness=0.08)
        n.link(b.outputs[0], p.inputs['Normal'])
        return n.finish(p)
    return once(key, make)


def linen(hexs, through=0.0, size=0.42, bump=0.8, name='fabric.linen', sheen=0.35, amount=0.8):
    """Woven cloth from the scan; `through` lets the light behind it pass (curtains)."""
    key = f'panza-{hexs}-{through}-{name}-{size}'

    def make():
        n = Nodes(key)
        v = coords(n, size, False)
        P = {k: os.path.join(CC0, 'tex', f'{name}-{k}.png') for k in ('base', 'normal')}
        im = np.array(image(P['base']).pixels[:], np.float32).reshape(-1, 4)[:, :3]
        mean = float((np.where(im <= 0.04045, im / 12.92, ((im + 0.055) / 1.055) ** 2.4) @ [0.21, 0.72, 0.07]).mean())
        bw = n.n('RGBToBW'); n.link(tex(n, P['base'], v), bw.inputs[0])
        f = n.math('POWER', n.math('DIVIDE', bw.outputs[0], mean), amount)
        t = srgb(hexs)
        col = n.n('CombineColor')
        for i in range(3):
            n.link(n.math('MULTIPLY', f, t[i]), col.inputs[i])
        nm = n.n('NormalMap'); nm.inputs['Strength'].default_value = bump
        n.link(tex(n, P['normal'], v, True), nm.inputs['Color'])
        p = n.principled(Base_Color=col.outputs[0], Roughness=0.9, Specular_IOR_Level=0.2, Sheen_Weight=sheen, Sheen_Roughness=0.4)
        n.link(nm.outputs[0], p.inputs['Normal'])
        if not through:
            return n.finish(p)
        tr = n.n('BsdfTranslucent'); n.link(col.outputs[0], tr.inputs['Color']); n.link(nm.outputs[0], tr.inputs['Normal'])
        mx = n.n('MixShader'); mx.inputs[0].default_value = through
        n.link(p.outputs[0], mx.inputs[1]); n.link(tr.outputs[0], mx.inputs[2])
        return n.finish(mx)
    return once(key, make)


def glass(name='sticla', tint=(0.97, 0.985, 0.98), rough=0.0, thin=True):
    """Window pane: lets light and shadow rays straight through, mirrors by angle."""
    def make():
        n = Nodes(name)
        if not thin:
            g = n.n('BsdfGlass'); g.inputs['Color'].default_value = (*tint, 1); g.inputs['IOR'].default_value = 1.45
            t = n.n('BsdfTransparent'); lp = n.n('LightPath'); mx = n.n('MixShader')
            n.link(lp.outputs['Is Shadow Ray'], mx.inputs[0]); n.link(g.outputs[0], mx.inputs[1]); n.link(t.outputs[0], mx.inputs[2])
            return n.finish(mx)
        t, g, f, mx = n.n('BsdfTransparent'), n.n('BsdfAnisotropic'), n.n('Fresnel'), n.n('MixShader')
        t.inputs['Color'].default_value = (*tint, 1)
        g.inputs['Roughness'].default_value = 0.01
        f.inputs['IOR'].default_value = 1.75                 # both faces of a double pane
        ns = n.n('TexNoise'); ns.inputs['Scale'].default_value = 2.2
        b = n.n('Bump'); b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = 0.05, 0.004
        c = n.n('TexCoord'); n.link(c.outputs['Object'], ns.inputs['Vector'])
        n.link(ns.outputs[0], b.inputs['Height']); n.link(b.outputs[0], g.inputs['Normal'])
        n.link(f.outputs[0], mx.inputs[0]); n.link(t.outputs[0], mx.inputs[1]); n.link(g.outputs[0], mx.inputs[2])
        return n.finish(mx)
    return once(name, make)


# ----------------------------------------------------------------------------- meshes

def mesh(name, V, F, m, uv=None, smooth=True, sharp=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(f) for f in F])
    if uv is not None:
        uv = np.asarray(uv, np.float32)
        lay = me.uv_layers.new(name='uv')
        vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi)
        lay.data.foreach_set('uv', (uv[vi] if len(uv) == len(V) else uv).ravel())
    me.materials.append(m)
    me.validate(); me.update()
    if smooth:
        me.shade_smooth()
        if sharp:
            me.set_sharp_from_angle(angle=math.radians(sharp))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def panel(p0, u, v, m, holes=(), name='perete'):
    """A flat wall piece from p0 along u and v (vectors in metres), UV in metres, with rectangular holes (u0, u1, v0, v1)."""
    p0, u, v = map(np.asarray, (p0, u, v))
    U, Vv = float(np.linalg.norm(u)), float(np.linalg.norm(v))
    A = sorted({0.0, U, *[h[0] for h in holes], *[h[1] for h in holes]})
    B = sorted({0.0, Vv, *[h[2] for h in holes], *[h[3] for h in holes]})
    P = [p0 + u / U * a + v / Vv * b for a in A for b in B]
    uv = [(a, b) for a in A for b in B]
    F = []
    for i in range(len(A) - 1):
        for j in range(len(B) - 1):
            ma, mb = (A[i] + A[i + 1]) / 2, (B[j] + B[j + 1]) / 2
            if not any(h[0] < ma < h[1] and h[2] < mb < h[3] for h in holes):
                k = len(B)
                F.append((i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1))
    return mesh(name, P, F, m, uv=uv, smooth=False)


def block(size, loc, m, bevel=0.003, rot=(0, 0, 0), segs=3, name='bloc', wear=0.0):
    """A bevelled box; UV in metres on every face, grain along the longest side."""
    x, y, z = (s / 2 for s in size)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)], [],
                   [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location, ob.rotation_euler = loc, rot
    if bevel:
        b = ob.modifiers.new('b', 'BEVEL'); b.width, b.segments, b.limit_method = min(bevel, min(size) * 0.45), segs, 'NONE'
        b.harden_normals = True
        ob = apply(ob)
    me = ob.data
    ax = int(np.argmax(size))
    lay = me.uv_layers.active or me.uv_layers.new(name='uv')
    for poly in me.polygons:
        k = int(np.argmax(np.abs(poly.normal)))
        o = [i for i in range(3) if i != k]
        if ax in o:
            o.sort(key=lambda i: i != ax)
        for li in poly.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            lay.data[li].uv = (c[o[0]] + k * 0.37 + loc[0], c[o[1]] + k * 0.61 + loc[1])
    me.shade_smooth()
    return ob


def apply(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    ob.modifiers.clear()
    old, ob.data = ob.data, me
    if old.users == 0:
        bpy.data.meshes.remove(old)
    return ob


def lathe(prof, m, loc, n=96, name='strung', uvsize=None):
    """Turned on a wheel: profile [(r, z)] from bottom to top. Orientation is fixed afterwards."""
    prof = [(max(r, 0), z) for r, z in prof]
    k = len(prof)
    V, F, UV = [], [], []
    L = np.concatenate([[0], np.cumsum([math.dist(prof[i], prof[i + 1]) for i in range(k - 1)])])
    R = max(p[0] for p in prof)
    for i in range(n + 1):
        a = TAU * i / n
        for (r, z), l in zip(prof, L):
            V.append((r * math.cos(a), r * math.sin(a), z)); UV.append((a * R, l))
    for i in range(n):
        for j in range(k - 1):
            q = [i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1]
            if prof[j][0] == 0: q = [q[0], q[2], q[3]]
            elif prof[j + 1][0] == 0: q = [q[0], q[1], q[2]]
            F.append(q)
    ob = mesh(name, V, F, m, uv=UV)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()
    ob.data.shade_smooth(); ob.data.set_sharp_from_angle(angle=math.radians(50))
    ob.location = loc
    return ob


def rounded(pts, it=3):
    """Chaikin: soft corners for profiles."""
    p = [np.asarray(q, float) for q in pts]
    for _ in range(it):
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]):
            q += [a * 0.75 + b * 0.25, a * 0.25 + b * 0.75]
        p = q + [p[-1]]
    return [tuple(x) for x in p]


def wire(pts, r, m, name='cablu', smooth=True):
    """A cable or a twig through the points."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = '3D', r, 4, 16
    sp = cu.splines.new('NURBS' if smooth else 'POLY')
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (*q[:3], 1); p.radius = q[3] if len(q) > 3 else 1
    if smooth:
        sp.use_endpoint_u, sp.order_u = True, 4
    cu.materials.append(m)
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ----------------------------------------------------------------------------- scanned furniture

_lib = {}


def model(id, x=0, y=0, z=0, rot=0, scale=1.0, look=None, pick=None, tilt=(0, 0)):
    """A scanned model with its origin at the centre of its footprint. `look(material)` may retouch its materials."""
    if id not in _lib:
        before, mats = set(bpy.data.objects), set(bpy.data.materials)
        bpy.ops.import_scene.gltf(filepath=os.path.join(CC0, id + '.glb'))
        new = [o for o in bpy.data.objects if o not in before]
        me = []
        for o in new:
            if o.type == 'MESH':
                w = o.matrix_world.copy(); o.parent = None; o.matrix_world = w
                bpy.context.view_layer.update()
                o.data.transform(o.matrix_world); o.matrix_world.identity()
                me.append(o)
        for o in new:
            if o not in me:
                bpy.data.objects.remove(o)
        for o in me:
            bpy.context.scene.collection.objects.unlink(o) if o.name in bpy.context.scene.collection.objects else None
        _lib[id] = [o.data for o in me]
        for m in set(bpy.data.materials) - mats:
            if look:
                look(m)
    root = bpy.data.objects.new(id, None)
    bpy.context.scene.collection.objects.link(root)
    root.location, root.rotation_euler, root.scale = (x, y, z), (math.radians(tilt[0]), math.radians(tilt[1]), math.radians(rot)), (scale,) * 3
    obs = []
    for i, d in enumerate(_lib[id]):
        if pick is not None and i not in pick:
            continue
        o = bpy.data.objects.new(f'{id}-{i}', d)
        bpy.context.scene.collection.objects.link(o)
        o.parent = root
        obs.append(o)
    root['parts'] = len(obs)
    return root, obs


def tune(sat=1.0, val=1.0, rough=0.0, tint=None):
    """Retouch for scanned models: base colour and gloss."""
    def f(m):
        nt = m.node_tree
        for b in [x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED']:
            s = b.inputs['Base Color']
            if s.links:
                src = s.links[0].from_socket
                h = nt.nodes.new('ShaderNodeHueSaturation')
                h.inputs['Saturation'].default_value, h.inputs['Value'].default_value = sat, val
                nt.links.new(src, h.inputs['Color'])
                o = h.outputs[0]
                if tint:
                    x = nt.nodes.new('ShaderNodeMix'); x.data_type, x.blend_type = 'RGBA', 'MULTIPLY'
                    x.inputs[0].default_value = 1; x.inputs[7].default_value = (*tint, 1)
                    nt.links.new(o, x.inputs[6]); o = x.outputs[2]
                nt.links.new(o, s)
            if rough:
                r = b.inputs['Roughness']
                if r.links:
                    a = nt.nodes.new('ShaderNodeMath'); a.operation, a.use_clamp = 'ADD', True
                    a.inputs[1].default_value = rough
                    nt.links.new(r.links[0].from_socket, a.inputs[0]); nt.links.new(a.outputs[0], r)
    return f


# ----------------------------------------------------------------------------- cloth

def settle(ob, frames, colliders=(), mass=0.25, bend=0.6, stiff=18, pin=None, quality=7, selfc=False, dist=0.004, air=1.0, friction=8):
    """Let a piece of cloth fall and crease under its own weight; returns the settled mesh."""
    sc = bpy.context.scene
    for c in colliders:
        if not any(m.type == 'COLLISION' for m in c.modifiers):
            c.modifiers.new('col', 'COLLISION')
        c.collision.thickness_outer, c.collision.cloth_friction = dist, friction
    m = ob.modifiers.new('panza', 'CLOTH')
    s, c = m.settings, m.collision_settings
    s.quality, s.mass, s.air_damping = quality, mass, air
    s.tension_stiffness = s.compression_stiffness = stiff
    s.shear_stiffness, s.bending_stiffness = stiff * 0.4, bend
    s.tension_damping = s.compression_damping = 5
    c.distance_min, c.use_self_collision, c.self_distance_min = dist, selfc, dist
    c.collision_quality = 3
    if pin:
        s.vertex_group_mass = pin
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    sc.frame_start, sc.frame_end = 1, frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    ob.modifiers.clear()
    ob.data = me
    sc.frame_set(1)
    for c in colliders:
        for x in [x for x in c.modifiers if x.type == 'COLLISION']:
            c.modifiers.remove(x)
    return ob


def sheet(w, h, nx, ny, m, name='panza', at=(0, 0, 0), jitter=0.0, seed=0, plane='xy'):
    rng = np.random.default_rng(seed)
    V, UV = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            a, b = w * (i / nx - 0.5), h * (j / ny - 0.5)
            d = rng.normal(0, jitter)
            V.append((at[0] + a, at[1] + b, at[2] + d) if plane == 'xy' else (at[0] + a, at[1] + d, at[2] + b))
            UV.append((a, b))
    F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    return mesh(name, V, F, m, uv=UV)


def thicken(ob, t, sub=1):
    if sub:
        s = ob.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = sub
    d = ob.modifiers.new('t', 'SOLIDIFY'); d.thickness, d.offset = t, 0
    apply(ob)
    ob.data.shade_smooth()
    return ob


def drapes(x0, x1, y, z0, z1, m, folds=7, seed=0, full=2.0, depth=0.055, frames=45):
    """A curtain gathered on its rail and left to hang: pleats from the gathering, creases from the simulation."""
    rng = np.random.default_rng(seed)
    w, h = (x1 - x0) * full, z1 - z0
    nx, ny = folds * 16, int(h / 0.03)
    ob = sheet(w, h, nx, ny, m, 'perdea', plane='xz')
    ph = np.cumsum(rng.uniform(0.65, 1.35, nx + 1)); ph = ph / ph[-1] * folds * TAU
    am = np.interp(np.linspace(0, folds, nx + 1), np.arange(folds + 1), rng.uniform(0.7, 1.25, folds + 1))
    g = ob.vertex_groups.new(name='sus')
    for j in range(ny + 1):
        t = j / ny
        for i in range(nx + 1):
            v = ob.data.vertices[j * (nx + 1) + i]
            k = 0.75 + 0.25 * t
            v.co = (x0 + (x1 - x0) * (i / nx) + 0.010 * math.sin(ph[i] * 2 + j * 0.05), y + depth * am[i] * k * math.sin(ph[i] + 0.25 * math.sin(3 * t)) + rng.normal(0, 0.0006), z0 + h * t)
        if t > 0.985:
            g.add([j * (nx + 1) + i for i in range(nx + 1)], 1.0, 'ADD')
    settle(ob, frames, pin='sus', bend=0.35, stiff=12, mass=0.22, air=2.0)
    return thicken(ob, 0.0009)


# ----------------------------------------------------------------------------- small things

def cup(x, y, z, m, coffee=True, rot=0.0, saucer=True, s=1.0):
    r = 0.041 * s
    if saucer:
        lathe(rounded([(0, 0.004), (0.026, 0.0), (0.03, 0.001), (0.055, 0.008), (0.075, 0.0165), (0.0765, 0.018), (0.075, 0.0185), (0.05, 0.0105), (0.028, 0.0055), (0, 0.0055)], 2), m, (x, y, z))
        z += 0.0052
    lathe(rounded([(0, 0.0), (0.022, 0.0), (0.0235, 0.003), (0.028, 0.012), (r - 0.002, 0.036), (r, 0.058), (r + 0.0006, 0.066), (r - 0.0008, 0.0672), (r - 0.0028, 0.066), (r - 0.0034, 0.056), (r - 0.0055, 0.034), (0.024, 0.012), (0, 0.0075)], 2), m, (x, y, z))
    a = math.radians(rot)
    P = [(r - 0.003, 0.056), (r + 0.016, 0.060), (r + 0.026, 0.047), (r + 0.022, 0.030), (r + 0.006, 0.020), (0.030, 0.0185)]
    wire([(x + p * math.cos(a), y + p * math.sin(a), z + q) for p, q in P], 0.0036, m, 'toarta')
    if coffee:
        lathe([(0, 0.0545), (r - 0.0036, 0.0545), (r - 0.0033, 0.0552)], once('cafea', lambda: _liquid('cafea', (0.030, 0.012, 0.005))), (x, y, z), 64)


def _liquid(name, c):
    n = Nodes(name)
    return n.finish(n.principled(Base_Color=c, Roughness=0.06, Specular_IOR_Level=0.6))


def tumbler(x, y, z, water=0.6, r=0.034, h=0.095):
    g = glass('sticla-pahar', (0.93, 0.955, 0.955))
    lathe([(0, 0), (r * 0.86, 0), (r * 0.9, 0.002), (r, h - 0.001), (r - 0.0008, h), (r - 0.0016, h - 0.001), (r * 0.9 - 0.0018, 0.008), (0, 0.007)], g, (x, y, z))
    if water:
        w = h * water
        rr = r * (0.9 + 0.1 * water) - 0.0022
        lathe([(0, 0.0074), (r * 0.9 - 0.0021, 0.0083), (rr, w), (0, w)], g, (x, y, z))


def volumes(x, y, z, picks, tints, rot=0.0, seed=1):
    """Scanned books lying in a pile, spines a little out of line."""
    rng = np.random.default_rng(seed)
    base = _lib.get('decor.books') or (model('decor.books', pick=[]), _lib['decor.books'])[1]
    top = z
    for k, t in zip(picks, tints):
        d = base[k].copy()
        co = np.empty(len(d.vertices) * 3, np.float32); d.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        lo, hi = co.min(0), co.max(0)
        co -= (lo + hi) / 2
        co = co[:, [2, 1, 0]] * [1, 1, -1]                    # thickness (x) becomes the height
        th = hi[0] - lo[0]
        d.vertices.foreach_set('co', co.astype(np.float32).ravel()); d.update()
        if t:
            m0 = d.materials[0]
            key = f'carte-{t}'
            if key not in _mat:
                m = m0.copy(); tune(sat=0.0, val=2.6, tint=srgb(t))(m); _mat[key] = m
            d.materials[0] = _mat[key]
        o = bpy.data.objects.new('carte', d)
        bpy.context.scene.collection.objects.link(o)
        o.location = (x + rng.uniform(-0.008, 0.008), y + rng.uniform(-0.008, 0.008), top + th / 2)
        o.rotation_euler = (0, 0, rot + rng.uniform(-0.12, 0.12) + (math.pi if k % 2 else 0))
        top += th
    return top


def napkin(x, y, z, m, table, size=0.36, rot=0.5, seed=0, lift=0.10):
    """A linen napkin dropped on the table: it keeps the creases of its fold and of the hand."""
    n = 48
    ob = sheet(size, size, n, n, m, 'servet')
    rng = np.random.default_rng(seed)
    co = np.array([v.co[:] for v in ob.data.vertices])
    a, b = co[:, 0] / size, co[:, 1] / size
    k = rng.uniform(0, TAU, 6)
    co[:, 2] = 0.5 * lift * (np.sin(5.3 * a + k[0]) * np.cos(4.1 * b + k[1]) + 0.6 * np.sin(9 * a - 6 * b + k[2]) + 0.35 * np.sin(13 * b + 8 * a + k[3])) * 0.35 + lift
    co[:, 0] *= 0.70 + 0.09 * np.sin(6 * b + k[4]); co[:, 1] *= 0.76 + 0.09 * np.sin(5 * a + k[5])
    c, s = math.cos(rot), math.sin(rot)
    X = co[:, 0] * c - co[:, 1] * s + x; Y = co[:, 0] * s + co[:, 1] * c + y
    ob.data.vertices.foreach_set('co', np.stack([X, Y, co[:, 2] + z], -1).astype(np.float32).ravel()); ob.data.update()
    settle(ob, 34, [table], mass=0.12, bend=0.25, stiff=20, quality=8, selfc=True, dist=0.0022, air=1.0, friction=60)
    return thicken(ob, 0.0011)


def socket_plate(x, y, z, axis='y', m=None, n=1, face=-1):
    """A European wall socket, slightly glossy white plastic."""
    m = m or paint('#E9E6DF', 0.28, 0.03)
    dark = paint('#141414', 0.6)
    for i in range(n):
        cx = x + i * 0.071
        block((0.0805, 0.011, 0.0805), (cx, y + face * 0.0055, z), m, 0.0035)
        for r0, r1, d in ((0.0195, 0.0225, 0.0115),):
            o = lathe([(0, 0.0004), (r0, 0.0004), (r0, 0.0016), (r1, 0.0016), (r1, 0.0)], m, (cx, y + face * 0.0112, z))
            o.rotation_euler = (math.radians(90), 0, 0)
        o = lathe([(0, 0.0), (0.0195, 0.0)], paint('#D8D5CD', 0.35, 0.03), (cx, y + face * 0.0118, z)); o.rotation_euler = (math.radians(90), 0, 0)
        for s in (-1, 1):
            o = lathe([(0, 0.0), (0.0026, 0.0)], dark, (cx + s * 0.0095, y + face * 0.0121, z), 24); o.rotation_euler = (math.radians(90), 0, 0)


def twigs(x, y, z, n=7, h=0.62, seed=0, m=None, lean=0.28, buds=None, r=0.0021):
    """Bare or budding branches, as cut in the garden."""
    rng = np.random.default_rng(seed)
    m = m or paint('#3A2A1E', 0.8, 0.8)
    for _ in range(n):
        a, L = rng.uniform(0, TAU), h * rng.uniform(0.7, 1.1)
        d = np.array([math.cos(a) * lean * rng.uniform(0.4, 1.2), math.sin(a) * lean * rng.uniform(0.4, 1.2), 1.0]); d /= np.linalg.norm(d)

        def grow(p, d, L, r, depth):
            pts, q = [], np.array(p, float)
            k = max(4, min(26, int(L / 0.05)))
            for i in range(k + 1):
                pts.append((*q, 1 - 0.65 * i / k))
                d = d + rng.normal(0, 0.09, 3) + np.array([0, 0, 0.02]); d /= np.linalg.norm(d)
                q = q + d * L / k
                if depth < 2 and i > k * 0.3 and rng.random() < (0.55 if depth == 0 else 0.35):
                    s = np.cross(d, rng.normal(0, 1, 3)); s /= np.linalg.norm(s)
                    grow(q, (d * 0.75 + s * 0.65) / 1.0, L * rng.uniform(0.25, 0.45), r * 0.6, depth + 1)
                if buds is not None and depth > 0 and rng.random() < 0.8:
                    b = bud(buds, rng); b.location = q; b.rotation_euler = tuple(rng.uniform(0, TAU, 3)); b.scale = (rng.uniform(0.7, 1.3),) * 3
            wire(pts, r, m, 'creanga')
        grow((x + rng.normal(0, 0.006), y + rng.normal(0, 0.006), z), d, L, r, 0)


def bud(m, rng):
    k = f'mugur-{m.name}'
    if k not in bpy.data.meshes:
        o = lathe(rounded([(0, -0.007), (0.0035, -0.004), (0.0045, 0.001), (0.0025, 0.007), (0, 0.009)], 2), m, (0, 0, 0), 14)
        o.data.name = k
        d = o.data; bpy.data.objects.remove(o)
        d.use_fake_user = True
    o = bpy.data.objects.new('mugur', bpy.data.meshes[k])
    bpy.context.scene.collection.objects.link(o)
    return o


def pear(x, y, z, m, tilt=0.2, rot=0.0, s=1.0, rest=True):
    o = lathe(rounded([(0, 0.004), (0.012, 0), (0.030, 0.012), (0.036, 0.034), (0.027, 0.062), (0.015, 0.084), (0.009, 0.092), (0, 0.090)], 3), m, (x, y, z), 48)
    o.rotation_euler, o.scale = (tilt, 0, rot), (s, s * 0.97, s)
    if rest:                                         # lying or standing: it touches what it lies on
        bpy.context.view_layer.update()
        o.location.z += z - min((o.matrix_world @ v.co).z for v in o.data.vertices) - 0.0006
    wire([(0, 0, 0.088), (0.002, 0, 0.098), (0.006, 0.001, 0.106)], 0.0013, paint('#3B2A1A', 0.8), 'codita').parent = o
    return o


def pear_skin():
    def make():
        n = Nodes('para')
        c = n.n('TexCoord')
        a, b = n.n('TexNoise'), n.n('TexNoise')
        a.inputs['Scale'].default_value, b.inputs['Scale'].default_value, b.inputs['Detail'].default_value = 14, 420, 2
        for t in (a, b):
            n.link(c.outputs['Object'], t.inputs['Vector'])
        col = n.mix('MIX', n.math('MULTIPLY', a.outputs[0], 0.9), (0.34, 0.27, 0.045), (0.36, 0.15, 0.03))
        spot = n.math('GREATER_THAN', b.outputs[0], 0.66)
        col = n.mix('MIX', n.math('MULTIPLY', spot, 0.55), col, (0.16, 0.08, 0.03))
        return n.finish(n.principled(Base_Color=col, Roughness=0.42, Subsurface_Weight=0.12, Subsurface_Radius=(0.008, 0.004, 0.001)))
    return once('para', make)


def pillow(w, d, m, loc, rot=(0, 0, 0), puff=0.42, seed=0, frames=34, on=None):
    """A real pillow case blown up and left to crease along its seams."""
    n, k = 40, int(40 * d / w)
    V, UV, F = [], [], []
    for s in (1, -1):
        for j in range(k + 1):
            for i in range(n + 1):
                a, b = i / n - 0.5, j / k - 0.5
                edge = min(0.5 - abs(a), 0.5 - abs(b))
                V.append((a * w, b * d, s * (0.012 * min(1, edge * 18)))); UV.append((a * w + (0.7 if s < 0 else 0), b * d))
    m0 = (n + 1) * (k + 1)
    for j in range(k):
        for i in range(n):
            q = j * (n + 1) + i
            F.append((q, q + 1, q + n + 2, q + n + 1))
            F.append((m0 + q, m0 + q + n + 1, m0 + q + n + 2, m0 + q + 1))
    ob = mesh('perna', V, F, m, uv=UV)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0004)
    bm.to_mesh(ob.data); bm.free()
    rng = np.random.default_rng(seed)
    for v in ob.data.vertices:
        v.co.z += rng.normal(0, 0.0022)
    c = ob.modifiers.new('panza', 'CLOTH'); s = c.settings
    s.quality, s.mass, s.use_pressure, s.uniform_pressure_force = 6, 0.25, True, puff * 9
    s.tension_stiffness = s.compression_stiffness = 14; s.shear_stiffness, s.bending_stiffness = 4, 0.35
    s.effector_weights.gravity = 0.0
    s.shrink_min = -0.09
    sc = bpy.context.scene
    c.point_cache.frame_start, c.point_cache.frame_end, sc.frame_start, sc.frame_end = 1, frames, 1, frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    apply(ob); sc.frame_set(1)
    x = ob.modifiers.new('s', 'SUBSURF'); x.levels = x.render_levels = 1
    apply(ob); ob.data.shade_smooth()
    ob.location, ob.rotation_euler = loc, rot
    if on is not None:                                # its lowest edge sinks a little into what it stands on
        bpy.context.view_layer.update()
        ob.location.z += on - 0.012 - min((ob.matrix_world @ v.co).z for v in ob.data.vertices)
    return ob


def bed_cover(x0, x1, y0, y1, z, m, body, drop=0.30, seed=0, frames=60, turn=0.30, bulge=0.17):
    """A duvet thrown over the mattress: it falls over the sides and bunches up where somebody pushed it."""
    rng = np.random.default_rng(seed)
    w, d = x1 - x0 + 2 * drop, y1 - y0 + drop
    nx, ny = int(w / 0.026), int(d / 0.026)
    ob = sheet(w, d, nx, ny, m, 'plapuma')
    co = np.array([v.co[:] for v in ob.data.vertices])
    X, Y = co[:, 0] + (x0 + x1) / 2, co[:, 1] + (y0 + y1) / 2 - drop / 2
    k = rng.uniform(0, TAU, 8)
    wr = (np.sin(7 * X + 2.2 * np.sin(3 * Y + k[0]) + k[1]) + 0.7 * np.sin(11 * Y - 5 * X + k[2]) + 0.5 * np.sin(17 * X + 9 * Y + k[3]))
    Z = z + 0.12 + bulge * 0.35 * wr
    X += 0.02 * np.sin(6 * Y + k[4]); Y += 0.03 * np.sin(5 * X + k[5])
    # pushed together a little, so there is cloth to spare for folds
    X = (x0 + x1) / 2 + (X - (x0 + x1) / 2) * 0.90
    Y = y1 - (y1 - Y) * (0.93 + 0.03 * np.sin(3.1 * X + k[6]))
    ob.data.vertices.foreach_set('co', np.stack([X, Y, Z], -1).astype(np.float32).ravel()); ob.data.update()
    settle(ob, frames, [body], mass=0.35, bend=1.4, stiff=16, quality=7, selfc=False, dist=0.006, air=1.5, friction=14)
    t = ob.modifiers.new('t', 'SOLIDIFY'); t.thickness, t.offset = 0.022, 1
    s = ob.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = 1
    apply(ob); ob.data.shade_smooth()
    return ob


def blanket(w, h, m, colliders, at, rot=(0, 0, 0), seed=0, frames=60, thick=0.004, n=60):
    """A throw left over the arm or the back of a chair."""
    ob = sheet(w, h, n, int(n * h / w), m, 'pled', jitter=0.001, seed=seed)
    ob.data.transform(Euler(rot).to_matrix().to_4x4())
    for v in ob.data.vertices:
        v.co += Vector(at)
    settle(ob, frames, colliders, mass=0.4, bend=1.2, stiff=16, quality=7, dist=0.006, air=1.2, friction=30)
    return thicken(ob, thick)


def one_mesh(obs, name='corp'):
    """Copies of scanned parts joined into one hidden collider for the cloth."""
    import bmesh
    bm = bmesh.new()
    bpy.context.view_layer.update()
    for o in obs:
        me = o.data.copy(); me.transform(o.matrix_world); bm.from_mesh(me); bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.hide_render = True
    return ob


def shelf_books(x0, x1, y, z, seed=0, tints=None, gap=0.0):
    """A row of scanned volumes standing on a shelf, spines out, a few leaning."""
    rng = np.random.default_rng(seed)
    if 'decor.books' not in _lib:
        model('decor.books', pick=[])
    base = _lib['decor.books']
    tints = tints or ['#7A3B2C', '#31475A', '#B9AB90', '#4C5A46', '#8C7A5A', '#2E2A28', '#A8762E', '#C9BFA9', '#5C2F2A']
    x = x0
    while x < x1 - 0.03:
        d = base[int(rng.integers(len(base)))].copy()
        co = np.empty(len(d.vertices) * 3, np.float32); d.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        lo, hi = co.min(0), co.max(0)
        s = np.array([rng.uniform(0.75, 1.5), rng.uniform(0.85, 1.05), rng.uniform(0.78, 1.08)])
        co = (co - [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]) * s
        d.vertices.foreach_set('co', co.astype(np.float32).ravel()); d.update()
        th = float((hi[0] - lo[0]) * s[0])
        t = tints[int(rng.integers(len(tints)))]
        key = f'carte-{t}'
        if key not in _mat:
            m = base[0].materials[0].copy(); tune(sat=0.0, val=2.4, tint=srgb(t))(m); _mat[key] = m
        d.materials[0] = _mat[key]
        o = bpy.data.objects.new('carte', d)
        bpy.context.scene.collection.objects.link(o)
        lean = 0.0 if rng.random() < 0.88 else rng.uniform(0.06, 0.16)
        o.location, o.rotation_euler = (x + th / 2, y + rng.uniform(-0.012, 0.012), z), (0, lean, math.pi)
        x += th + 0.0012 + (0.03 if lean else 0) + (gap if rng.random() < 0.15 else 0)


def framed(id, x, y, z, w, h, photo, crop, rot=180):
    """A scanned frame on the wall with a photograph of our own choice (CC0) behind its glass."""
    model(id, x, y, z, rot=rot)
    def make():
        n = Nodes(f'foto-{photo}-{crop}')
        c, mp, t = n.n('TexCoord'), n.n('Mapping'), n.n('TexImage')
        t.image = image(os.path.join(CC0, 'hdri', photo + '.hdr'), True); t.image.colorspace_settings.name = 'Linear Rec.709'
        mp.inputs['Location'].default_value = (crop[0], crop[2], 0)
        mp.inputs['Scale'].default_value = (crop[1] - crop[0], crop[3] - crop[2], 1)
        n.link(c.outputs['UV'], mp.inputs[0]); n.link(mp.outputs[0], t.inputs[0])
        bw = n.n('RGBToBW'); n.link(t.outputs[0], bw.inputs[0])
        v = n.math('MULTIPLY', n.math('POWER', bw.outputs[0], 1.25), 0.62)
        g = n.n('CombineColor')
        for i, k in enumerate((1.0, 0.95, 0.86)):
            n.link(n.math('MINIMUM', n.math('MULTIPLY', v, k), 0.8), g.inputs[i])
        return n.finish(n.principled(Base_Color=g.outputs[0], Roughness=0.12, Specular_IOR_Level=0.5))
    m = once(f'foto-{photo}-{crop}', make)
    zc = z + 0.25
    mesh('foto', [(x - w / 2, y - 0.019, zc - h / 2), (x + w / 2, y - 0.019, zc - h / 2), (x + w / 2, y - 0.019, zc + h / 2), (x - w / 2, y - 0.019, zc + h / 2)], [(0, 1, 2, 3)], m, uv=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
