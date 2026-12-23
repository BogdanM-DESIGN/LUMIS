"""Shared tools for the v4 lamp: meshes from numbers (mm), wood-PLA and translucent-PLA materials, studio, LED light."""
import bpy, bmesh, math, sys
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import _common as c
MM = 0.001
TAU = 2 * math.pi


def smooth(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- meshes
def obj(name, v, f, mat=None, sharp=40):
    me = bpy.data.meshes.new(name)
    me.from_pydata((np.asarray(v, float) * MM).tolist(), [], f.tolist() if isinstance(f, np.ndarray) else f)
    bm = bmesh.new(); bm.from_mesh(me)
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    finish(o, sharp)
    return o


def finish(o, sharp=40):
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=math.radians(sharp))


def grid(name, R, TH, Z, mat=None, sharp=40, closed=True):
    """Solid whose section is a closed loop: rows go around the section, columns around the axis. Arrays (rows, cols)."""
    m, n = R.shape
    v = np.stack([R * np.cos(TH), R * np.sin(TH), Z], -1).reshape(-1, 3)
    i = np.arange(m)[:, None]; j = np.arange(n)[None, :]
    i2, j2 = (i + 1) % m, (j + 1) % n
    f = np.stack([i * n + j, i * n + j2, i2 * n + j2, i2 * n + j], -1).reshape(-1, 4)
    return obj(name, v, f, mat, sharp)


def lathe(name, pts, mat=None, seg=256, sharp=35):
    """Ring-shaped solid of revolution from a closed (r, z) outline, r > 0."""
    p = np.asarray(pts, float)
    th = np.linspace(0, TAU, seg, endpoint=False)
    return grid(name, np.repeat(p[:, :1], seg, 1), np.repeat(th[None], len(p), 0), np.repeat(p[:, 1:], seg, 1), mat, sharp)


def solid(name, pts, mat=None, seg=256, sharp=35):
    """Full solid of revolution: (r, z) from bottom edge to top edge, flat caps."""
    p = np.asarray(pts, float); k = len(p)
    th = np.linspace(0, TAU, seg, endpoint=False)
    v = np.concatenate([np.c_[r * np.cos(th), r * np.sin(th), np.full(seg, z)] for r, z in p])
    f = [tuple(range(seg))[::-1], tuple(range((k - 1) * seg, k * seg))]
    f += [(a * seg + i, a * seg + (i + 1) % seg, (a + 1) * seg + (i + 1) % seg, (a + 1) * seg + i) for a in range(k - 1) for i in range(seg)]
    return obj(name, v, f, mat, sharp)


def rounded(r0, z0, r1, z1, rad=1.5, n=6):
    """Closed (r, z) box outline with rounded corners."""
    pts = []
    for cx, cz, a0 in ((r1 - rad, z0 + rad, -90), (r1 - rad, z1 - rad, 0), (r0 + rad, z1 - rad, 90), (r0 + rad, z0 + rad, 180)):
        for a in np.linspace(a0, a0 + 90, n):
            pts.append((cx + rad * math.cos(math.radians(a)), cz + rad * math.sin(math.radians(a))))
    return pts


