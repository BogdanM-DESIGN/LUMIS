"""Materials and pieces for the LUMIS house at dusk (casa.py): limewash, timber, linen, walls with real
openings, furniture, plants, and the LUMIS lamps built from the CAD code. Metres, z up."""
import math
import os
import sys

import numpy as np
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scena as S  # noqa: E402

lustra, geom, ROOT = S.lustra, S.geom, S.ROOT
MM = 0.001
TAU = 2 * math.pi
H = 2.8                                      # interior height
SHADE_NTH, SHADE_NZ, SHADE_NI = 400, 88, 8   # the browser builds the same grid (js/casa/shades.js)


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


# ----------------------------------------------------------------------------- materials

_mats = {}


def mat(name, make, kind='bake', **extra):
    """One material per name; `kind` tells the browser how to draw it:
    bake (lightmap), gloss (lightmap + live reflections), metal, live, glass, shade."""
    if name not in _mats:
        m = make()
        m.name = name
        m['kind'] = kind
        for k, v in extra.items():
            m[k] = v
        _mats[name] = m
    return _mats[name]


def _new(name, rough, spec):
    m = bpy.data.materials.new(name)
    nt, out = S.nodes(m)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Roughness'].default_value = rough
    p.inputs['Specular IOR Level'].default_value = spec
    tc = nt.nodes.new('ShaderNodeTexCoord')
    return m, nt, out, p, tc.outputs['Object']


def _noise(nt, vec, scale, detail=5, rough=0.5, distort=0.0):
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = rough
    n.inputs['Distortion'].default_value = distort
    nt.links.new(vec, n.inputs['Vector'])
    return n.outputs[0]


def _bump(nt, h, p, strength, distance):
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = strength
    b.inputs['Distance'].default_value = distance
    nt.links.new(h, b.inputs['Height'])
    nt.links.new(b.outputs['Normal'], p.inputs['Normal'])


def _ramp(nt, fac, a, ca, b, cb):
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = a, (*ca, 1)
    r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = b, (*cb, 1)
    nt.links.new(fac, r.inputs['Fac'])
    return r.outputs['Color']


def limewash(hexs, contrast=0.16):
    """Brushed lime plaster: cloudy tone changes on a slightly uneven surface."""
    def make():
        c = np.array(srgb(hexs))
        m, nt, out, p, vec = _new('var', 0.95, 0.15)
        lo, hi = c * (1 - contrast * 1.5), np.minimum(1, c * (1 + contrast * 1.6) + 0.006)
        nt.links.new(_ramp(nt, _noise(nt, vec, 1.7, 9, 0.66, 1.4), 0.32, lo, 0.70, hi), p.inputs['Base Color'])
        _bump(nt, _noise(nt, vec, 14, 5), p, 0.35, 0.012)
        nt.links.new(p.outputs[0], out.inputs['Surface'])
        return m
    return make


def timber(light, dark, along='X', planks=False, rough=0.5):
    """Straight-grained wood: long streaks along one axis, optional floor boards."""
    def make():
        m, nt, out, p, vec = _new('lemn', rough, 0.35)
        br = None
        if planks:
            br = nt.nodes.new('ShaderNodeTexBrick')
            for k, v in (('Scale', 1.0), ('Mortar Size', 0.0022), ('Brick Width', 2.1), ('Row Height', 0.17)):
                br.inputs[k].default_value = v
            br.inputs['Color1'].default_value = (0, 0, 0, 1)
            br.inputs['Color2'].default_value = (1, 1, 1, 1)
            br.inputs['Mortar'].default_value = (0.5, 0.5, 0.5, 1)
            br.offset = 0.41
            nt.links.new(vec, br.inputs['Vector'])
            sh = nt.nodes.new('ShaderNodeVectorMath'); sh.operation = 'MULTIPLY_ADD'   # each board: other grain
            nt.links.new(br.outputs['Color'], sh.inputs[0])
            sh.inputs[1].default_value = (3.7, 9.1, 0)
            nt.links.new(vec, sh.inputs[2])
            vec = sh.outputs[0]
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = {'X': (0.55, 11, 11), 'Y': (11, 0.55, 11), 'Z': (11, 11, 0.55)}[along]
        nt.links.new(vec, mp.inputs['Vector'])
        col = _ramp(nt, _noise(nt, mp.outputs[0], 2.0, 7, 0.62, 0.5), 0.34, dark, 0.68, light)
        if planks:
            tone = nt.nodes.new('ShaderNodeMapRange')
            tone.inputs['To Min'].default_value, tone.inputs['To Max'].default_value = 0.72, 1.18
            nt.links.new(br.outputs['Color'], tone.inputs['Value'])
            mul = nt.nodes.new('ShaderNodeVectorMath'); mul.operation = 'SCALE'
            nt.links.new(col, mul.inputs[0]); nt.links.new(tone.outputs[0], mul.inputs['Scale'])
            gap = nt.nodes.new('ShaderNodeMix'); gap.data_type = 'RGBA'
            nt.links.new(br.outputs['Fac'], gap.inputs['Factor'])
            nt.links.new(mul.outputs[0], gap.inputs['A'])
            gap.inputs['B'].default_value = (*[c * 0.18 for c in dark], 1)
            col = gap.outputs['Result']
        nt.links.new(col, p.inputs['Base Color'])
        nt.links.new(p.outputs[0], out.inputs['Surface'])
        return m
    return make


