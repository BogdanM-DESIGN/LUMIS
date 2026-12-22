"""Scrie proiectele Bambu Studio (.3mf) pentru P2S, cu setarile de print incluse.
Folosire: python proiecte.py <resources/profiles/BBL din sursa BambuStudio> <folder cu STL> <folder iesire>"""
import json, sys, os, zipfile
import numpy as np, trimesh
PROF, STL, OUT = sys.argv[1:4]
APP = "02.03.00.00"      # prima serie cu P2S: nicio versiune mai noua nu avertizeaza la deschidere
META = {'name','inherits','type','from','setting_id','instantiation','include','description','renamed_from','version','is_custom_defined','url'}
def preset(kind, name):
    d = json.load(open(f'{PROF}/{kind}/{name}.json')); r = {}
    if d.get('inherits'): r = preset(kind, d['inherits'])
    for inc in d.get('include') or []:
        r.update({k: v for k, v in preset(kind, inc).items() if k not in ('_id','_fid')})
    r.update({k: v for k, v in d.items() if k not in META and k != 'filament_id'})
    if d.get('setting_id'): r['_id'] = d['setting_id']
    if d.get('filament_id'): r['_fid'] = d['filament_id']
    return r
# chei ramase in profilurile oficiale, pe care Bambu Studio 2.9 nu le mai recunoaste
VECHI = '''adaptive_layer_height deretract_speed_extruder_change extruder_clearance_radius extruder_height_gap filament_contact_safe
filament_emission_safe filament_ingredients_safe filament_long_retractions_when_ec filament_retraction_distances_when_ec
layer_time_smoothing layer_time_smoothing_threshold only_one_wall_top'''.split()
MACH, FIL = 'Bambu Lab P2S 0.4 nozzle', 'Bambu PLA Basic @BBL P2S'
F16, F20 = '0.16mm High Quality @BBL P2S', '0.20mm High Quality @BBL P2S'
SUBTIRE = {'wall_generator':'arachne','seam_position':'back','brim_type':'outer_only'}
ABAJUR   = (F16, {**SUBTIRE, 'wall_loops':'2','brim_width':'6'})
INTERIOR = (F20, {**SUBTIRE, 'wall_loops':'2','brim_width':'5'})
SOCLU    = (F20, {'wall_loops':'3','wall_generator':'classic','seam_position':'back'})
# fisier: (nume placa, culoare, profil, [(stl, x, y)])
P = {
 '1-test-guler-alb':   ('Test guler', '#FFFFFF', ABAJUR,   [('V1_test_white_collar',128,128)]),
 '2-test-soclu-negru': ('Test soclu', '#000000', SOCLU,    [('V1_test_black_socket',128,128)]),
 '3-abajur-alb':       ('Abajur',     '#FFFFFF', ABAJUR,   [('V1_white_shade',128,128)]),
 '4-interior-alb':     ('Interior',   '#FFFFFF', INTERIOR, [('V1_white_post',188,140),('V1_white_diffuser',92,192),('V1_white_ring',92,90)]),
 '5-soclu-negru':      ('Soclu',      '#000000', SOCLU,    [('V1_black_base',76,176),('V1_black_bottom',182,72)]),
}
def aslist(v): return v if isinstance(v, list) else [v]
def settings(prof, over, color):
    m, f, p = preset('machine', MACH), preset('filament', FIL), preset('process', prof)
    base = {k: v for k, v in p.items() if not k.startswith('_')}
    changed = sorted(k for k, v in over.items() if base.get(k) != v)
    c = {}
    for d in (m, f, p): c.update({k: v for k, v in d.items() if not k.startswith('_')})
    comp = c.pop('compatible_printers', None); c.pop('compatible_prints', None); c.pop('compatible_printers_condition', None)
    c.pop('compatible_prints_condition', None)
    for k in VECHI: c.pop(k, None)
    c.update(over)
    c.update({'name':'project_settings','from':'project','version':APP,
      'printer_settings_id':MACH,'print_settings_id':prof,'filament_settings_id':[FIL],'filament_ids':[f['_fid']],
      'filament_colour':[color],'filament_self_index':['1']*len(f['filament_extruder_variant']),
      'inherits_group':['','',''],'different_settings_to_system':[';'.join(changed),'',''],
      'print_compatible_printers':[MACH],'curr_bed_type':'Textured PEI Plate'})
    return c, changed