def shell(name, rfun, z0, z1, wall, mat=None, nth=960, nz=200, twist=None, lip=0.7, wfun=None, sharp=45):
    """Wavy wall. rfun(a, z) = outside radius at rib angle a (a = angle minus twist). z0, z1 numbers or functions of a."""
    a = np.linspace(0, TAU, nth, endpoint=False)
    zb = np.full(nth, float(z0)) if np.isscalar(z0) else z0(a)
    zt = np.full(nth, float(z1)) if np.isscalar(z1) else z1(a)
    u = np.linspace(0, 1, nz)[:, None]
    A = np.repeat(a[None], nz, 0)
    Z = zb[None] + (zt - zb)[None] * u
    tw = twist(Z) if twist else np.zeros_like(Z)
    R = rfun(A, Z)
    e = 1e-3
    da = (rfun(A + e, Z) - rfun(A - e, Z)) / (2 * e)
    dt = (twist(Z + .05) - twist(Z - .05)) / .1 if twist else 0
    dz = (rfun(A, Z + .05) - rfun(A, Z - .05)) / .1 - da * dt     # slope at fixed world angle
    w = wall if wfun is None else wfun(A, Z)
    Ri = R - w * np.sqrt(1 + (da / R) ** 2 + np.clip(dz, -1, 1) ** 2)
    TH = A + tw
    k = 5                                                           # rounded rim
    q = np.linspace(0, math.pi, k + 2)[1:-1][:, None]
    mid, half = (R[-1] + Ri[-1]) / 2, (R[-1] - Ri[-1]) / 2
    Rr = mid + half * np.cos(q); Zr = zt + np.minimum(half, lip) * np.sin(q); Tr = np.repeat(TH[-1:], k, 0)
    return grid(name, np.concatenate([R, Rr, Ri[::-1]]), np.concatenate([TH, Tr, TH[::-1]]), np.concatenate([Z, Zr, Z[::-1]]), mat, sharp)


# ---------------------------------------------------------------- materials
WOOD = {"Classic Birch": "918669", "White Oak": "D6CCA3", "Ochre Yellow": "C98935", "Clay Brown": "995F11", "Rosewood": "4C241C", "Black Walnut": "4F3F24"}


def lin(h):
    f = lambda x: x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))


def _nodes(name):
    m = bpy.data.materials.new(name); nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    return m, nt, b