def cloth(hexs, translucent=0.0, weave=420):
    def make():
        c = srgb(hexs)
        m, nt, out, p, vec = _new('textil', 0.95, 0.1)
        p.inputs['Base Color'].default_value = (*c, 1)
        _bump(nt, _noise(nt, vec, weave, 3), p, 0.3, 0.002)
        surf = p.outputs[0]
        if translucent:
            tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); tr.inputs['Color'].default_value = (*c, 1)
            mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = translucent
            nt.links.new(p.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
            surf = mx.outputs[0]
        nt.links.new(surf, out.inputs['Surface'])
        return m
    return make


def plain(hexs, rough=0.8, bump=None):
    return lambda: S.principled('mat', srgb(hexs), rough=rough, spec=0.2, bump=bump)


def flat(rgb, rough=0.8, metal=0.0):
    return lambda: S.principled('mat', rgb, rough=rough, metal=metal)


def materials():
    """The house's shared materials."""
    wal, wal_d = (0.235, 0.125, 0.066), (0.075, 0.038, 0.022)
    oak, oak_d = (0.42, 0.27, 0.15), (0.22, 0.125, 0.065)
    return dict(
        floor=mat('parchet', timber((0.30, 0.175, 0.095), (0.115, 0.062, 0.034), planks=True), 'gloss', rough=0.30),
        ceiling=mat('tavan', limewash('#BDB4A4', 0.05)),
        walnut=mat('nuc', timber(wal, wal_d), 'gloss', rough=0.36),
        walnut_z=mat('nuc-z', timber(wal, wal_d, along='Z')),
        oak=mat('stejar', timber(oak, oak_d), 'gloss', rough=0.34),
        oak_z=mat('stejar-z', timber(oak, oak_d, along='Z')),
        frame=mat('toc', plain('#1C1B1A', 0.5)),
        linen=mat('in', cloth('#D6CAB5')),
        linen_white=mat('in-alb', cloth('#E4DCCD')),
        sheer=mat('voal', cloth('#DDD6C8', translucent=0.55, weave=700)),
        rug=mat('covor', cloth('#8C7A62', weave=160)),
        opal=mat('ceramica', plain('#E3DACB', 0.4, (60, 0.08, 4))),
        clay=mat('lut', plain('#8E4E34', 0.85, (70, 0.2, 4))),
        ink=mat('ceramica-albastra', plain('#27364F', 0.5, (60, 0.1, 4))),
        paper=mat('hartie', plain('#D9CFBC', 0.9)),
        brass=mat('alama', flat((0.80, 0.58, 0.29), 0.28, 1.0), 'metal', rough=0.28),
        steel=mat('otel', flat((0.045, 0.045, 0.05), 0.4), 'metal', rough=0.42),
        cord=mat('cablu', flat((0.018, 0.017, 0.016), 0.8), 'live'),
        leaf=mat('frunza', flat((0.055, 0.085, 0.045), 0.6), 'live'),
        stem=mat('ram', flat((0.07, 0.045, 0.03), 0.8), 'live'),
        glass=mat('sticla', flat((0.9, 0.95, 1), 0.05), 'glass'),
        lamp_brass=mat('lampa-alama', flat((0.80, 0.58, 0.29), 0.28, 1.0), 'skip'),      # drawn live: these parts swing
        lamp_cord=mat('lampa-cablu', flat((0.018, 0.017, 0.016), 0.8), 'skip'),
        facade=mat('fatada', limewash('#8B867B', 0.10)),
        soffit=mat('streasina', timber((0.36, 0.21, 0.115), (0.17, 0.09, 0.05), along='Y')),
        stone=mat('piatra', plain('#77736B', 0.9, (6, 0.4, 7))),
        lawn=mat('gazon', lambda: S.principled('g', (0.020, 0.034, 0.016), rough=1, bump=(30, 0.9, 6))),
    )


# ----------------------------------------------------------------------------- meshes

def add_mesh(name, V, F, m, smooth=True, uv=None, sharp=40):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F])
    me.update()
    if smooth:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(sharp))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(m)
    if uv is not None:
        layer = me.uv_layers.new(name='lightmap')
        vi = np.empty(len(me.loops), dtype=np.int32)
        me.loops.foreach_get('vertex_index', vi)
        layer.data.foreach_set('uv', np.asarray(uv, dtype=np.float32)[vi].reshape(-1))
    return ob


def box(size, loc, m, bevel=0.004, rot=0.0, segs=3, rx=0.0, ry=0.0):
    """Bevelled box whose flat faces stay flat (hardened normals)."""
    x, y, z = (s / 2 for s in size)
    V = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    ob = add_mesh('cutie', V, F, m, smooth=False)
    ob.location = loc
    ob.rotation_euler = (rx, ry, rot)
    if bevel:
        ob.data.shade_smooth()
        b = ob.modifiers.new('b', 'BEVEL')
        b.width = min(bevel, 0.49 * min(size))
        b.segments = segs
        b.limit_method = 'NONE'
        b.harden_normals = True
    return ob


