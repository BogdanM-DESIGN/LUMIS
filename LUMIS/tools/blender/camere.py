# Rooms for foto.py (executed inside it, so all its helpers are in reach).
# Metres; x to the right, y away from the camera (the back wall is y = 0), z up. Every room is a different home.
ROOMS, LOOKS = {}, {}


def room(**look):
    def wrap(f):
        ROOMS[f.__name__] = f
        LOOKS[f.__name__] = look
        return f
    return wrap


# where the ceiling pull cord hangs in the first room (its wooden knob); drawn over the picture so it can be pulled
KNOB = {'landscape': (0.585, -1.40, 1.34), 'portrait': (0.655, -1.40, 1.36)}


def table_round(x, y, r, h, m, legs=4, leg_r=0.021, splay=0.10):
    """A solid-wood table: a top with a worn, rounded edge on four turned legs."""
    t = 0.030
    top = lathe(rounded([(0, h - t), (r - 0.022, h - t), (r - 0.004, h - t * 0.72), (r, h - t * 0.35), (r - 0.003, h - 0.004), (r - 0.010, h), (0, h)], 2), m, (x, y, 0), 160)
    for i in range(legs):
        a = math.radians(45 + 360 / legs * i)
        p0 = D.Vector((x + (r * 0.60) * math.cos(a), y + (r * 0.60) * math.sin(a), h - t))
        p1 = D.Vector((x + (r * 0.60 + splay) * math.cos(a), y + (r * 0.60 + splay) * math.sin(a), 0))
        L = (p1 - p0).length
        o = lathe([(0, 0), (leg_r * 0.62, 0), (leg_r * 0.66, 0.004), (leg_r * 0.95, L * 0.5), (leg_r, L * 0.82), (leg_r * 0.86, L), (0, L)], m, p1, 40)
        o.rotation_euler = (p0 - p1).to_track_quat('Z', 'Y').to_euler()
    return top


def top_wood(id='floor.oak', size=1.05, rough=0.42, name='blat', sat=1.0, val=1.0):
    """A table top seen from above: the scan projected straight down, grain along x."""
    key = f'{name}-{id}'

    def make():
        n = D.Nodes(key)
        c, mp = n.n('TexCoord'), n.n('Mapping')
        mp.inputs['Scale'].default_value = (1 / size,) * 3
        n.link(c.outputs['Object'], mp.inputs[0])
        a = id.startswith('acg:')
        d = os.path.join(D.ACG, id[4:] + '_2K') if a else os.path.join(D.CC0, 'tex', id)
        col = D.tex(n, d + ('_Color.jpg' if a else '-base.png'), mp.outputs[0], box=True)
        # pores and fibres finer than the scan
        st, fi = n.n('Mapping'), n.n('TexNoise')
        st.inputs['Scale'].default_value = (14, 320, 320)
        n.link(c.outputs['Object'], st.inputs[0]); n.link(st.outputs[0], fi.inputs['Vector'])
        fi.inputs['Detail'].default_value, fi.inputs['Roughness'].default_value = 5, 0.65
        fib = n.math('ADD', n.math('MULTIPLY', fi.outputs[0], 1.15), 0.42)
        g = n.n('CombineColor')
        for i in range(3):
            n.link(fib, g.inputs[i])
        col = n.mix('MULTIPLY', 0.8, col, g.outputs[0])
        h = n.n('HueSaturation'); h.inputs['Saturation'].default_value, h.inputs['Value'].default_value = sat, val
        n.link(col, h.inputs['Color'])
        ro = D.tex(n, d + ('_Roughness.jpg' if a else '-orm.png'), mp.outputs[0], True, True)
        if not a:
            sp = n.n('SeparateColor'); n.link(ro, sp.inputs[0]); ro = sp.outputs[1]
        # rings and wipes in the varnish
        s = n.n('TexNoise'); s.inputs['Scale'].default_value, s.inputs['Detail'].default_value = 5, 8
        n.link(c.outputs['Object'], s.inputs['Vector'])
        r = n.math('ADD', n.math('MULTIPLY', ro, 0.35), n.math('ADD', n.math('MULTIPLY', s.outputs[0], 0.20), rough - 0.28))
        bw = n.n('RGBToBW'); n.link(col, bw.inputs[0])
        b = n.n('Bump'); b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = 0.35, 0.0012
        n.link(bw.outputs[0], b.inputs['Height'])
        p = n.principled(Base_Color=h.outputs[0], Roughness=r, Specular_IOR_Level=0.5)
        n.link(b.outputs[0], p.inputs['Normal'])
        return n.finish(p)
    return D.once(key, make)


