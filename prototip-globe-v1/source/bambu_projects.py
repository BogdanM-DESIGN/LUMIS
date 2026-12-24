"""Writes the Bambu Studio projects (.3mf) for the P2S, print settings included.
    python3 bambu_projects.py <resources/profiles/BBL of the BambuStudio source, tag v02.09.02.65>
The white and black project uses p2s_project_settings.json, the settings of the v008 lamp, which Bambu Studio has already accepted; each part
carries its own changes. The PETG and wood projects start from the official profiles for those materials."""
import json, math, sys, os, zipfile
import numpy as np, trimesh
PROF = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); STL, OUT = HERE + '/../print/stl', HERE + '/../print'
APP = '02.03.00.00'                 # the first series with the P2S: newer versions open it without a warning
STRIDE = 256 * 1.2                  # distance between two plates in Bambu Studio
META = {'name', 'inherits', 'type', 'from', 'setting_id', 'instantiation', 'include', 'description', 'renamed_from', 'version', 'is_custom_defined', 'url'}


def preset(kind, name):
    d = json.load(open(f'{PROF}/{kind}/{name}.json')); r = {}
    if d.get('inherits'): r = preset(kind, d['inherits'])
    for inc in d.get('include') or []: r.update({k: v for k, v in preset(kind, inc).items() if k not in ('_id', '_fid')})
    r.update({k: v for k, v in d.items() if k not in META and k != 'filament_id'})
    if d.get('setting_id'): r['_id'] = d['setting_id']
    if d.get('filament_id'): r['_fid'] = d['filament_id']
    return r


# left over in the official profiles, no longer known to Bambu Studio 2.9
OLD = '''adaptive_layer_height deretract_speed_extruder_change extruder_clearance_radius extruder_height_gap filament_contact_safe
filament_emission_safe filament_ingredients_safe filament_long_retractions_when_ec filament_retraction_distances_when_ec
layer_time_smoothing layer_time_smoothing_threshold only_one_wall_top'''.split()
MACHINE = 'Bambu Lab P2S 0.4 nozzle'
WHITE, WOOD, PETG = 'Bambu PLA Basic @BBL P2S', 'Bambu PLA Wood @BBL P2S', 'Generic PETG @BBL P2S'
F16, F20, FAST = '0.16mm High Quality @BBL P2S', '0.20mm High Quality @BBL P2S', '0.20mm Standard @BBL P2S'
SHADE = {'wall_loops': '4', 'wall_generator': 'arachne', 'sparse_infill_density': '100%', 'seam_position': 'back', 'brim_type': 'outer_only', 'brim_width': '5', 'enable_support': '0'}
BASE = {'wall_loops': '3', 'sparse_infill_density': '15%', 'sparse_infill_pattern': 'gyroid', 'seam_position': 'back', 'enable_support': '1', 'support_type': 'normal(auto)',
        'support_on_build_plate_only': '1', 'support_threshold_angle': '30', 'brim_type': 'no_brim'}
PLATE = {'wall_loops': '3', 'sparse_infill_density': '40%', 'sparse_infill_pattern': 'gyroid', 'seam_position': 'back', 'enable_support': '0', 'brim_type': 'no_brim'}
HOLDER = {'wall_loops': '4', 'sparse_infill_density': '40%', 'sparse_infill_pattern': 'gyroid', 'seam_position': 'back', 'enable_support': '0', 'brim_type': 'outer_only', 'brim_width': '4'}
KNOWN = json.load(open(HERE + '/p2s_project_settings.json'))
ALL = [('Shade, white', 'shade', SHADE, 1), ('Base, black', 'base', BASE, 2), ('Bottom plate, black', 'bottom_plate', PLATE, 2)]
# file: (colour, material or None for the known settings, profile, [(plate name, stl, changes for this part, filament)])
JOBS = {
    'LUMIS_globe_v1_bulb_holder_PETG': ('#D9D9D6', PETG, F20, [('Bulb holder', 'bulb_holder', HOLDER, 1)]),
    'LUMIS_globe_v1_white_black_FAST': (None, None, FAST, ALL),
    'LUMIS_globe_v1_white_black_QUALITY': (None, None, F16, ALL),
    'LUMIS_globe_v1_base_wood': ('#8E6642', WOOD, F16, [('Base, wood', 'base', BASE, 1), ('Bottom plate, wood', 'bottom_plate', PLATE, 1)]),
}
text = lambda v: [text(x) for x in v] if isinstance(v, list) else v if isinstance(v, str) else ('%g' % v)