def lathe(prof, m, loc, n=72):
    """Revolve a (r, z) profile. Given in either direction; the surface always faces outwards."""
    prof = np.asarray(prof, float)
    q = np.concatenate([prof, prof[:1]])
    if (q[:-1, 0] * q[1:, 1] - q[1:, 0] * q[:-1, 1]).sum() < 0:
        prof = prof[::-1]
    th = np.linspace(0, TAU, n, endpoint=False)
    V = [(r * math.cos(t), r * math.sin(t), z) for r, z in prof for t in th]
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
         for i in range(len(prof) - 1) for j in range(n)]
    ob = add_mesh('strung', V, F, m)
    ob.location = loc
    return ob


def soft(pts, it=3):
    """Round a (r, z) profile by corner cutting."""
    p = [np.array(q, float) for q in pts]
    for _ in range(it):
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]):
            q += [a * 0.75 + b * 0.25, a * 0.25 + b * 0.75]
        q.append(p[-1])
        p = q
    return p


def rod(r, h, loc, m, n=20, r2=None, rot=(0, 0, 0)):
    ob = lathe([(0, -h / 2), (r, -h / 2), (r2 or r, h / 2), (0, h / 2)], m, loc, n)
    ob.rotation_euler = rot
    return ob


def arc_panel(r, a0, a1, z0, z1, thick, m, bevel=0.02, seg=28, rise=0.0, segs=4):
    """A curved panel around the origin (chair backs). `rise` lifts the middle of the top edge."""
    A = np.linspace(math.radians(a0), math.radians(a1), seg + 1)
    V, F = [], []
    for i, a in enumerate(A):
        top = z1 + rise * math.sin(math.pi * i / seg) ** 1.2
        V += [(rr * math.cos(a), rr * math.sin(a), z) for rr, z in ((r, z0), (r + thick, z0), (r + thick, top), (r, top))]
    for i in range(seg):
        for k in range(4):
            a, b = i * 4 + k, i * 4 + (k + 1) % 4
            F.append((a, a + 4, b + 4, b))
    F += [(0, 1, 2, 3), tuple(seg * 4 + k for k in (3, 2, 1, 0))]
    ob = add_mesh('arc', V, F, m)
    b = ob.modifiers.new('b', 'BEVEL')
    b.width, b.segments, b.limit_method, b.angle_limit, b.harden_normals = bevel, segs, 'ANGLE', math.radians(50), True
    return ob


def cushion(size, loc, m, rot=(0, 0, 0), power=3.2, wrinkle=0.006, seed=0, n=40):
    """A filled cushion: full in the middle, pinched seams, a few soft wrinkles."""
    rng = np.random.default_rng(seed)
    a, b, c = (s / 2 for s in size)
    u = np.linspace(-1, 1, n)
    U, W = np.meshgrid(u, u, indexing='ij')
    prof = ((1 - np.abs(U) ** power) * (1 - np.abs(W) ** power)).clip(0) ** 0.42
    ph = rng.uniform(0, TAU, 6)
    wr = sum(np.sin((3 + 2 * i) * (U * math.cos(ph[i]) + W * math.sin(ph[i])) * 2.1 + ph[-1 - i]) for i in range(4)) / 4
    pinch = 1 - 0.05 * (np.abs(U) ** 6 * (1 - np.abs(W) ** 4) + np.abs(W) ** 6 * (1 - np.abs(U) ** 4))
    X, Y = U * a * pinch, W * b * pinch
    up = np.stack([X, Y, c * prof + wrinkle * wr * prof], -1).reshape(-1, 3)
    dn = np.stack([X, Y, -0.8 * c * prof + wrinkle * wr * prof], -1).reshape(-1, 3)
    # map: the two halves side by side, in metres
    UV = np.concatenate([np.stack([U.ravel() * a, W.ravel() * b], -1), np.stack([U.ravel() * a + 2.4 * a + 50, W.ravel() * b], -1)])
    N, F = n * n, []
    for i in range(n - 1):
        for j in range(n - 1):
            q = i * n + j
            F += [(q, q + n, q + n + 1, q + 1), (N + q, N + q + 1, N + q + n + 1, N + q + n)]
    ob = add_mesh('perna', np.concatenate([up, dn]), F, m, sharp=180, uv=UV)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def turn(parts, x, y, rot):
    from mathutils import Matrix
    T = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rot, 4, 'Z')
    bpy.context.view_layer.update()
    for p in parts:
        p.matrix_world = T @ p.matrix_world


# ----------------------------------------------------------------------------- walls, windows, curtains