@room(dusk=16.0, lamp=9.0, mix=0.85)
def salon(shape):
    """A dining corner in an old flat: bottle-green plaster, a round table by the window. Sfera Twist."""
    wall = plaster('#36554A', bump=1.2, amount=1.3)
    white = paint('#DDD6C8', 0.42, 0.25)
    H = 2.72
    low = paint('#5E6A62', 0.5, 0.25)
    wx0, wx1, wz0, wz1 = 1.27, 2.37, 0.88, 2.28
    shell(-3.2, 2.75, -5.6, 0, H, wall, scan('acg:WoodFloor041', 1.9, rough=0.40), paint('#D9D3C7', 0.85, 0.3), [(wx0, wx1, wz0, wz1)])
    reveal(wx0, wx1, wz0, wz1, 0, 0.24, paint('#D3CCBE', 0.7, 0.3), sill=white)
    casement(wx0, wx1, wz0, wz1, 0.17, white)
    skirting((-3.2, 0), (2.75, 0), low)
    world('autumn_hockey_2k', 0.42, (0.17, 0.31, 0.80), turn=70)
    portal((wx0 + wx1) / 2, 0.30, (wz0 + wz1) / 2, wx1 - wx0, wz1 - wz0)
    soft((-3.0, -4.6, 1.7), (0.2, 0, 1.1), (1.4, 1.6), 9.0, (0.30, 0.50, 1.0))       # the window of the room behind the camera

    # linen on a brass rail
    rail = paint('#7C6440', 0.35, 0.05, metal=1.0)
    wire([(0.93, -0.085, 2.46), (2.74, -0.085, 2.46)], 0.0095, rail, 'galerie', smooth=False)
    D.drapes(0.99, 1.35, -0.085, 0.03, 2.445, linen('#C9BCA4', 0.32), folds=6, seed=3)
    D.drapes(2.31, 2.70, -0.085, 0.03, 2.445, linen('#C9BCA4', 0.32), folds=7, seed=8)

    # a round oak table, used
    tx, ty, th = 0.45, -1.12, 0.752
    oak = top_wood(sat=0.95, val=0.58)
    top = table_round(tx, ty, 0.50, th, oak)
    model('chair.dining', tx - 0.62, ty + 0.10, 0, rot=-84)
    model('chair.dining', tx + 0.20, ty + 0.62, 0, rot=171)

    # what was left on it
    cer = paint('#D9D2C4', 0.30, 0.10, coat=0.4)
    D.cup(tx - 0.13, ty - 0.20, th, cer, rot=-35)
    D.volumes(tx + 0.17, ty + 0.13, th, (4, 8), ('#7A3B2C', '#3E4A44'), rot=0.42, seed=4)
    sk = D.pear_skin()
    D.pear(tx + 0.21, ty - 0.17, th, sk, tilt=0.0, rot=0.5)
    D.pear(tx + 0.285, ty - 0.115, th, sk, tilt=1.45, rot=2.0, s=0.95)

    # a low cabinet along the wall, with what people put on low cabinets
    cx, cz = -1.42, 0.68
    model('cabinet.wood-modern', cx, -0.29, 0, rot=0)
    model('plant.table', cx + 0.76, -0.24, cz, rot=40)
    D.volumes(cx + 0.36, -0.28, cz, (2, 7, 12), ('#31475A', '#B9AB90', '#6B4A32'), rot=0.05, seed=9)
    model('decor.vase-ceramic', cx - 0.02, -0.22, cz, rot=20, scale=0.72)
    D.twigs(cx - 0.02, -0.22, cz + 0.20, n=5, h=0.50, seed=5, lean=0.42, buds=paint('#CFC3AE', 0.8, 0.5))
    D.socket_plate(0.02 if shape == 'landscape' else 0.93, 0, 0.30, n=2)

    lamp = pendant('twist', tx, ty, 1.365, H)
    if shape == 'landscape':
        shoot((0.10, -3.60, 1.24), 40, lamp['centre'], stop=4.0, shift=(0, -0.055))
    else:
        shoot((0.34, -4.30, 1.30), 50, lamp['centre'], stop=4.0, shift=(0, -0.075))
    return dict(lamp=lamp['centre'], pivot=lamp['top'], knob=KNOB[shape])


