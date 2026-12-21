"""Small test prints, so the first real print is not a 6-hour shade.

    python lampa/teste.py

Writes to lampa/print/teste/:
  test-baioneta-abajur.3mf   the bottom 16 mm of a shade: the collar with the three J-slots
  test-baioneta-soclu.3mf    the top of the Monolit base: the socket with the three pins
  test-litofanie-plata.3mf   a flat 64 x 82 mm lithophane of the sample picture, printed standing
                             (same wall range as the lamp: shows how your filament renders the picture)

The two bayonet pieces are cut from the same geometry as the full parts (lampa/geom.py), so if
they lock with a ~20 degree twist, the full shade and base will too. If the fit is too tight or
too loose, change socket.clearance in spec.json and run lampa/generate.py again.
"""
import sys
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import geom  # noqa: E402
import litofanie  # noqa: E402

OUT = HERE / 'print' / 'teste'
SPEC = geom.SPEC


def on_bed(m):
    m = m.copy()
    m.apply_translation([0, 0, -m.bounds[0][2]])
    return m


def _clip(m, z0, z1):
    (x0, y0, _), (x1, y1, _) = m.bounds
    b = trimesh.creation.box(bounds=[[x0 - 1, y0 - 1, z0], [x1 + 1, y1 + 1, z1]])
    return trimesh.boolean.intersection([m, b], engine='manifold')


def keep_below(m, z):
    return _clip(m, m.bounds[0][2] - 1, z)


def keep_above(m, z):
    return _clip(m, z, m.bounds[1][2] + 1)


def bayonet_shade():
    # a plain cylinder of the litho shape is enough: the collar is the same on every shade
    S = SPEC['shade']
    m = geom.shade('wave', nth=360, nz=80)
    return on_bed(keep_below(m, S['z0'] + 6))


def bayonet_base():
    So = SPEC['socket']
    top = SPEC['base']['height']
    m = geom.base('monolit')
    return on_bed(keep_above(m, top - So['depth'] - 3))


def heightfield_panel(t, px, back=0.0):
    """Closed solid from a thickness grid t[z, x] (mm), printed standing: x across, thickness along y."""
    nz, nx = t.shape
    xs = np.arange(nx) * px
    zs = (nz - 1 - np.arange(nz)) * px            # image row 0 at the top
    X, Z = np.meshgrid(xs, zs)
    front = np.stack([X, -t, Z], -1)              # relief faces the viewer (-y)
    rear = np.stack([X, np.full_like(t, back), Z], -1)
    V = np.concatenate([front.reshape(-1, 3), rear.reshape(-1, 3)])
    off = nz * nx
    idx = np.arange(off).reshape(nz, nx)
    a, b, c, d = idx[:-1, :-1], idx[:-1, 1:], idx[1:, :-1], idx[1:, 1:]
    f_front = np.concatenate([np.stack([a, c, b], -1).reshape(-1, 3), np.stack([b, c, d], -1).reshape(-1, 3)])
    f_rear = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([b, d, c], -1).reshape(-1, 3)]) + off
    sides = []
    for edge in (idx[0, :], idx[:, -1], idx[-1, ::-1], idx[::-1, 0]):      # walk the border once, clockwise
        e0, e1 = edge[:-1], edge[1:]
        sides.append(np.stack([e0, e0 + off, e1], -1))
        sides.append(np.stack([e1, e0 + off, e1 + off], -1))
    F = np.concatenate([f_front, f_rear, *sides])
    m = trimesh.Trimesh(V, F, process=True)
    trimesh.repair.fix_normals(m)          # one consistent, outward winding for the whole solid
    return m


def flat_lithophane(src, width=64.0, px=0.2):
    L = SPEC['shade']['shapes']['litho']
    with Image.open(src) as im:
        v = litofanie.litho_map(im.convert('RGB'), 'wrap') / 255.0
    H, W = v.shape
    band = litofanie.BAND
    # the part of the shade you see from the front: about a third of the way round, centred
    crop = v[band:H - band, int(W * 0.34):int(W * 0.66)]
    nx = int(round(width / px))
    nz = int(round(nx * crop.shape[0] / crop.shape[1]))
    crop = np.asarray(Image.fromarray((crop * 255).astype(np.uint8)).resize((nx, nz), Image.LANCZOS)) / 255.0
    t = L['t_min'] + (1 - crop) * (L['t_max'] - L['t_min'])
    # a 2.5 mm frame at full thickness keeps the edges straight and the panel stiff
    fr = int(round(2.5 / px))
    t[:fr, :] = t[-fr:, :] = t[:, :fr] = t[:, -fr:] = L['t_max']
    panel = heightfield_panel(t, px)
    # a foot so it stands on the plate: 12 mm deep, under the whole width
    w, h = (nx - 1) * px, (nz - 1) * px
    foot = trimesh.creation.box(extents=[w, 12.0, 2.4])
    foot.apply_translation([w / 2, -L['t_max'] / 2, 1.2])
    panel.apply_translation([0, 0, 2.0])               # overlaps the foot by 0.4 mm so they fuse
    return on_bed(geom.union(panel, foot)), (w, h)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for name, m in (('test-baioneta-abajur', bayonet_shade()), ('test-baioneta-soclu', bayonet_base())):
        assert m.is_watertight, name
        m.export(OUT / f'{name}.3mf')
        e = m.extents
        print(f'{name:24s} {e[0]:6.1f} x {e[1]:6.1f} x {e[2]:5.1f} mm  {m.volume / 1000:5.1f} cm3')
    m, (w, h) = flat_lithophane(HERE / 'mostra' / 'familie.png')
    assert m.is_watertight, 'litofanie'
    m.export(OUT / 'test-litofanie-plata.3mf')
    e = m.extents
    print(f'test-litofanie-plata     {e[0]:6.1f} x {e[1]:6.1f} x {e[2]:5.1f} mm  {m.volume / 1000:5.1f} cm3  (imagine {w:.0f} x {h:.0f} mm)')
