"""Writes print/LUMIS_globe_v1_RAPID_white_black.3mf for the P2S. The general settings are those of prototype 1's FAST project, unchanged;
every part carries its own changes.     python3 fast_project.py   (after globe_fast.py; numpy, trimesh)
    python3 fast_project.py tree|normal   the same with supports inside the shade, under the mouth, where the wall leans in most"""
import os, sys, zipfile, json
import numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); V1 = HERE + '/../../prototip-globe-v1/print/'
KIND = sys.argv[1] if len(sys.argv) > 1 else ''; assert KIND in ('', 'tree', 'normal')
OUT = HERE + '/../print/LUMIS_globe_v1_RAPID_' + (f'{KIND}_supports_' if KIND else '') + 'white_black.3mf'; STRIDE = 256 * 1.2
SHADE = {'wall_loops': '4', 'wall_generator': 'arachne', 'outer_wall_line_width': '0.5', 'outer_wall_speed': '150', 'sparse_infill_density': '100%', 'seam_position': 'back', 'brim_type': 'outer_only', 'brim_width': '5', 'enable_support': '0'}
BASE = {'wall_loops': '2', 'sparse_infill_density': '15%', 'sparse_infill_pattern': 'grid', 'top_shell_layers': '4', 'seam_position': 'back', 'enable_support': '1', 'support_type': 'normal(auto)',
        'support_on_build_plate_only': '1', 'support_threshold_angle': '30', 'brim_type': 'no_brim'}
PLATE = {'layer_height': '0.28', 'wall_loops': '3', 'sparse_infill_density': '20%', 'sparse_infill_pattern': 'grid', 'top_shell_layers': '3', 'top_shell_thickness': '0', 'seam_position': 'back', 'enable_support': '0', 'brim_type': 'no_brim'}
PARTS = [('Shade, white', HERE + '/../print/stl/shade_fast.stl', SHADE, 1), ('Base, black', HERE + '/../print/stl/base_fast.stl', BASE, 2), ('Bottom plate, black', V1 + 'stl/bottom_plate.stl', PLATE, 2)]
SUPPORT_FROM = 186.0         # height in the print from which the inside gets supports; it leans in by 40 to 49 degrees there
if KIND: SHADE.update(enable_support='1', support_type=KIND + '(manual)', support_on_build_plate_only='1')


def painted(t):
    """The triangles of the inside that face down near the mouth. Only these are painted, so no support can touch the outside."""
    c, n = t.triangles_center, t.face_normals; return (c[:, 2] > SUPPORT_FROM) & (n[:, 2] < -.2) & (n[:, 0] * c[:, 0] + n[:, 1] * c[:, 1] < 0)


md = lambda k, v, n=4: ' ' * n + f'<metadata key="{k}" value="{v}"/>\n'

if __name__ == '__main__':
    old = zipfile.ZipFile(V1 + 'LUMIS_globe_v1_white_black_FAST.3mf'); cfg = json.loads(old.read('Metadata/project_settings.config')); head = old.read('3D/3dmodel.model').decode().split(' <resources>')[0]
    objs = items = mc = pl = ''
    for i, (title, stl, own, ext) in enumerate(PARTS):
        assert all(k in cfg for k in own), [k for k in own if k not in cfg]
        t = trimesh.load(stl); assert t.is_watertight; lo, hi = t.bounds; m = (lo + hi) / 2; assert abs(lo[2]) < 1e-3 and max(hi[:2] - lo[:2]) < 236
        mid, oid = 2 * i + 1, 2 * i + 2; x, y = 128 - m[0] + (i % 2) * STRIDE, 128 - m[1] - (i // 2) * STRIDE
        V = ''.join('     <vertex x="%.7g" y="%.7g" z="%.7g"/>\n' % tuple(a) for a in t.vertices.tolist()); paint = painted(t) if KIND and own is SHADE else np.zeros(len(t.faces), bool)
        T = ''.join('     <triangle v1="%d" v2="%d" v3="%d"%s/>\n' % (*a, ' paint_supports="4"' if p else '') for a, p in zip(t.faces.tolist(), paint.tolist()))
        if paint.any(): print(title, 'painted for supports: %.0f mm2, from %.0f to %.0f mm height' % (t.area_faces[paint].sum(), t.vertices[t.faces[paint]][..., 2].min(), t.vertices[t.faces[paint]][..., 2].max()))
        objs += f'  <object id="{mid}" type="model">\n   <mesh>\n    <vertices>\n{V}    </vertices>\n    <triangles>\n{T}    </triangles>\n   </mesh>\n  </object>\n  <object id="{oid}" type="model">\n   <components>\n    <component objectid="{mid}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n   </components>\n  </object>\n'
        items += f'  <item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {x:.6g} {y:.6g} 0" printable="1"/>\n'
        mc += (f'  <object id="{oid}">\n' + md('name', title) + md('extruder', ext) + ''.join(md(k, v) for k, v in own.items()) + f'    <part id="{mid}" subtype="normal_part">\n' + md('name', title, 6)
               + md('matrix', '1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1', 6) + f'      <mesh_stat face_count="{len(t.faces)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n    </part>\n  </object>\n')
        pl += ('  <plate>\n' + md('plater_id', i + 1) + md('plater_name', title) + md('locked', 'false') + md('bed_type', 'Textured PEI Plate') + '    <model_instance>\n' + md('object_id', oid, 6) + md('instance_id', 0, 6) + md('identify_id', 100 + i, 6) + '    </model_instance>\n  </plate>\n')
    head = head.replace('LUMIS Globe, prototype 1', 'LUMIS Globe, prototype 1, faster version')
    new = {'3D/3dmodel.model': head + ' <resources>\n' + objs + ' </resources>\n <build>\n' + items + ' </build>\n</model>\n', 'Metadata/model_settings.config': '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + mc + pl + '</config>\n'}
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for e in old.infolist(): z.writestr(e.filename, new.get(e.filename) or old.read(e.filename))
    print(os.path.basename(OUT), '%.1f MB' % (os.path.getsize(OUT) / 1e6))