@room(dusk=20.0, lamp=6.8, mix=0.64)
def masa(shape):
    """A long table in a country kitchen: ochre plaster, mismatched chairs. Lustra Trio."""
    wall = plaster('#80602F', bump=1.1, amount=1.2)
    white = paint('#D8CFBE', 0.45, 0.3)
    H = 2.85
    wz0, wz1 = 0.95, 2.35
    # the window is on the left, out of the frame: it only lights the room
    panel((-3.0, 0, 0), (6.2, 0, 0), (0, 0, H), wall)
    panel((-3.0, -6.0, 0), (0, 6.0, 0), (0, 0, H), wall, [(3.6, 5.0, wz0, wz1)])
    panel((3.2, 0, 0), (0, -6.0, 0), (0, 0, H), wall)
    panel((3.2, -6.0, 0), (-6.2, 0, 0), (0, 0, H), paint('#CFC8BB', 0.9))
    panel((-3.0, -6.0, 0), (6.2, 0, 0), (0, 6.0, 0), scan('floor.oak-herringbone', 1.6, rough=0.42, val=0.7))
    panel((-3.0, 0, H), (6.2, 0, 0), (0, -6.0, 0), paint('#DDD6C8', 0.88, 0.3))
    skirting((-3.0, 0), (3.2, 0), paint('#8A7044', 0.5, 0.3))
    world('autumn_hockey_2k', 0.80, (0.17, 0.31, 0.80), turn=200)
    portal(-3.05, -1.7, (wz0 + wz1) / 2, wz1 - wz0, 1.4, axis='x')
    soft((2.4, -5.4, 1.9), (0.2, 0, 1.0), (1.5, 1.6), 7.0, (0.30, 0.50, 1.0))

    tx, ty, th = 0.55, -1.15, 0.755
    wood = top_wood('floor.oak', size=1.25, sat=0.8, val=0.42, name='masa-lunga')
    top = block((2.10, 0.86, 0.042), (tx, ty, th - 0.021), wood, 0.006, name='blat')
    leg = top_wood('floor.oak', size=0.9, sat=0.8, val=0.36, name='picior')
    for sx in (-1, 1):
        for sy in (-1, 1):
            block((0.068, 0.068, th - 0.042), (tx + sx * 0.96, ty + sy * 0.35, (th - 0.042) / 2), leg, 0.006)
    block((1.86, 0.026, 0.09), (tx, ty - 0.36, th - 0.09), leg, 0.004); block((1.86, 0.026, 0.09), (tx, ty + 0.36, th - 0.09), leg, 0.004)
    model('chair.shell-stacking', tx - 0.42, ty + 0.62, 0, rot=186, look=tune(sat=0.55, val=0.9))
    model('chair.shell-stacking', tx + 0.38, ty + 0.66, 0, rot=170)
    model('chair.dining', tx - 1.30, ty + 0.02, 0, rot=-88)

    cer = paint('#D6CDBB', 0.34, 0.12, coat=0.3)
    dark = paint('#3A4148', 0.45, 0.3)
    D.napkin(tx - 0.10, ty + 0.04, th, linen('#8F8268', size=0.34), top, size=0.56, rot=0.15, seed=11)
    # a bowl with pears, plates still on the table, two glasses, a pile of post
    bx, by = tx - 0.12, ty + 0.05
    lathe(rounded([(0, 0.0), (0.05, 0.0), (0.055, 0.006), (0.115, 0.040), (0.140, 0.072), (0.1415, 0.075), (0.137, 0.074), (0.110, 0.045), (0.052, 0.012), (0, 0.010)], 2), dark, (bx, by, th + 0.004), 128)
    sk = D.pear_skin()
    for px, py, pz, t, r in ((-0.045, -0.02, 0.022, 0.5, 0.2), (0.045, 0.012, 0.022, 1.2, 1.7), (0.0, 0.055, 0.024, 0.9, 3.6), (0.004, -0.045, 0.050, 1.5, 5.2)):
        D.pear(bx + px, by + py, th + pz + 0.012, sk, tilt=t, rot=r, s=0.93, rest=False)
    for i, (px, py) in enumerate(((tx + 0.55, ty - 0.20), (tx + 0.55, ty - 0.20))):
        lathe(rounded([(0, 0.003), (0.07, 0.002), (0.088, 0.006), (0.125, 0.017), (0.1262, 0.0185), (0.124, 0.0186), (0.086, 0.0085), (0, 0.0065)], 2), cer, (px + 0.004 * i, py - 0.003 * i, th + 0.0075 * i), 128)
    D.cup(tx + 0.33, ty - 0.10, th, cer, rot=150)
    D.volumes(tx - 0.62, ty - 0.10, th, (3, 11), ('#4C5A46', '#B9AB90'), rot=0.25, seed=2)
    model('decor.vase-ceramic', tx + 0.86, ty + 0.20, th, rot=70, scale=0.62)
    D.twigs(tx + 0.86, ty + 0.20, th + 0.18, n=6, h=0.52, seed=12, lean=0.40, buds=paint('#8A5B3A', 0.8, 0.5))
    # against the wall: an open shelf with what a kitchen collects
    model('shelf.display-oak', -2.28, -0.20, 0, rot=180, look=tune(sat=0.8, val=0.55))
    D.framed('art.frame-landscape', 1.92, -0.02, 1.30, 0.632, 0.362, 'winter_lake_01_2k', (0.50, 0.66, 0.44, 0.64))

    lamps = []
    for (px, py, dz), kind, sp in zip(((-0.062, -0.036, 0.480), (0.062, -0.036, 0.240), (0.0, 0.072, 0.0)), ('ribbed', 'twist', 'wave'), (0.2, 0.9, 0.4)):
        lamps.append(pendant(kind, tx - 0.02 + px, ty + py, 1.345 + dz, H, watts=3.6, spin=sp, rose=False))
    lathe([(0, 0), (0.115, 0), (0.115, 0.03), (0, 0.03)], pla('#F3F0EB'), (tx - 0.02, ty, H - 0.03), 128)
    c = (tx - 0.02, ty, 1.345 + 0.33)
    if shape == 'landscape':
        shoot((0.02, -4.15, 1.30), 40, c, stop=4.5, shift=(0, 0.012))
    else:
        shoot((0.46, -4.75, 1.32), 50, c, stop=4.5, shift=(0, 0.02))
    return dict(lamp=c, pivot=(tx, ty, H))