CT='<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n <Default Extension="png" ContentType="image/png"/>\n <Default Extension="gcode" ContentType="text/x.gcode"/>\n</Types>'
RL='<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>'
os.makedirs(OUT, exist_ok=True)
for fn,(plate,color,(prof,over),parts) in P.items():
    cfg, changed = settings(prof, over, color)
    objs=[]; items=[]; mc=[]; inst=[]
    for i,(stl,x,y) in enumerate(parts):
        mid, oid = 2*i+1, 2*i+2
        t = trimesh.load(f'{STL}/{stl}.stl'); assert t.is_watertight, stl
        lo, hi = t.bounds; c = (lo+hi)/2; assert abs(lo[2])<1e-3, (stl, lo)
        assert abs(c[0])<3 and abs(c[1])<3, (stl,c)
        v = t.vertices.astype(np.float32); ext = (hi-lo)
        assert x+lo[0]>8 and x+hi[0]<248 and y+lo[1]>8 and y+hi[1]<248, stl
        V=''.join('     <vertex x="%.9g" y="%.9g" z="%.9g"/>\n'%tuple(a) for a in v.tolist())
        T=''.join('     <triangle v1="%d" v2="%d" v3="%d"/>\n'%tuple(a) for a in t.faces.tolist())
        objs.append(f'  <object id="{mid}" type="model">\n   <mesh>\n    <vertices>\n{V}    </vertices>\n    <triangles>\n{T}    </triangles>\n   </mesh>\n  </object>\n'
          f'  <object id="{oid}" type="model">\n   <components>\n    <component objectid="{mid}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n   </components>\n  </object>\n')
        items.append(f'  <item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {x} {y} {-float(lo[2]):.9g}" printable="1"/>\n')
        mc.append(f'  <object id="{oid}">\n    <metadata key="name" value="{stl}"/>\n    <metadata key="extruder" value="1"/>\n    <part id="{mid}" subtype="normal_part">\n      <metadata key="name" value="{stl}"/>\n      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n      <mesh_stat face_count="{len(t.faces)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n    </part>\n  </object>\n')
        inst.append(f'    <model_instance>\n      <metadata key="object_id" value="{oid}"/>\n      <metadata key="instance_id" value="0"/>\n      <metadata key="identify_id" value="{100+i}"/>\n    </model_instance>\n')
    model=('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">\n'
      f' <metadata name="Application">BambuStudio-{APP}</metadata>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n <metadata name="Title">LUMIS Twist V1: {plate}</metadata>\n <metadata name="CreationDate">2026-12-22</metadata>\n <metadata name="ModificationDate">2026-12-22</metadata>\n'
      ' <resources>\n'+''.join(objs)+' </resources>\n <build>\n'+''.join(items)+' </build>\n</model>\n')
    mcfg='<?xml version="1.0" encoding="UTF-8"?>\n<config>\n'+''.join(mc)+f'  <plate>\n    <metadata key="plater_id" value="1"/>\n    <metadata key="plater_name" value="{plate}"/>\n    <metadata key="locked" value="false"/>\n    <metadata key="bed_type" value="Textured PEI Plate"/>\n'+''.join(inst)+'  </plate>\n</config>\n'
    with zipfile.ZipFile(f'{OUT}/{fn}.3mf','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for n,s in (('[Content_Types].xml',CT),('_rels/.rels',RL),('3D/3dmodel.model',model),('Metadata/project_settings.config',json.dumps(cfg,indent=4,sort_keys=True,ensure_ascii=False)),('Metadata/model_settings.config',mcfg)):
            zi=zipfile.ZipInfo(n,(2026,12,22,12,0,0)); zi.compress_type=zipfile.ZIP_DEFLATED; z.writestr(zi,s,compresslevel=9)
    print(f'{fn}: {prof} | schimbate: {", ".join(f"{k}={over[k]}" for k in changed)} | {len(cfg)} chei | {os.path.getsize(f"{OUT}/{fn}.3mf")/1e6:.1f} MB')