def wall(axis, c, sign, a0, a1, m, holes=(), depth=0.08, z1=H + 0.05, reveal=None):
    """A wall skin in the plane axis = c, facing `sign`, from a0 to a1, with rectangular openings
    (a0, a1, z0, z1) and their reveals, `depth` deep, going away from the side it faces."""
    A = sorted({a0, a1, *[h[0] for h in holes], *[h[1] for h in holes]})
    Z = sorted({0.0, z1, *[h[2] for h in holes], *[h[3] for h in holes]})
    P = (lambda a, z, d=0.0: (c - sign * d, a, z)) if axis == 'x' else (lambda a, z, d=0.0: (a, c - sign * d, z))
    idx = {(a, z): i for i, (a, z) in enumerate((a, z) for a in A for z in Z)}
    V, F = [P(a, z) for a in A for z in Z], []
    flip = (axis == 'x') == (sign > 0)
    for i in range(len(A) - 1):
        for k in range(len(Z) - 1):
            ma, mz = (A[i] + A[i + 1]) / 2, (Z[k] + Z[k + 1]) / 2
            if any(h[0] < ma < h[1] and h[2] < mz < h[3] for h in holes):
                continue
            q = [idx[(A[i], Z[k])], idx[(A[i + 1], Z[k])], idx[(A[i + 1], Z[k + 1])], idx[(A[i], Z[k + 1])]]
            F.append(q if flip else q[::-1])
    add_mesh('zid', V, F, m, smooth=False)
    V, F = [], []
    for h in holes:
        loop = [(h[0], h[2]), (h[1], h[2]), (h[1], h[3]), (h[0], h[3])]
        for e in range(4):
            if e == 0 and h[2] <= 0.001:
                continue
            (aa, za), (ab, zb) = loop[e], loop[(e + 1) % 4]
            b, q = len(V), [P(aa, za), P(ab, zb), P(ab, zb, depth), P(aa, za, depth)]
            V += q
            # the reveal faces the middle of its opening
            q, mid = np.array(q, float), np.array(P((h[0] + h[1]) / 2, (h[2] + h[3]) / 2), float)
            out = np.dot(np.cross(q[1] - q[0], q[2] - q[1]), mid - q.mean(0)) > 0
            F.append((b, b + 1, b + 2, b + 3) if out else (b + 3, b + 2, b + 1, b))
    if F:
        add_mesh('glaf', V, F, reveal or m, smooth=False)


def window(axis, c, a0, a1, z0, z1, MT, nv=2, bar=0.72):
    """Slim dark frame and a pane (the pane is drawn only in the browser)."""
    P = (lambda a, z: (c, a, z)) if axis == 'x' else (lambda a, z: (a, c, z))
    Sz = (lambda a, z: (0.055, a, z)) if axis == 'x' else (lambda a, z: (a, 0.055, z))
    w, h = a1 - a0, z1 - z0
    for i in range(nv + 1):
        t = 0.05 if i in (0, nv) else 0.032
        a = a0 + w * i / nv + (t / 2 if i == 0 else -t / 2 if i == nv else 0)
        box(Sz(t, h), P(a, (z0 + z1) / 2), MT['frame'], segs=1)
    for z, t in ((z0 + 0.025, 0.05), (z1 - 0.025, 0.05), *([(z0 + h * bar, 0.032)] if bar else [])):
        box(Sz(w - 0.1, t), P((a0 + a1) / 2, z), MT['frame'], segs=1)
    add_mesh('geam', [P(a0, z0), P(a1, z0), P(a1, z1), P(a0, z1)], [(0, 1, 2, 3)], MT['glass'], smooth=False)


def curtain(axis, c, a0, a1, z0, z1, m, folds=9, depth=0.045, seed=0):
    rng = np.random.default_rng(seed)
    n, k = folds * 14, 16
    ph = np.cumsum(rng.uniform(0.7, 1.3, n)) / n * folds * TAU
    amp = depth * rng.uniform(0.75, 1.2)
    V, F, UV = [], [], []
    for j in range(k + 1):
        t = j / k
        for i in range(n):
            UV.append((1.5 * (a1 - a0) * i / (n - 1), (z1 - z0) * t))
            a = a0 + (a1 - a0) * (0.5 + (i / (n - 1) - 0.5) * (1 - 0.10 * math.sin(math.pi * t)))
            d = amp * math.sin(ph[i]) * (0.55 + 0.45 * (1 - t)) + 0.012 * math.sin(ph[i] * 0.37 + 5 * t)
            z = z0 + (z1 - z0) * t
            V.append((c + d, a, z) if axis == 'x' else (a, c + d, z))
    for j in range(k):
        for i in range(n - 1):
            q = j * n + i
            F.append((q, q + 1, q + n + 1, q + n))
    add_mesh('perdea', V, F, m, sharp=180, uv=UV)


# ----------------------------------------------------------------------------- plants

def tube(SV, SF, pts, r0, r1, ring=6):
    off = len(SV)
    for i, p in enumerate(pts):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        d = d / (np.linalg.norm(d) + 1e-9)
        u = np.cross(d, [0.3, 0.9, 0.1]); u /= np.linalg.norm(u)
        v = np.cross(d, u)
        r = r0 + (r1 - r0) * i / (len(pts) - 1)
        SV += [p + r * (u * math.cos(TAU * k / ring) + v * math.sin(TAU * k / ring)) for k in range(ring)]
    for i in range(len(pts) - 1):
        for k in range(ring):
            a, b = off + i * ring + k, off + i * ring + (k + 1) % ring
            SF.append((a, b, b + ring, a + ring))