@room(dusk=22.0, lamp=8.4, mix=0.5)
def pat(shape):
    """A small bedroom: oxblood plaster, unmade linen bed, an oak bedside table. Twist on its Monolit base."""
    wall = plaster('#5E3833', bump=0.8)
    white = paint('#CFC4B4', 0.45, 0.3)
    H = 2.65
    panel((-3.0, 0, 0), (5.6, 0, 0), (0, 0, H), wall)
    panel((2.6, 0, 0), (0, -5.0, 0), (0, 0, H), wall)
    panel((-3.0, -5.0, 0), (0, 5.0, 0), (0, 0, H), wall, [(1.4, 2.9, 0.9, 2.2)])
    panel((2.6, -5.0, 0), (-5.6, 0, 0), (0, 0, H), paint('#CFC8BB', 0.9))
    panel((-3.0, -5.0, 0), (5.6, 0, 0), (0, 5.0, 0), scan('floor.oak', 1.7, rough=0.42, val=0.75, rot=math.pi / 2))
    panel((-3.0, 0, H), (5.6, 0, 0), (0, -5.0, 0), paint('#DDD6C8', 0.88, 0.3))
    skirting((-3.0, 0), (2.6, 0), white)
    world('autumn_hockey_2k', 0.85, (0.17, 0.31, 0.80), turn=200)
    portal(-3.05, -2.85, 1.55, 1.3, 1.5, axis='x')
    soft((1.8, -4.6, 1.8), (0.0, 0, 0.8), (1.4, 1.4), 4.5, (0.30, 0.50, 1.0))

    # the bed
    b0, b1, bl = -1.72, -0.06, 2.05
    head = linen('#8A7A66', size=0.36)
    o = block((b1 - b0 + 0.06, 0.09, 0.84), ((b0 + b1) / 2, -0.047, 0.42), head, 0.03, segs=6)
    block((b1 - b0, bl, 0.24), ((b0 + b1) / 2, -0.10 - bl / 2, 0.18), head, 0.02)
    mat_ = linen('#D8D0C2', size=0.30)
    body = block((b1 - b0 - 0.02, bl - 0.02, 0.22), ((b0 + b1) / 2, -0.10 - bl / 2, 0.41), mat_, 0.05, segs=6, name='saltea')
    lin = linen('#CFC5B4', size=0.34, bump=0.7)
    D.bed_cover(b0 - 0.02, b1 + 0.02, -0.10 - bl, -0.62, 0.53, lin, body, seed=4)
    pil = linen('#DCD5C8', size=0.30)
    for px, r, s in ((-1.30, 0.06, 3), (-0.50, -0.09, 5)):
        D.pillow(0.70, 0.48, pil, (px, -0.27, 0.685), (math.radians(44), 0, r), seed=s, on=0.52)
    D.pillow(0.52, 0.40, linen('#7D5140', size=0.30), (-0.44, -0.47, 0.70), (math.radians(33), math.radians(4), -0.16), seed=8, on=0.52)

    # bedside table
    nx, ny = 0.42, -0.34
    model('table.side-low', nx, ny, 0, rot=180, look=tune(sat=0.85, val=0.62))
    th = 0.548
    lamp = table_lamp('twist', 'monolit', nx + 0.05, ny + 0.03, th, '#222120', 'lumina', face=60)
    D.volumes(nx - 0.17, ny - 0.02, th, (6, 13), ('#31475A', '#C9BFA9'), rot=1.35, seed=3)
    D.cup(nx + 0.20, ny - 0.10, th, paint('#B9AE9C', 0.34, 0.12, coat=0.3), rot=-40, saucer=False)
    D.volumes(nx - 0.02, ny, 0.245, (1, 5, 8), ('#5C2F2A', '#B9AB90', '#4C5A46'), rot=0.1, seed=6)
    # the cable goes over the back edge, down to the socket
    D.socket_plate(0.86, 0, 0.32)
    cx, cy, cz = lamp['cable']
    usb = paint('#1A1918', 0.55, 0.05)
    wire([(cx - lamp['dir'][0] * 0.02, cy - lamp['dir'][1] * 0.02, cz), (cx + 0.02, cy + 0.03, th + 0.003), (cx + 0.05, -0.075, th + 0.0025), (cx + 0.065, -0.045, th - 0.01), (cx + 0.08, -0.03, 0.40), (cx + 0.13, -0.028, 0.16), (0.74, -0.04, 0.10), (0.84, -0.05, 0.17), (0.86, -0.06, 0.29)], 0.0019, usb)
    block((0.034, 0.045, 0.045), (0.86, -0.034, 0.32), paint('#E6E2DA', 0.35, 0.03), 0.006)

    if shape == 'landscape':
        shoot((0.00, -2.50, 0.94), 45, lamp['centre'], stop=3.5, shift=(0, -0.035))
    else:
        shoot((0.22, -3.00, 0.98), 50, lamp['centre'], stop=3.5, shift=(0, 0.03))
    return dict(lamp=lamp['centre'])


