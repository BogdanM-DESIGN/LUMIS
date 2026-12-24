"""Build the lamp and write the Blender file and one 3MF per printed part, standing the way it prints.
blender -b --factory-startup --python-exit-code 1 --python source/save.py      (Q=.75 is the mesh quality of the saved files)"""
import sys, os; os.environ.setdefault("Q", ".75"); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from lamps import *; import batch_export as be
D = os.path.dirname(HERE) + "/"; NAME = "lumis-lampa-caramida_v001"; OUT = D + NAME + ".blend"
reset(); sc = bpy.context.scene; sc.unit_settings.system = "METRIC"; sc.unit_settings.length_unit = "MILLIMETERS"; sc.name = NAME
for c_ in list(bpy.data.collections): bpy.data.collections.remove(c_)
p = lamp2(); bpy.context.view_layer.update(); parts = [k for k in p if k in ("base", "plate", "ring", "shade", "top", "holder")]
tmp = []
for k in parts: q = p[k].copy(); q.data = p[k].data.copy(); q.name = p[k].name.lower().replace(" ", "_"); sc.collection.objects.link(q); q.matrix_world = Matrix.Rotation(math.pi, 4, "X") if k == "plate" else Matrix(); tmp.append(q)
bpy.context.view_layer.update(); os.makedirs(D + "print", exist_ok=True); r = be.export(tmp, D + "print", formats=("3mf",), drop_to_bed=True, overwrite=True); print("EXPORT", str(r)[:1500])
for q in tmp: m = q.data; bpy.data.objects.remove(q); bpy.data.meshes.remove(m)
def into(name, objs):
    c_ = bpy.data.collections.new(name); sc.collection.children.link(c_)
    for o in objs:
        for u in list(o.users_collection): u.objects.unlink(o)
        c_.objects.link(o)
for k, o in p.items():
    if k[0] != "_" and k != "cable": o.location.z += 1.2 * MM
wood_ = [k for k in parts if k in ("base", "plate", "ring")]
into("Print in wood PLA", [p[k] for k in wood_]); into("Print in matte white PLA", [p[k] for k in parts if k not in wood_]); into("Bought parts", [o for k, o in p.items() if k[0] != "_" and k not in parts])
studio(True, az=24, h=.2); camera(24, 13, 0, 1.15, 100, target=(0, 0, .068)); v = sc.view_settings; v.exposure, v.white_balance_temperature, v.white_balance_tint = .55, 5400, 6
into("Studio", [o for o in bpy.data.objects if o.type in ("LIGHT", "CAMERA") or o.name.startswith("backdrop")])
for a in ("meshes", "materials", "curves"):
    for d in list(getattr(bpy.data, a)):
        if not d.users: getattr(bpy.data, a).remove(d)
for sp in (x for s_ in bpy.data.screens for ar in s_.areas for x in ar.spaces if x.type == "FILE_BROWSER" and x.params): sp.params.directory = b"//"
sc.render.filepath = "//"; sc.render.engine = "CYCLES"; sc.cycles.samples = 128; sc.render.resolution_x, sc.render.resolution_y = (1200, 825)
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); print("SAVED", NAME, round(os.path.getsize(OUT) / 1e6, 1), "MB")