def branches(loc, MT, seed, count=6, height=0.8, lean=0.45, leaf=0.07):
    """Olive-like branches: curved stems with paired leaves."""
    rng = np.random.default_rng(seed)
    SV, SF, LV, LF = [], [], [], []
    base = np.array(loc, float)

    def add_leaf(p, dirv, size):
        dirv = dirv / np.linalg.norm(dirv)
        side = np.cross(dirv, [0, 0, 1.0]); side /= (np.linalg.norm(side) + 1e-9)
        up = np.cross(side, dirv)
        off, n = len(LV), 5
        for i in range(n + 1):
            t = i / n
            w = size * 0.17 * math.sin(math.pi * min(1, t * 0.96 + 0.02)) ** 0.8
            c = p + dirv * size * t + up * size * (0.10 * math.sin(math.pi * t) - 0.16 * t * t)
            LV.extend([c - side * w, c + side * w])
        LF.extend((off + 2 * i, off + 2 * i + 1, off + 2 * i + 3, off + 2 * i + 2) for i in range(n))

    for i in range(count):
        ang = TAU * i / count + rng.uniform(-0.5, 0.5)
        L, ln = height * rng.uniform(0.65, 1.1), lean * rng.uniform(0.5, 1.2)
        d0 = np.array([math.cos(ang), math.sin(ang), 0])
        pts = [base + d0 * ln * L * t ** 1.5 + np.array([0, 0, L * t * (1 - 0.22 * t * ln)])
               + 0.012 * L * np.array([math.sin(7 * t + i), math.cos(6 * t + 2 * i), 0]) for t in np.linspace(0, 1, 14)]
        tube(SV, SF, pts, 0.0035 * height ** 0.5, 0.0012)
        for t in np.linspace(0.28, 1, int(11 + 9 * L)):
            j = min(int(t * 13), 12)
            p, d = pts[j] + (pts[j + 1] - pts[j]) * (t * 13 - j), pts[j + 1] - pts[j]
            d = d / np.linalg.norm(d)
            for sgn in (-1, 1):
                if rng.random() < 0.18:
                    continue
                s = np.cross(d, [rng.uniform(-.4, .4), rng.uniform(-.4, .4), 1]); s /= np.linalg.norm(s)
                add_leaf(p, d * 0.6 + s * sgn * rng.uniform(.6, 1.1) + np.array([0, 0, rng.uniform(-.25, .25)]), leaf * rng.uniform(.7, 1.15))
    add_mesh('ramuri', SV, SF, MT['stem'], sharp=180)
    add_mesh('frunze', LV, LF, MT['leaf'], sharp=180)


def leaf_cloud(pts, size, m, rng):
    """Many small leaf quads: a ragged, see-through silhouette instead of a ball."""
    n = len(pts)
    a = rng.normal(size=(n, 3)); a /= np.linalg.norm(a, axis=1, keepdims=True)
    b = np.cross(a, rng.normal(size=(n, 3))); b /= np.linalg.norm(b, axis=1, keepdims=True)
    s = size * rng.uniform(0.6, 1.3, (n, 1))
    V = np.stack([pts - a * s, pts + b * s * 0.42, pts + a * s, pts - b * s * 0.42], 1).reshape(-1, 3)
    add_mesh('coroana', V, [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)], m, smooth=False)


def tree(x, y, h, s, seed, MT, m):
    rng = np.random.default_rng(seed)
    tips, SV, SF = [], [], []

    def limb(p, d, L, r, depth):
        pts = [p]
        for _ in range(5):
            d = d + rng.normal(0, 0.10, 3); d = d / np.linalg.norm(d)
            pts.append(pts[-1] + d * L / 5)
        tube(SV, SF, pts, r, r * 0.55, ring=5)
        if depth == 0:
            tips.append(pts[-1] + rng.normal(0, 0.34 * s, (16, 3)))
            return
        for _ in range(3 if depth > 1 else 4):
            nd = d + rng.normal(0, 0.62, 3) + np.array([0, 0, 0.12])
            limb(pts[-1], nd / np.linalg.norm(nd), L * rng.uniform(0.55, 0.78), r * 0.55, depth - 1)
    limb(np.array([x, y, -0.1]), np.array([0.02, 0.01, 1.0]), h * 0.34, 0.13 * s, 3)
    add_mesh('trunchi', SV, SF, MT['stem'], smooth=False)
    leaf_cloud(np.concatenate(tips), 0.21 * s, m, rng)