@room(dusk=20.0, lamp=17.0, mix=0.7, calm=0.62)
def citit(shape):
    """A reading corner: ink-blue plaster, an old upholstered chair with a wool throw, books. Litofanie on Galet."""
    wall = plaster('#2F4A6B', bump=0.8)
    white = paint('#CFC8BC', 0.45, 0.3)
    H = 2.70
    panel((-3.0, 0, 0), (6.0, 0, 0), (0, 0, H), wall)
    panel((3.0, 0, 0), (0, -5.4, 0), (0, 0, H), wall)
    panel((-3.0, -5.4, 0), (0, 5.4, 0), (0, 0, H), wall, [(2.0, 3.5, 0.9, 2.3)])
    panel((3.0, -5.4, 0), (-6.0, 0, 0), (0, 0, H), paint('#CFC8BB', 0.9))
    panel((-3.0, -5.4, 0), (6.0, 0, 0), (0, 5.4, 0), scan('acg:WoodFloor041', 1.9, rough=0.40))
    panel((-3.0, 0, H), (6.0, 0, 0), (0, -5.4, 0), paint('#DDD6C8', 0.88, 0.3))
    skirting((-3.0, 0), (3.0, 0), white)
    world('autumn_hockey_2k', 0.85, (0.19, 0.32, 0.74), turn=200)
    portal(-3.05, -2.65, 1.6, 1.4, 1.5, axis='x')
    soft((2.2, -5.0, 1.8), (0.2, 0, 0.8), (1.4, 1.4), 5.0, (0.36, 0.54, 1.0))
    panel((-0.95, -2.55, 0.008), (3.1, 0, 0), (0, 2.1, 0), scan('floor.carpet-wool', 0.62, tint=D.srgb('#8A7259'), amount=1.3, bump=1.0))

    chair, parts = model('chair.arm-classic', 1.02, -0.62, 0, rot=214, look=tune(sat=0.8, val=0.85))
    body = D.one_mesh(parts)
    D.blanket(0.70, 1.20, scan('fabric.boucle', 0.46, bump=1.0, sat=0.55, val=0.7), [body], (0.88, -0.47, 1.17), rot=(0.0, 0.0, math.radians(34)), seed=2, frames=75)
    bpy.data.objects.remove(body)

    sx, sy = 0.30, -0.66
    model('table.side-low', sx, sy, 0, rot=176, look=tune(sat=0.85, val=0.55))
    th = 0.548
    lamp = table_lamp('litho', 'galet', sx + 0.02, sy + 0.05, th, '#E2DFD8', 'champagne', face=70, spin=-0.36, shine=1.15)
    cer = paint('#C9BDA8', 0.34, 0.12, coat=0.3)
    D.cup(sx + 0.19, sy - 0.10, th, cer, rot=-20, saucer=False)
    D.volumes(sx - 0.17, sy - 0.06, th, (5, 9), ('#7A3B2C', '#B9AB90'), rot=1.45, seed=5)
    D.volumes(sx + 0.03, sy, 0.245, (2, 7, 12), ('#31475A', '#C9BFA9', '#6B4A32'), rot=0.06, seed=5)
    D.volumes(sx - 0.02, sy - 0.02, 0.045, (7, 10), ('#4C5A46', '#A8762E'), rot=-0.1, seed=7)
    model('plant.floor-02', -1.02, -0.50, 0, rot=60)
    D.socket_plate(-0.12, 0, 0.32)
    cx, cy, cz = lamp['cable']
    usb = paint('#D9D5CC', 0.5, 0.05)
    wire([(cx - lamp['dir'][0] * 0.02, cy - lamp['dir'][1] * 0.02, cz), (cx + 0.01, cy + 0.05, th + 0.003), (cx - 0.02, sy + 0.215, th + 0.002), (cx - 0.03, sy + 0.245, th - 0.02), (cx - 0.05, sy + 0.27, 0.32), (cx - 0.10, sy + 0.33, 0.06), (0.02, -0.16, 0.05), (-0.10, -0.07, 0.15), (-0.12, -0.06, 0.29)], 0.0019, usb)
    block((0.034, 0.045, 0.045), (-0.12, -0.034, 0.32), paint('#E6E2DA', 0.35, 0.03), 0.006)

    if shape == 'landscape':
        shoot((-0.05, -2.70, 0.90), 50, lamp['centre'], stop=3.5, shift=(0, -0.045))
    else:
        shoot((0.16, -2.95, 0.94), 50, lamp['centre'], stop=3.5, shift=(0, 0.05))
    return dict(lamp=lamp['centre'])