def _layers(nt, b, layer, strength, flip=False, noise=0.0, noise_scale=900):
    """Layer lines: one shallow groove per printed layer, plus a little surface grain."""
    N, L = nt.nodes.new, nt.links.new
    tc = N("ShaderNodeTexCoord"); sx = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sx.inputs[0])
    m1 = N("ShaderNodeMath"); m1.operation = "MULTIPLY"; m1.inputs[1].default_value = TAU / (layer * MM); L(sx.outputs[2], m1.inputs[0])
    m2 = N("ShaderNodeMath"); m2.operation = "SINE"; L(m1.outputs[0], m2.inputs[0])
    h = m2.outputs[0]
    if noise:
        nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = noise_scale; nz.inputs["Detail"].default_value = 4; L(tc.outputs["Object"], nz.inputs["Vector"])
        m3 = N("ShaderNodeMath"); m3.operation = "MULTIPLY_ADD"; m3.inputs[1].default_value = noise; L(nz.outputs[0], m3.inputs[0]); L(h, m3.inputs[2]); h = m3.outputs[0]
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength; bp.inputs["Distance"].default_value = layer * MM * .16
    L(h, bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    return tc, sx


def wood(tone="White Oak", layer=.2):
    """Wood-filled PLA as printed: matte, fine layer lines, slow colour drift from layer to layer, tiny wood specks. No grain."""
    m, nt, b = _nodes("Wood PLA " + tone)
    N, L = nt.nodes.new, nt.links.new
    col = lin(WOOD[tone])
    b.inputs["Roughness"].default_value = .82
    b.inputs["Specular IOR Level"].default_value = .25
    tc, sx = _layers(nt, b, layer, .8, noise=1.6, noise_scale=1500)
    # colour drift along the height (filament batch and temperature) and a soft cloud
    cz = N("ShaderNodeCombineXYZ"); L(sx.outputs[2], cz.inputs[2])
    n1 = N("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 170; n1.inputs["Detail"].default_value = 6; n1.inputs["Roughness"].default_value = .72; L(cz.outputs[0], n1.inputs["Vector"])
    n2 = N("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 26; n2.inputs["Detail"].default_value = 3; L(tc.outputs["Object"], n2.inputs["Vector"])
    mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 2.6); L(tc.outputs["Object"], mp.inputs[0])
    n3 = N("ShaderNodeTexNoise"); n3.inputs["Scale"].default_value = 2300; n3.inputs["Detail"].default_value = 1; L(mp.outputs[0], n3.inputs["Vector"])
    r3 = N("ShaderNodeMapRange"); r3.inputs[1].default_value = .62; r3.inputs[2].default_value = .78; r3.inputs[3].default_value = 1; r3.inputs[4].default_value = .62; L(n3.outputs[0], r3.inputs[0])
    r1 = N("ShaderNodeMapRange"); r1.inputs[1].default_value = .3; r1.inputs[2].default_value = .7; r1.inputs[3].default_value = .80; r1.inputs[4].default_value = 1.16; L(n1.outputs[0], r1.inputs[0])
    r2 = N("ShaderNodeMapRange"); r2.inputs[1].default_value = .3; r2.inputs[2].default_value = .7; r2.inputs[3].default_value = .93; r2.inputs[4].default_value = 1.06; L(n2.outputs[0], r2.inputs[0])
    p1 = N("ShaderNodeMath"); p1.operation = "MULTIPLY"; L(r1.outputs[0], p1.inputs[0]); L(r2.outputs[0], p1.inputs[1])
    p2 = N("ShaderNodeMath"); p2.operation = "MULTIPLY"; L(p1.outputs[0], p2.inputs[0]); L(r3.outputs[0], p2.inputs[1])
    vm = N("ShaderNodeVectorMath"); vm.operation = "SCALE"; vm.inputs[0].default_value = col; L(p2.outputs[0], vm.inputs["Scale"]); L(vm.outputs[0], b.inputs["Base Color"])
    return m


def white(layer=.16, scatter=.5, name="White PLA"):
    """Translucent white PLA: light scatters inside the wall, so thin parts glow more than thick ones."""
    m, nt, b = _nodes(name)
    b.inputs["Base Color"].default_value = (.82, .80, .76, 1)
    b.inputs["Roughness"].default_value = .5
    b.inputs["Specular IOR Level"].default_value = .3
    b.inputs["Subsurface Weight"].default_value = 1
    b.inputs["Subsurface Radius"].default_value = (1, .85, .68)
    b.inputs["Subsurface Scale"].default_value = scatter * MM
    if layer: _layers(nt, b, layer, .3)
    return m


def plain(name, rgb, rough=.6):
    m, nt, b = _nodes(name)
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    return m


def blackbody(k):
    """Rec.709 linear colour of a warm white LED, brightest channel = 1."""
    t = {2700: (1, .53, .19), 2850: (1, .56, .23), 3000: (1, .59, .27)}
    return t[k]


def glow(watts, area_mm2, k=2850, name="LED light"):
    """White surface that also gives light: total radiant power in W over its area. 3 W of strip gives about 0.75 W of light."""
    m, nt, b = _nodes(name)
    b.inputs["Base Color"].default_value = (.8, .79, .76, 1)
    rgb = np.array(blackbody(k)); lum = float(rgb @ [.2126, .7152, .0722])
    b.inputs["Emission Color"].default_value = (*(rgb / lum), 1)
    b.inputs["Emission Strength"].default_value = watts / (math.pi * area_mm2 * 1e-6)
    return m


def core(r, z0, z1, watts=.62, on=True, name="core"):
    """Stand-in for post, LED strip and diffuser: the outside of the diffuser tube."""
    a = TAU * r * (z1 - z0)
    return lathe(name, [(r - 1, z0), (r, z0), (r, z1 - .8), (r - .8, z1), (r - 1.4, z1)], glow(watts if on else 0, a), 96)


# ---------------------------------------------------------------- studio
def reset():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
    for l in list(bpy.data.lights): bpy.data.lights.remove(l)


def area(name, at, target, size, watts, k=5500, size_y=None):
    l = bpy.data.lights.new(name, "AREA"); l.energy = watts; l.size = size
    if size_y: l.shape = "RECTANGLE"; l.size_y = size_y
    l.use_temperature = True; l.temperature = k
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o)
    o.location = at; o.rotation_euler = (Vector(target) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    return o


def cyclorama(rgb=(.47, .415, .355), az=25):
    """Seamless paper backdrop behind the lamp as the camera sees it."""
    n = 24; R = .5; y1 = 1.3
    prof = [(-2.5, 0), (y1 - R, 0)] + [(y1 - R + R * math.sin(t), R - R * math.cos(t)) for t in np.linspace(0, math.pi / 2, n)[1:]] + [(y1, 3)]
    v = [(x, y, z) for x in (-3, 3) for y, z in prof]; k = len(prof)
    me = bpy.data.meshes.new("backdrop"); me.from_pydata(v, [], [(i, i + 1, k + i + 1, k + i) for i in range(k - 1)])
    o = bpy.data.objects.new("backdrop", me); bpy.context.scene.collection.objects.link(o); me.shade_smooth()
    me.materials.append(plain("paper", rgb, .9)); o.rotation_euler.z = math.radians(az)
    return o


def camera(az, el, target_z, dist, lens=85, shift_x=0, target=None):
    s = bpy.context.scene
    cam = bpy.data.objects.get("CAM") or bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM"))
    if cam.name not in s.collection.objects: s.collection.objects.link(cam)
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    t = Vector(target) if target else Vector((0, 0, target_z))
    cam.location = t + d * dist; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.shift_x = shift_x; cam.data.clip_start = .01; cam.data.clip_end = 30
    s.camera = cam
    return cam


def studio(lit, az=25, h=.3, backdrop=True):
    """Day: soft daylight from a big window side plus fill. Night: the same room at a few lux, so wood stays visible."""
    s = bpy.context.scene
    for o in [o for o in bpy.data.objects if o.type == "LIGHT" or o.name.startswith("backdrop")]: bpy.data.objects.remove(o)
    if backdrop: cyclorama(az=az)
    a = math.radians(az)
    P = lambda deg, el, d: Vector((math.sin(a + math.radians(deg)) * math.cos(math.radians(el)), -math.cos(a + math.radians(deg)) * math.cos(math.radians(el)), math.sin(math.radians(el)))) * d + Vector((0, 0, h / 2))
    q = .17 if lit else 1.0                                         # evening room light, about 1/10 of the day
    mid = (0, 0, h / 2)
    area("key", P(-62, 34, 1.5), mid, .42, 14 * q, 5200 if not lit else 4000)
    area("fill", P(65, 20, 1.8), mid, 1.4, .8 * q, 5400 if not lit else 4000)
    area("back", P(150, 50, 1.6), mid, .6, 7 * q, 5600 if not lit else 4000)
    w = s.world or bpy.data.worlds.new("w"); s.world = w
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (1, .98, .95, 1) if not lit else (1, .93, .85, 1); bg.inputs[1].default_value = .11 * q
    v = s.view_settings; v.view_transform = "AgX"; v.look = "AgX - Medium High Contrast" if "AgX - Medium High Contrast" in [i.identifier for i in v.bl_rna.properties["look"].enum_items] else "None"
    v.exposure = 1.15 if not lit else .75
    v.use_white_balance = True; v.white_balance_temperature = 5400 if not lit else 4700; v.white_balance_tint = 10
    cy = s.cycles; s.render.engine = "CYCLES"
    cy.use_denoising = True; cy.adaptive_threshold = .015; cy.max_bounces = 16; cy.diffuse_bounces = 8; cy.transmission_bounces = 8
    cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 8
    try: cy.denoising_prefilter = "ACCURATE"; cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    except Exception: pass


def shoot(path, w, h, spp):
    s = bpy.context.scene
    c.enable_gpu()
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.cycles.samples = spp; s.render.filepath = path
    s.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