def hedge(axis, c, a0, a1, h, m, seed):
    rng = np.random.default_rng(seed)
    n = int((a1 - a0) * 80)
    a, o, z = rng.uniform(a0, a1, n), c + rng.normal(0, 0.28, n), rng.uniform(-0.1, h, n)
    leaf_cloud(np.stack([a, o, z] if axis == 'y' else [o, a, z], -1), 0.13, m, rng)
    box((a1 - a0, 0.5, h - 0.1) if axis == 'y' else (0.5, a1 - a0, h - 0.1),
        ((a0 + a1) / 2, c, (h - 0.1) / 2 - 0.1) if axis == 'y' else (c, (a0 + a1) / 2, (h - 0.1) / 2 - 0.1), m, bevel=0.1, segs=2)


def grasses(m, x0, x1, y, gap, seed=3):
    rng = np.random.default_rng(seed)
    V, F = [], []
    for _ in range(1500):
        x = rng.uniform(x0, x1)
        if gap[0] < x < gap[1]:
            continue
        yy, h, a, w, b = y - abs(rng.normal(0, 0.28)), rng.uniform(0.18, 0.55), rng.uniform(0, TAU), 0.006, len(V)
        dx, dy, nx, ny = 0.28 * h * math.cos(a), 0.28 * h * math.sin(a), -math.sin(a) * w, math.cos(a) * w
        V += [(x - nx, yy - ny, -.1), (x + nx, yy + ny, -.1), (x + dx * .4 - nx * .7, yy + dy * .4 - ny * .7, -.1 + h * .6),
              (x + dx * .4 + nx * .7, yy + dy * .4 + ny * .7, -.1 + h * .6), (x + dx, yy + dy, -.1 + h)]
        F += [(b, b + 1, b + 3, b + 2), (b + 2, b + 3, b + 4)]
    add_mesh('ierburi', V, F, m, smooth=False)


# ----------------------------------------------------------------------------- furniture and small things

BOOK_COLS = ['#5E2723', '#A89878', '#27403A', '#80602E', '#26304A', '#BFB39C', '#3B3A3A', '#7C4A34', '#8B8F93', '#1F2A24']


def book_mat(rng):
    c = BOOK_COLS[rng.integers(len(BOOK_COLS))]
    return mat(f'carte-{c}', plain(c, 0.8))


def books(x, y, z, n, seed, MT, rot=0.0):
    """A stack of books lying flat; returns the height of the top."""
    rng = np.random.default_rng(seed)
    for _ in range(n):
        w, d, t = rng.uniform(0.19, 0.27), rng.uniform(0.14, 0.19), rng.uniform(0.018, 0.034)
        m, r = book_mat(rng), rot + rng.uniform(-0.14, 0.14)
        box((w, d, 0.0035), (x, y, z + 0.00175), m, bevel=0.001, rot=r, segs=1)
        box((w - 0.008, d - 0.008, t - 0.007), (x, y, z + t / 2), MT['paper'], bevel=0, rot=r)
        box((w, d, 0.0035), (x, y, z + t - 0.00175), m, bevel=0.001, rot=r, segs=1)
        box((0.004, d, t), (x - w / 2 * math.cos(r), y - w / 2 * math.sin(r), z + t / 2), m, bevel=0.001, rot=r, segs=1)
        z += t
    return z


def row_of_books(x0, x1, y, z, seed, h=(0.17, 0.27)):
    """Upright books between x0 and x1, spines towards -y."""
    rng = np.random.default_rng(seed)
    x = x0
    while x < x1 - 0.02:
        t = rng.uniform(0.016, 0.045)
        if x + t > x1:
            break
        if rng.random() < 0.05:
            x += rng.uniform(0.04, 0.12)
            continue
        hh, dd = rng.uniform(*h), rng.uniform(0.13, 0.19)
        tilt = rng.uniform(0.05, 0.16) if rng.random() < 0.06 else 0
        box((t, dd, hh), (x + t / 2 + tilt * hh / 2, y + dd / 2, z + hh / 2), book_mat(rng), bevel=0.0025, segs=1, ry=tilt)
        x += t + 0.0008 + tilt * hh


def tub_chair(x, y, rot, MT, m=None, accent='#A4742B'):
    """Lounge chair with a curved back that rises in the middle."""
    m = m or MT['linen']
    parts = [
        arc_panel(0.335, -22, 202, 0.20, 0.60, 0.085, m, bevel=0.036, rise=0.17, seg=40, segs=5),
        lathe(soft([(0, 0.20), (0.34, 0.20), (0.345, 0.34), (0, 0.34)], 2), m, (0, 0, 0)),
        lathe(soft([(0, 0.335), (0.30, 0.335), (0.335, 0.37), (0.325, 0.45), (0.22, 0.475), (0, 0.48)], 3), m, (0, -0.01, 0)),
        cushion((0.42, 0.34, 0.15), (0.0, 0.225, 0.60), mat(f'perna-{accent}', cloth(accent)), rot=(math.radians(68), 0, 0), seed=4),
    ]
    for a in (35, 145, 215, 325):
        parts.append(rod(0.013, 0.21, (0.27 * math.cos(math.radians(a)), 0.27 * math.sin(math.radians(a)), 0.102), MT['walnut_z'], 14, 0.019))
    turn(parts, x, y, rot)