@room(dusk=1.5, lamp=55.0, mix=0.8, groups=('salon', 'masa', 'pat', 'citit'))
def noapte(shape):
    """The last picture: a brick house across the street, late evening. Four windows, one LUMIS lamp behind each."""
    brick = scan('wall.brick-white', 2.1, bump=1.1, sat=0.75, val=0.55)
    dark = paint('#2A2C2B', 0.5, 0.3)
    stone = scan('floor.concrete', 1.4, bump=0.8, val=0.55, box=False)
    WX, WW, WH, FL = (0.55, 2.55), 1.12, 1.62, (0.92, 4.02)
    holes = [(x, x + WW, z, z + WH) for x in WX for z in FL]
    panel((-9, 0, 0), (18, 0, 0), (0, 0, 9), brick, [(a + 9, b + 9, c, d) for a, b, c, d in holes])
    block((18, 0.05, 0.42), (0, -0.025, 0.21), stone, 0.01)
    for z in (3.10,):
        block((18, 0.045, 0.11), (0, -0.022, z), stone, 0.008)
    panel((-12, -16, 0), (24, 0, 0), (0, 16, 0), scan('floor.concrete', 2.6, rough=0.30, bump=0.7, val=0.42))
    world('autumn_hockey_2k', 0.55, (0.16, 0.30, 0.84), turn=30)

    walls = {'salon': '#36554A', 'masa': '#9C7A43', 'pat': '#5E3833', 'citit': '#344559'}
    place = {'salon': (0, 1), 'pat': (1, 1), 'masa': (0, 0), 'citit': (1, 0)}
    wood = top_wood('floor.oak', size=1.1, sat=0.85, val=0.5, name='masa-noapte')
    # each lamp hangs or stands where the street sees it, in the middle of a pane and not behind the window bar
    eye = -0.55 if shape == 'landscape' else 2.05
    seen = lambda cx, dx, y: eye + (cx + dx - eye) * (12.4 + y) / 12.4
    for r, (i, k) in place.items():
        x0, z0 = WX[i], FL[k]
        GROUP['now'] = r
        cx, f = x0 + WW / 2, z0 - 0.92                    # middle of the window, floor level
        a, b, d, h = x0 - 0.42, x0 + WW + 0.42, 2.9, 2.75
        w = plaster(walls[r], bump=0.9)
        panel((a, 0.26 + d, f), (b - a, 0, 0), (0, 0, h), w)
        panel((a, 0.26, f), (0, d, 0), (0, 0, h), w); panel((b, 0.26 + d, f), (0, -d, 0), (0, 0, h), w)
        panel((a, 0.26, f + 0.001), (b - a, 0, 0), (0, d, 0), scan('floor.oak', 1.7, val=0.7))
        panel((a, 0.26 + d, f + h), (b - a, 0, 0), (0, -d, 0), paint('#DDD6C8', 0.88, 0.3))
        panel((b, 0.26, f), (a - b, 0, 0), (0, 0, h), paint('#CFC8BB', 0.9), [(b - x0 - WW, b - x0, 0.92, 0.92 + WH)])
        reveal(x0, x0 + WW, z0, z0 + WH, 0, 0.12, brick); reveal(x0, x0 + WW, z0, z0 + WH, 0.12, 0.15, paint('#CFC8BB', 0.8))
        block((WW + 0.16, 0.18, 0.06), (cx, -0.03, z0 - 0.03), stone, 0.008)
        block((WW + 0.30, 0.03, 0.20), (cx, -0.010, z0 + WH + 0.10), stone, 0.006)
        casement(x0, x0 + WW, z0, z0 + WH, 0.17, paint('#D5CEC0', 0.45, 0.3), handle=False)
        cl = linen('#C9BCA4', 0.35)
        s = sum(map(ord, r))
        D.drapes(x0 - 0.16, x0 + 0.17, 0.36, f + 0.03, z0 + WH + 0.10, cl, folds=5, seed=s, frames=14)
        D.drapes(x0 + WW - 0.17, x0 + WW + 0.16, 0.36, f + 0.03, z0 + WH + 0.10, cl, folds=5, seed=s + 1, frames=14)
        if r == 'salon':
            pendant('twist', seen(cx, -0.25, 1.05), 1.05, f + 1.55, f + h)
            model('decor.vase-ceramic', cx + 0.26, 0.31, z0 + 0.0, rot=30, scale=0.6)
            model('chair.dining', cx - 0.25, 1.75, f, rot=165)
        elif r == 'masa':
            for (px, py, dz), kind, sp in zip(((-0.062, -0.036, 0.480), (0.062, -0.036, 0.240), (0.0, 0.072, 0.0)), ('ribbed', 'twist', 'wave'), (0.2, 0.9, 0.4)):
                pendant(kind, seen(cx, -0.26, 1.15) + px, 1.15 + py, f + 1.36 + dz, f + h, watts=3.6, spin=sp, rose=False)
            block((1.5, 0.8, 0.04), (cx, 1.15, f + 0.735), wood, 0.006)
            model('chair.shell-stacking', cx - 0.32, 1.80, f, rot=184); model('chair.shell-stacking', cx + 0.34, 1.78, f, rot=172)
        elif r == 'pat':
            block((0.7, 0.42, 0.04), (cx + 0.20, 0.62, f + 1.02), wood, 0.006)
            table_lamp('twist', 'monolit', seen(cx, 0.26, 0.60), 0.60, f + 1.04, '#222120', 'lumina', watts=5.0)
            D.volumes(cx - 0.02, 0.58, f + 1.04, (4, 9), ('#7A3B2C', '#B9AB90'), rot=1.4, seed=5)
            model('art.frame-portrait', cx - 0.10, 3.13, f + 1.05, rot=180)
        else:
            block((0.7, 0.42, 0.04), (cx, 0.62, f + 0.90), wood, 0.006)
            table_lamp('litho', 'galet', seen(cx, -0.25, 0.60), 0.60, f + 0.92, '#E2DFD8', 'champagne', spin=-0.19, shine=1.2, watts=8.0)
            model('plant.table', cx + 0.22, 0.58, f + 0.92, rot=40)
            model('shelf.steel-frame', cx + 0.35, 2.85, f, rot=180)
            D.shelf_books(cx + 0.08, cx + 0.60, 2.88, f + 1.36, seed=4); D.shelf_books(cx + 0.08, cx + 0.52, 2.88, f + 0.92, seed=7)
    # in front of the house
    pipe = paint('#3B3E3C', 0.45, 0.2, metal=0.6)
    wire([(-0.35, -0.08, 9), (-0.35, -0.08, 0.35), (-0.35, -0.12, 0.22), (-0.35, -0.24, 0.13)], 0.042, pipe, 'burlan', smooth=False)
    for z in (0.9, 2.9, 4.9):
        lathe([(0.044, 0), (0.050, 0), (0.050, 0.035), (0.044, 0.035)], pipe, (-0.35, -0.08, z), 40)
    model('bench.painted', -2.0, -0.42, 0, rot=180, look=tune(sat=0.8, val=0.6))
    model('planter.box-long', 1.95, -0.36, 0, rot=0, look=tune(val=0.6))
    model('plant.floor-tall', -0.95, -0.38, 0, rot=70); model('plant.floor-02', 3.95, -0.5, 0, rot=10)
    D.twigs(-4.3, -3.0, 0, n=5, h=6.5, seed=21, lean=0.42, r=0.030, m=paint('#1E1A17', 0.85, 0.8))
    GROUP['now'] = 'lamp'
    if shape == 'landscape':
        shoot((-0.55, -12.4, 2.40), 42, (2.1, 0.3, 2.9), stop=2.8, shift=(0, 0.071))
    else:
        shoot((2.05, -12.4, 2.40), 53, (2.1, 0.3, 2.9), stop=2.8, shift=(0, 0.255))
    return dict(salon=(WX[0] + WW / 2, 0.0, FL[1] + 0.8), pat=(WX[1] + WW / 2, 0.0, FL[1] + 0.3), masa=(WX[0] + WW / 2, 0.0, FL[0] + 0.7), citit=(WX[1] + WW / 2 - 0.25, 0.0, FL[0] + 0.12))


