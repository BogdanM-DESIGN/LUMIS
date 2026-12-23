"""Write lampa-twist_v008.blend: six printed parts, two magnets, bulb and socket, felt, cable, camera, lights and the cap's movement."""
import sys; sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import os
import lamp4; lamp4.RES = .62
from lamp8 import *
import os; OUT = os.environ.get("LAMP_OUT", __import__("os").path.dirname(__import__("os").path.abspath(__file__)) + "/lampa-twist_v008_new.blend")
assert "v008" in OUT
bpy.ops.wm.read_factory_settings(use_empty=True) if False else None
reset(); sc = bpy.context.scene; sc.unit_settings.system = "METRIC"; sc.unit_settings.length_unit = "MILLIMETERS"; sc.name = "v008 Swirl, bulb"
for c_ in list(bpy.data.collections): bpy.data.collections.remove(c_)
def into(name, objs, hide=False):
    c_ = bpy.data.collections.new(name); sc.collection.children.link(c_)
    for o in objs:
        for u in list(o.users_collection): u.objects.unlink(o)
        c_.objects.link(o)
    return c_
p = build8("White Oak", 0.0, power=.75)
into("Print in wood PLA", [p[k] for k in ("body", "margin", "top")]); into("Print in white PLA", [p[k] for k in ("shade", "holder", "plate")]); into("Bought parts", [p["socket"], p["neck"], p["bulb"], cable(), p["mag1"], p["mag2"]] + [o for o in bpy.data.objects if o.name.startswith("felt")])
# Play the timeline: the cap opens and closes again (rotation only, nothing else moves).
sc.frame_start, sc.frame_end = 1, 120
p["mag2"].parent = p["top"]
for f in range(1, 121):
    x = min(max((f - 8) / 46, 0), 1) if f <= 60 else 1 - min(max((f - 66) / 46, 0), 1); p["top"].rotation_euler.z = math.radians(STEP * x * x * (3 - 2 * x)); p["top"].keyframe_insert("rotation_euler", index=2, frame=f)
sc.frame_set(1)
studio(False); camera(25, 20, .131, 1.12, 100); into("Studio", [o for o in bpy.data.objects if o.type in ("LIGHT", "CAMERA") or o.name.startswith("backdrop")]); bpy.data.objects["backdrop"].location.z = -1.25 * MM
for a in ("meshes", "materials", "curves"):
    for d in list(getattr(bpy.data, a)):
        if not d.users: getattr(bpy.data, a).remove(d)
sc.render.engine = "CYCLES"; sc.cycles.samples = 256; sc.render.resolution_x, sc.render.resolution_y = 900, 1200
assert not os.path.exists(OUT) or 'again' in sys.argv; bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); print("SAVED", OUT, round(os.path.getsize(OUT) / 1e6, 1), "MB")