def dining_chair(x, y, rot, MT):
    """Round tapered legs, a woven-linen seat, a bent top rail (its back is towards +y)."""
    parts = [lathe(soft([(0, 0.425), (0.20, 0.425), (0.225, 0.44), (0.215, 0.462), (0, 0.472)], 2), MT['linen'], (0, 0, 0), 48)]
    for a, tall in ((40, True), (140, True), (218, False), (322, False)):
        hh = 0.73 if tall else 0.43
        parts.append(rod(0.011, hh, (0.201 * math.cos(math.radians(a)), 0.201 * math.sin(math.radians(a)), hh / 2), MT['oak_z'], 14, 0.015))
    parts.append(arc_panel(0.195, 14, 166, 0.665, 0.745, 0.021, MT['oak'], bevel=0.009, seg=30, rise=0.018, segs=3))
    turn(parts, x, y, rot)


def plate(x, y, z, r, m):
    lathe([(0, 0), (r * .6, 0), (r, 0.018), (r * .985, 0.021), (r * .6, 0.006), (0, 0.006)], m, (x, y, z))


def cup(x, y, z, m):
    lathe([(0, 0), (0.030, 0), (0.037, 0.010), (0.039, 0.075), (0.036, 0.077), (0.034, 0.012), (0, 0.008)], m, (x, y, z), 48)


def pear(x, y, z, m, tilt=0.0):
    p = soft([(0, 0), (0.03, 0.002), (0.041, 0.03), (0.033, 0.06), (0.016, 0.085), (0.008, 0.1), (0, 0.101)], 3)
    ob = lathe(p, m, (x, y, z), 32)
    ob.rotation_euler = (tilt, tilt * 0.6, 0)
    rod(0.0016, 0.022, (x + math.sin(tilt * .6) * .1, y - math.sin(tilt) * .1, z + 0.108), mat('codita', plain('#2A1C12')), 6)


def duvet(x0, x1, y0, y1, z, m, seed=2, drop=0.34):
    """A linen duvet: flat on top, draped over both sides and the foot, with long soft folds."""
    rng = np.random.default_rng(seed)
    nu, nv = 140, 140
    W, L = x1 - x0, y1 - y0
    ph = rng.uniform(0, TAU, 12)

    def roll(s, r=0.055):                 # arc length past the edge -> (outwards, downwards)
        if s <= 0:
            return 0.0, 0.0
        q = r * math.pi / 2
        return (r * math.sin(s / r), r * (1 - math.cos(s / r))) if s < q else (r + 0.03 * (s - q), r + (s - q))
    V, UV = [], []
    for v in np.linspace(-drop, L, nv):
        for u in np.linspace(-drop, W + drop, nu):
            UV.append((u, v))
            ox, dx = roll(max(-u, u - W))
            oy, dy = roll(-v)
            px, py, pz = x0 + min(max(u, 0), W) + (ox if u > W else -ox), y0 + max(v, 0) - oy, z - max(dx, dy)
            a, b = u / W, v / L
            fold = 0.011 * math.sin(9 * a + 3.5 * b + ph[0]) * math.sin(4 * b + ph[1]) + 0.008 * math.sin(17 * a - 6 * b + ph[2]) * math.sin(5 * a + ph[3]) \
                + 0.006 * math.sin(26 * b + 4 * math.sin(5 * a + ph[4]) + ph[5]) * (0.4 + 0.6 * math.sin(3 * a + ph[6]) ** 2)
            hang = max(dx, dy)
            if hang > 0.03:
                w, s = min(1, hang / 0.12), v if dx > dy else u
                f = 0.018 * w * math.sin(s * 21 + ph[7] + 2 * math.sin(s * 5 + ph[8]))
                if dx > dy:
                    px += f * (1 if u > W else -1)
                else:
                    py -= f
                fold *= 1 - w
            V.append((px, py, pz + fold))
    add_mesh('pilota', V, [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)], m, sharp=180, uv=UV)


# ----------------------------------------------------------------------------- LUMIS lamps, from the CAD code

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


def shade_material(name, litho=None):
    """White PLA, 1.6 mm: matte outside, lets light through. On the lithophane the wall thickness, and so
    the light that passes, follows the photo."""
    def make():
        m = bpy.data.materials.new('pla')
        nt, out = S.nodes(m)
        c = (0.88, 0.86, 0.82, 1)
        d = nt.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs['Color'].default_value = c
        tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); tr.inputs['Color'].default_value = c
        mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.55
        nt.links.new(d.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs['Surface'])
        if litho is not None:
            im = bpy.data.images.new('litho', litho.shape[1], litho.shape[0], float_buffer=True)
            im.colorspace_settings.name = 'Non-Color'
            px = np.ones((*litho.shape, 4), np.float32); px[..., :3] = np.flipud(litho)[..., None]
            im.pixels.foreach_set(px.ravel())
            tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = im
            at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'litho'
            nt.links.new(at.outputs['Vector'], tx.inputs['Vector'])
            nt.links.new(tx.outputs['Color'], tr.inputs['Color'])
        return m
    return mat(name, make, 'shade')