# ----------------------------------------------------------------------------- catalogue: one corner of a home per lamp
# Every picture shows the configuration the product sheet opens with (data/catalog.js, defaults).

def corner(wall, bump=0.85, side='left', fill=5.0, sky=0.85):
    """Two walls, a window out of the frame, the rest of the home as a weak light."""
    H = 2.70
    w = plaster(wall, bump=bump)
    s = -1 if side == 'left' else 1
    panel((-2.6, 0, 0), (5.2, 0, 0), (0, 0, H), w)
    a, b = (2.6 * s, 0, 0), (2.6 * s, -5.0, 0)
    if side == 'left':
        panel((-2.6, -5.0, 0), (0, 5.0, 0), (0, 0, H), w, [(2.2, 3.6, 0.9, 2.3)]); panel((2.6, 0, 0), (0, -5.0, 0), (0, 0, H), w)
    else:
        panel((-2.6, -5.0, 0), (0, 5.0, 0), (0, 0, H), w); panel((2.6, 0, 0), (0, -5.0, 0), (0, 0, H), w, [(1.4, 2.8, 0.9, 2.3)])
    panel((2.6, -5.0, 0), (-5.2, 0, 0), (0, 0, H), paint('#CFC8BB', 0.9))
    panel((-2.6, -5.0, 0), (5.2, 0, 0), (0, 5.0, 0), scan('floor.oak', 1.7, rough=0.42, val=0.7))
    panel((-2.6, 0, H), (5.2, 0, 0), (0, -5.0, 0), paint('#DDD6C8', 0.88, 0.3))
    world('autumn_hockey_2k', sky, (0.19, 0.32, 0.76), turn=200 if side == 'left' else 20)
    portal(2.65 * s, -2.1, 1.6, 1.4, 1.4, axis='x' if side == 'left' else '-x')
    soft((-1.9 * s, -4.6, 1.8), (0, 0, 1.0), (1.4, 1.4), fill, (0.34, 0.53, 1.0))
    return H


def card_pendant(kind, z=1.42):
    c = pendant(kind, 0, -0.62, z, 2.70)
    shoot((0.03, -2.75, z + 0.02), 62, c['centre'], stop=3.2, shift=(0, 0.045))
    return dict(lamp=c['centre'])


@room(dusk=25.0, lamp=8.0, mix=0.45)
def c_sfera_twist(shape):
    corner('#36554A', side='right')
    rail = paint('#7C6440', 0.35, 0.05, metal=1.0)
    D.drapes(0.42, 0.92, -0.09, 0.03, 2.50, linen('#C9BCA4', 0.30), folds=8, seed=3)
    model('cabinet.wood-modern', -0.75, -0.29, 0.38, rot=0)
    model('decor.vase-ceramic', -0.42, -0.27, 1.06, rot=10, scale=0.55)
    D.twigs(-0.42, -0.27, 1.20, n=4, h=0.34, seed=7, lean=0.5, buds=paint('#CFC3AE', 0.8, 0.5))
    return card_pendant('twist')


@room(dusk=25.0, lamp=8.0, mix=0.45)
def c_sfera_ribbed(shape):
    corner('#7A5648')
    D.framed('art.frame-landscape', -0.62, -0.02, 1.52, 0.632, 0.362, 'winter_lake_01_2k', (0.50, 0.66, 0.44, 0.64))
    w = top_wood('floor.oak', size=1.2, sat=0.85, val=0.5, name='raft-ribbed')
    block((2.4, 0.24, 0.036), (0.5, -0.13, 1.06), w, 0.004)
    D.shelf_books(0.28, 0.86, -0.13, 1.078, seed=11)
    return card_pendant('ribbed', 1.44)


@room(dusk=25.0, lamp=8.0, mix=0.45, calm=0.62)
def c_sfera_wave(shape):
    corner('#2F4A6B', side='right')
    model('shelf.steel-modern', 1.62, -0.37, -0.62, rot=180, look=tune(sat=0.9, val=0.8))
    model('plant.table', 0.62, -0.42, 1.03, rot=50, scale=0.95)
    D.volumes(0.92, -0.36, 1.03, (3, 8), ('#B9AB90', '#6B4A32'), rot=0.2, seed=3)
    model('plant.floor-tall', -0.62, -0.30, 0.05, rot=30, scale=1.05)
    return card_pendant('wave')