def settings(fil, prof, colour):
    if fil is None:                                            # the known project; for another profile only what differs from its own one
        old, new = preset('process', KNOWN['print_settings_id']), preset('process', prof)
        return {**KNOWN, **{k: text(new[k]) for k in new if k in KNOWN and text(new[k]) != text(old.get(k, ''))}, 'print_settings_id': prof}
    m, f, p = preset('machine', MACHINE), preset('filament', fil), preset('process', prof)
    assert MACHINE in f['compatible_printers'] and MACHINE in p['compatible_printers']
    c = {}
    for d in (m, f, p): c.update({k: text(v) for k, v in d.items() if not k.startswith('_')})
    for k in ['compatible_printers', 'compatible_prints', 'compatible_printers_condition', 'compatible_prints_condition'] + OLD: c.pop(k, None)
    for k in {**m, **p}:                                       # same value, written the way Bambu Studio writes it
        if k in c and k in KNOWN and not k.startswith('filament') and type(KNOWN[k]) is type(c[k]) and (k in m or prof == KNOWN['print_settings_id']): c[k] = KNOWN[k]
    c.update({'name': 'project_settings', 'from': 'project', 'version': APP, 'printer_settings_id': MACHINE, 'print_settings_id': prof, 'filament_settings_id': [fil],
              'filament_ids': [f['_fid']], 'filament_colour': [colour], 'filament_self_index': ['1'] * len(f['filament_extruder_variant']), 'inherits_group': ['', '', ''],
              'different_settings_to_system': ['', '', ''], 'print_compatible_printers': [MACHINE], 'curr_bed_type': 'Textured PEI Plate'})
    return c


CT = '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n <Default Extension="png" ContentType="image/png"/>\n <Default Extension="gcode" ContentType="text/x.gcode"/>\n</Types>'
RL = '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>'
md = lambda k, v, n=4: ' ' * n + f'<metadata key="{k}" value="{v}"/>\n'

if __name__ == '__main__':
    for fn, (colour, fil, prof, plates) in JOBS.items():
        cfg = settings(fil, prof, colour); objs, items, mc, pl = '', '', '', ''; cols = math.ceil(math.sqrt(len(plates)))
        for i, (title, stl, own, ext) in enumerate(plates):
            assert all(k in KNOWN for k in own), own
            mid, oid = 2 * i + 1, 2 * i + 2; t = trimesh.load(f'{STL}/{stl}.stl'); assert t.is_watertight, stl
            lo, hi = t.bounds; mid_xy = (lo + hi) / 2; assert abs(lo[2]) < 1e-3
            x, y = 128 - mid_xy[0] + (i % cols) * STRIDE, 128 - mid_xy[1] - (i // cols) * STRIDE; assert max(hi[:2] - lo[:2]) < 236, stl
            V = ''.join('     <vertex x="%.7g" y="%.7g" z="%.7g"/>\n' % tuple(a) for a in t.vertices.tolist()); T = ''.join('     <triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(a) for a in t.faces.tolist())
            objs += f'  <object id="{mid}" type="model">\n   <mesh>\n    <vertices>\n{V}    </vertices>\n    <triangles>\n{T}    </triangles>\n   </mesh>\n  </object>\n  <object id="{oid}" type="model">\n   <components>\n    <component objectid="{mid}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n   </components>\n  </object>\n'
            items += f'  <item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {x:.6g} {y:.6g} 0" printable="1"/>\n'
            mc += (f'  <object id="{oid}">\n' + md('name', title) + md('extruder', ext) + ''.join(md(k, v) for k, v in own.items()) + f'    <part id="{mid}" subtype="normal_part">\n' + md('name', title, 6)
                   + md('matrix', '1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1', 6) + f'      <mesh_stat face_count="{len(t.faces)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n    </part>\n  </object>\n')
            pl += ('  <plate>\n' + md('plater_id', i + 1) + md('plater_name', title) + md('locked', 'false') + md('bed_type', 'Textured PEI Plate') + '    <model_instance>\n' + md('object_id', oid, 6) + md('instance_id', 0, 6) + md('identify_id', 100 + i, 6) + '    </model_instance>\n  </plate>\n')
        model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">\n'
                 f' <metadata name="Application">BambuStudio-{cfg["version"]}</metadata>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n <metadata name="Title">LUMIS Globe, prototype 1</metadata>\n <metadata name="CreationDate">2026-12-24</metadata>\n <metadata name="ModificationDate">2026-12-24</metadata>\n'
                 ' <resources>\n' + objs + ' </resources>\n <build>\n' + items + ' </build>\n</model>\n')
        with zipfile.ZipFile(f'{OUT}/{fn}.3mf', 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for n, s in (('[Content_Types].xml', CT), ('_rels/.rels', RL), ('3D/3dmodel.model', model), ('Metadata/project_settings.config', json.dumps(cfg, indent=4, sort_keys=True, ensure_ascii=False)),
                         ('Metadata/model_settings.config', '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + mc + pl + '</config>\n')):
                zi = zipfile.ZipInfo(n, (2026, 12, 24, 8, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED; z.writestr(zi, s, compresslevel=9)
        print(f'{fn}: {len(plates)} plate(s), {len(cfg)} settings, {os.path.getsize(f"{OUT}/{fn}.3mf")/1e6:.1f} MB')