def photo_transmission():
    """Light passed by each point of the sample lithophane, from the same map the print uses (0..1)."""
    import litofanie as L
    from PIL import Image
    v = np.asarray(L.litho_map(Image.open(os.path.join(ROOT, 'lampa', 'mostra', 'pisica.png')), 'front'), dtype=np.float32)
    return 0.04 + 0.96 * (v / 255.0) ** 1.3


class Lamps:
    """All lamps of one room share one shade atlas: one tile per lamp, side by side."""
    def __init__(self, rid, count):
        self.rid, self.count, self.items, self.lights = rid, count, [], []

    def _shade(self, V, F, UV, m, loc, spin):
        i = len(self.items)
        U = UV.copy()
        U[:, 0] = (i + 0.004 + U[:, 0] * 0.992) / self.count
        ob = add_mesh(f'{self.rid}-abajur-{i}', V, F, m, uv=U, sharp=180)
        ob.location, ob.rotation_euler = loc, (0, 0, spin)
        return ob

    def _light(self, p, watts, r):
        ld = bpy.data.lights.new(f'{self.rid}-bec', 'POINT')
        ld.energy, ld.shadow_soft_size, ld.color = watts, r, (1, 1, 1)     # white: the colour comes in the browser
        ob = bpy.data.objects.new(ld.name, ld)
        ob.location = p
        bpy.context.scene.collection.objects.link(ob)
        self.lights.append(ob)

    def pendant(self, kind, x, y, z, watts, MT, size='m', spin=0.6, rose=None, ceiling=H):
        self._shade(*shade_grid(kind, size=size), shade_material('pla-alb'), (x, y, z), spin)
        P, (t0, t1) = lustra.P, lustra.theta_range()
        h = P['sizes'][size] * (math.cos(t0) - math.cos(t1)) * MM
        t = P['collar']['thickness'] * MM
        r = (P['top_opening_r'] * lustra.scale_of(size) + P['collar']['flange']) * MM
        lathe([(0.021, 0), (0.021, t), (r - 0.0012, t), (r, t - 0.0012), (r, 0), (0.021, 0)], MT['lamp_brass'], (x, y, z + h), 96)
        lathe([(0, 0.045), (0.0165, 0.045), (0.0205, 0.040), (0.0205, -0.055), (0, -0.055)], MT['lamp_cord'], (x, y, z + h + 0.012), 40)
        top = z + h + 0.055
        rod(0.0031, ceiling - top, (x, y, (ceiling + top) / 2), MT['lamp_cord'], 10)
        cz = z + h * 0.5
        self._light((x, y, cz), watts, 0.028)
        self.items.append(dict(type='sfera', kind=kind, size=size, pos=[x, y, z], spin=spin, light=[x, y, cz], watts=watts, h=h, r=r, ceiling=ceiling))
        if rose:
            lathe([(0, 0), (rose[1], 0), (rose[1], 0.024), (0, 0.024)], rose[0], (x, y, ceiling - 0.024), 96)

    def table(self, kind, base, x, y, z, watts, MT, spin=0.4, base_mat=None, litho=None):
        V, F, UV = shade_grid(kind, table=True)
        ob = self._shade(V, F, UV, shade_material('pla-foto', litho) if litho is not None else shade_material('pla-alb'), (x, y, z), spin)
        if litho is not None:             # the photo's own map; as in lampa/litofanie.py the side at 270 degrees is u = 0.5
            at = ob.data.attributes.new('litho', 'FLOAT_VECTOR', 'POINT')
            n, rows = SHADE_NTH + 1, SHADE_NZ + SHADE_NI
            up = np.repeat(np.concatenate([np.linspace(0, 1, SHADE_NZ), np.linspace(1, 0, SHADE_NI)]), n)
            at.data.foreach_set('vector', np.stack([UV[:, 0] - 0.25, up, np.zeros(n * rows)], -1).astype(np.float32).ravel())
        prof = np.asarray(geom.base_profile(base), float) * MM
        lathe(np.concatenate([[[0, prof[0][1]]], prof, [[0, prof[-1][1]]]]), base_mat or MT['frame'], (x, y, z), 128)
        r = geom.plinth_r(base) * MM
        lathe([(0, 0), (r, 0), (r, 0.006), (0, 0.006)], MT['cord'], (x, y, z), 64)
        lo, hi = geom.ring().bounds * MM
        rr = hi[0]
        lathe([(rr - 0.006, hi[2]), (rr - 0.0008, hi[2]), (rr, hi[2] - 0.0008), (rr, lo[2] + 0.0008), (rr - 0.0008, lo[2]), (rr - 0.006, lo[2])], MT['brass'], (x, y, z), 128)
        Sp = geom.SPEC['shade']
        cz = z + (Sp['z0'] + Sp['height'] * 0.42) * MM
        self._light((x, y, cz), watts, 0.022)
        self.items.append(dict(type='masa', kind=kind, base=base, pos=[x, y, z], spin=spin, light=[x, y, cz], watts=watts, h=(Sp['z0'] + Sp['height']) * MM))