@room(dusk=20.0, lamp=7.5, mix=0.5)
def c_trio(shape):
    H = corner('#A09078')
    tx, ty, th = 0.0, -0.95, 0.752
    top = table_round(tx, ty, 0.55, th, top_wood(sat=0.9, val=0.45, name='trio'))
    model('chair.dining', -0.30, ty + 0.58, 0, rot=190)
    lathe(rounded([(0, 0.0), (0.05, 0.0), (0.055, 0.006), (0.115, 0.040), (0.140, 0.072), (0.1415, 0.075), (0.137, 0.074), (0.110, 0.045), (0.052, 0.012), (0, 0.010)], 2), paint('#3A4148', 0.45, 0.3), (0.13, ty - 0.02, th), 128)
    for px, py, r in ((-0.045, -0.02, 0.2), (0.04, 0.03, 1.7), (0.01, -0.05, 3.6)):
        D.pear(0.13 + px, ty - 0.02 + py, th + 0.04, D.pear_skin(), tilt=1.0, rot=r, s=0.9, rest=False)
    D.cup(-0.22, ty - 0.16, th, paint('#D9D2C4', 0.30, 0.10, coat=0.4), rot=200)
    for (px, py, dz), kind, sp in zip(((-0.062, -0.036, 0.480), (0.062, -0.036, 0.240), (0.0, 0.072, 0.0)), ('ribbed', 'twist', 'wave'), (0.2, 0.9, 0.4)):
        pendant(kind, tx + px, ty + py, 1.30 + dz, H, watts=3.6, spin=sp, rose=False)
    c = (tx, ty, 1.30 + 0.33)
    shoot((0.06, -3.85, 1.32), 58, c, stop=4.0, shift=(0, 0.045))
    return dict(lamp=c)


def card_table(kind, base, colour, ring, x, y, z, eye=(0.0, 0.17), lens=62, dist=1.12, down=-0.02, **k):
    lamp = table_lamp(kind, base, x, y, z, colour, ring, **k)
    c = lamp['centre']
    shoot((x + eye[0], y - dist, z + eye[1]), lens, c, stop=4.5, shift=(0, down))
    return lamp


@room(dusk=25.0, lamp=5.5, mix=0.45)
def c_twist(shape):
    corner('#8A6A3C')
    w = top_wood('floor.oak', size=1.0, sat=0.85, val=0.42, name='c-twist')
    block((2.2, 0.46, 0.034), (0.1, -0.24, 0.783), w, 0.005)
    l = card_table('twist', 'monolit', '#222120', 'lumina', 0, -0.27, 0.80, face=60)
    D.volumes(0.225, -0.21, 0.80, (4, 9, 12), ('#31475A', '#C9BFA9', '#5C2F2A'), rot=1.42, seed=8)
    D.pear(-0.17, -0.34, 0.80, D.pear_skin(), tilt=0.0, rot=1.0, s=0.84)
    cable(l, 0.80, (0.02, -0.02))
    return dict(lamp=l['centre'])


@room(dusk=25.0, lamp=5.5, mix=0.45)
def c_ribbed(shape):
    corner('#36554A', side='right')
    stone = scan('wall.stone', 1.1, rough=0.22, bump=0.2, val=0.62)
    block((2.2, 0.42, 0.030), (0.0, -0.22, 0.785), stone, 0.004)
    l = card_table('ribbed', 'monolit', '#222120', 'lumina', 0, -0.25, 0.80, face=100)
    model('decor.vase-brass', -0.24, -0.19, 0.80, rot=0, scale=0.48)
    D.cup(0.19, -0.33, 0.80, paint('#D9D2C4', 0.30, 0.10, coat=0.4), rot=-30)
    cable(l, 0.80, (-0.03, -0.02))
    return dict(lamp=l['centre'])


@room(dusk=25.0, lamp=5.5, mix=0.45)
def c_wave(shape):
    corner('#6B4038')
    w = top_wood('wall.walnut', size=0.9, sat=0.9, val=0.36, name='c-wave')
    block((2.2, 0.46, 0.034), (0.0, -0.24, 0.783), w, 0.005)
    l = card_table('wave', 'galet', '#E2DFD8', 'champagne', 0, -0.27, 0.80, face=80)
    model('decor.vase-ceramic', 0.27, -0.17, 0.80, rot=100, scale=0.62)
    D.twigs(0.27, -0.17, 0.98, n=5, h=0.42, seed=17, lean=0.5, buds=paint('#CFC3AE', 0.8, 0.5))
    D.volumes(-0.24, -0.25, 0.80, (5, 10), ('#4C5A46', '#B9AB90'), rot=1.7, seed=4)
    cable(l, 0.80, (0.03, -0.02))
    return dict(lamp=l['centre'])


@room(dusk=25.0, lamp=9.5, mix=0.45, calm=0.62)
def c_litofanie(shape):
    corner('#2F4A6B')
    w = top_wood('floor.oak', size=1.0, sat=0.85, val=0.50, name='c-lito')
    block((2.2, 0.46, 0.034), (0.0, -0.24, 0.783), w, 0.005)
    l = card_table('litho', 'galet', '#E2DFD8', 'champagne', 0, -0.27, 0.80, face=70, spin=-0.19, shine=1.35, dist=1.02)
    model('plant.table', 0.245, -0.125, 0.80, rot=20, scale=0.92)
    D.volumes(-0.24, -0.22, 0.80, (2, 7, 11), ('#7A3B2C', '#C9BFA9', '#6B4A32'), rot=1.5, seed=9)
    cable(l, 0.80, (0.02, -0.02))
    return dict(lamp=l['centre'])


def cable(l, z, over, colour='#1A1918'):
    """The USB cable leaves the base, crosses the top and drops behind it."""
    cx, cy, cz = l['cable']; dx, dy = l['dir']
    wire([(cx - dx * 0.02, cy - dy * 0.02, cz), (cx + dx * 0.02, cy + dy * 0.02, z + 0.003), (cx + over[0], (cy + over[1]) / 2, z + 0.0022), (cx + over[0] * 1.6, -0.03, z + 0.0022), (cx + over[0] * 1.8, -0.008, z - 0.012), (cx + over[0] * 1.8, -0.007, z - 0.30)], 0.0019, paint(colour, 0.55, 0.05))
