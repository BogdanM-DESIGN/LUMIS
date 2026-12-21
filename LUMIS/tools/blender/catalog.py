"""Catalogue pictures: every LUMIS lamp off (blue hour) and on, same camera, same limewash wall as in the house.
Geometry comes from the CAD code through piese.py. These are renders, not photographs; the site says so.

    python tools/blender/catalog.py            # all pictures, out/catalog/*.png and img/c-*.webp
    python tools/blender/catalog.py trio --scale 0.4 --samples 24
"""
import argparse
import math
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import piese as P  # noqa: E402
from piese import S, mat, limewash, plain, cloth, add_mesh, box, lathe, soft, books, cup, branches, materials  # noqa: E402

OUT = os.path.join(P.ROOT, 'tools', 'blender', 'out', 'catalog')
IMG = os.path.join(P.ROOT, 'img')
WALLS = {'verde': '#2F5F4B', 'ocru': '#B27B2B', 'oxblood': '#712F2A', 'albastru': '#2C405F'}

# id: (kind of scene, wall, details)
ITEMS = {
    'trio': ('trio', 'ocru', {}),
    'sfera-twist': ('sfera', 'verde', {'kind': 'twist'}),
    'sfera-ribbed': ('sfera', 'oxblood', {'kind': 'ribbed'}),
    'sfera-wave': ('sfera', 'albastru', {'kind': 'wave'}),
    'litofanie': ('masa', 'albastru', {'kind': 'litho', 'base': 'galet', 'colour': '#CDB68C', 'watts': 20}),
    'twist': ('masa', 'oxblood', {'kind': 'twist', 'base': 'galet', 'colour': '#48484A'}),
    'ribbed': ('masa', 'verde', {'kind': 'ribbed', 'base': 'monolit', 'colour': '#CDB68C'}),
    'wave': ('masa', 'ocru', {'kind': 'wave', 'base': 'con', 'colour': '#222120'}),
}


def scene(item):
    form, wall, d = ITEMS[item]
    P._mats.clear()
    S.reset()
    MT = materials()
    w = mat(f'zid-{wall}', limewash(WALLS[wall]))
    add_mesh('zid', [(-4, 0.55, -1), (4, 0.55, -1), (4, 0.55, 5), (-4, 0.55, 5)], [(0, 1, 2, 3)], w, smooth=False)
    L = P.Lamps('c', 3 if form == 'trio' else 1)
    top = mat('nuc-catalog', P.timber((0.235, 0.125, 0.066), (0.075, 0.038, 0.022), rough=0.34))
    if form == 'masa':
        box((3.2, 0.62, 0.05), (0, 0.24, -0.025), top, bevel=0.006)
        L.table(d['kind'], d['base'], 0, 0.12, 0, d.get('watts', 12), MT, spin=0.0 if d['kind'] == 'litho' else 0.4,
                base_mat=mat('soclu', plain(d['colour'], 0.55)), litho=P.photo_transmission() if d['kind'] == 'litho' else None)
        eye, aim, lens = (0.0, -1.62, 0.235), (0.0, 0.12, 0.128), 85
        if item in ('twist', 'litofanie'):
            books(-0.255, 0.27, 0, 3, 5 if item == 'twist' else 9, MT, rot=0.2)
        elif item == 'ribbed':
            lathe(soft([(0, 0), (0.035, 0), (0.05, 0.05), (0.032, 0.12), (0.02, 0.15), (0.024, 0.16)]), MT['clay'], (0.20, 0.27, 0), 64)
        else:
            cup(0.185, 0.02, 0, MT['opal'])
    elif form == 'sfera':
        L.pendant(d['kind'], 0, 0.12, 0, 34, MT, spin=0.5, ceiling=3.0)
        eye, aim, lens = (0.0, -2.35, 0.03), (0.0, 0.12, 0.075), 85
    else:
        for a, kind, dz, sp in ((210, 'ribbed', 0.0, 0.2), (330, 'twist', 0.23, 0.9), (90, 'wave', 0.46, 0.4)):
            L.pendant(kind, 0.072 * math.cos(math.radians(a)), 0.10 + 0.072 * math.sin(math.radians(a)), dz, 24, MT, spin=sp, ceiling=3.0)
        eye, aim, lens = (0.0, -3.55, 0.24), (0.0, 0.10, 0.315), 85
    # blue hour from a window on the left
    bpy.ops.object.light_add(type='AREA', location=(-2.4, -0.9, 1.3))
    a = bpy.context.active_object
    a.data.shape, a.data.size, a.data.size_y, a.data.energy, a.data.color = 'RECTANGLE', 1.2, 2.2, 15, (0.36, 0.50, 1.0)
    from mathutils import Vector
    a.rotation_euler = (Vector((0, 0.2, 0.1)) - a.location).to_track_quat('-Z', 'Y').to_euler()
    a.visible_glossy = False
    wd = bpy.data.worlds.new('w')
    bpy.context.scene.world = wd
    wd.use_nodes = True
    wd.node_tree.nodes['Background'].inputs['Color'].default_value = (0.10, 0.14, 0.32, 1)
    wd.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.10
    S.camera(eye, aim, lens=lens, fstop=5.6)
    for l in L.lights:
        l.data.color = S.kelvin(2850)
    return L


def main(names, samples, scale):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    for n in names:
        L = scene(n)
        sc = bpy.context.scene
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 960, 1200, int(scale * 100)
        sc.cycles.samples = samples
        sc.view_settings.look = 'AgX - Medium High Contrast'
        for state in ('off', 'on'):
            for l in L.lights:
                l.hide_render = state == 'off'
            sc.view_settings.exposure = 0.9
            path = os.path.join(OUT, f'{n}-{state}.png')
            sc.render.filepath = path
            t = time.time()
            bpy.ops.render.render(write_still=True)
            print(f'{n} {state} {time.time() - t:.0f} s', flush=True)
            if scale == 1:
                im = Image.open(path).convert('RGB')
                for wd in (960, 480):
                    (im if wd == 960 else im.resize((480, 600), Image.LANCZOS)).save(os.path.join(IMG, f'c-{n}-{state}-{wd}.webp'), 'WEBP', quality=86, method=6)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('names', nargs='*')
    ap.add_argument('--samples', type=int, default=72)
    ap.add_argument('--scale', type=float, default=1.0)
    a = ap.parse_args()
    main(a.names or list(ITEMS), a.samples, a.scale)
