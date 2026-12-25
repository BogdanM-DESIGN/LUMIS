"""One Blender file and the print parts of one lamp. save.py KIND"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); T0 = time.time()
from table import *; import batch_export as be
kind = sys.argv[-1]; SLUG = {"wave": "wave", "twist": "twist", "ribbed": "ribbed", "litho": "litofanie", "swirl": "twist-cap", "globe": "globe", "bwave": "sphere-wave", "btwist": "sphere-twist", "bribbed": "sphere-ribbed"}[kind]; OD = os.environ.get("OUT_DIR", D + "../lampi/") + SLUG + "/"; os.makedirs(OD + "print", exist_ok=True); OUT = OD + f"lumis-table-{SLUG}_v001.blend"; assert not os.path.exists(OUT), "never overwrite a finished lamp file"
reset(); sc = bpy.context.scene; sc.unit_settings.system = "METRIC"; sc.unit_settings.length_unit = "MILLIMETERS"; sc.name = "LUMIS " + LAMPS[kind]
for c_ in list(bpy.data.collections): bpy.data.collections.remove(c_)
p = lamp(kind); bpy.context.view_layer.update(); parts = [k for k in ("shade", "ring", "base", "plate", "holder", "valleys", "waves") if k in p]; tmp = []
for k in parts: q = p[k].copy(); q.data = p[k].data.copy(); q.name = p[k].name.lower().replace(" ", "_"); sc.collection.objects.link(q); q.matrix_world = p["_pose"].get(k, Matrix()); tmp.append(q)
bpy.context.view_layer.update(); r = be.export(tmp, OD + "print", formats=("3mf",), drop_to_bed=True, overwrite=True); print("EXPORT", kind, str(r)[:1500])
for q in tmp: m = q.data; bpy.data.objects.remove(q); bpy.data.meshes.remove(m)
def into(name, objs):
    c_ = bpy.data.collections.new(name); sc.collection.children.link(c_)
    for o in objs:
        for u in list(o.users_collection): u.objects.unlink(o)
        c_.objects.link(o)
for k, o in p.items():
    if k[0] != "_" and k != "cable": o.location.z += 1.2 * MM
wood_ = [k for k in ("base", "plate", "ring", "waves") if k in p]; into("Print in wood PLA", [p[k] for k in wood_]); into("Print in matte white PLA", [p[k] for k in parts if k not in wood_]); into("Bought parts", [o for k, o in p.items() if k[0] != "_" and k not in parts])
if kind == "litho": m = photo_lit(); m.use_fake_user = True
studio(True, az=28, h=.2); camera(28, 14, 0, 1.22, 100, target=(0, 0, p["_top"] / 2 * MM - .003)); v = sc.view_settings; v.exposure, v.white_balance_temperature, v.white_balance_tint = .55, 5400, 6
into("Studio", [o for o in bpy.data.objects if o.type in ("LIGHT", "CAMERA") or o.name.startswith("backdrop")])
for a in ("meshes", "materials", "curves"):
    for d in list(getattr(bpy.data, a)):
        if not d.users: getattr(bpy.data, a).remove(d)
for sp in (x for s_ in bpy.data.screens for ar in s_.areas for x in ar.spaces if x.type == "FILE_BROWSER" and x.params): sp.params.directory = b"//"
sc.render.filepath = "//"; sc.render.engine = "CYCLES"; sc.cycles.samples = 128; sc.render.resolution_x, sc.render.resolution_y = 900, 1200
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); print("SAVED", kind, round(os.path.getsize(OUT) / 1e6, 1), "MB", round(time.time() - T0), "s")
