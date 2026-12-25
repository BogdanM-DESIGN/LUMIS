"""Shared helpers. Everything here is read-only for the open scene unless the name says otherwise."""
import json
import os
import sys

import bpy
import numpy as np


def cli_args():
    """Arguments after `--` on the Blender command line."""
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def mm_per_unit(scene=None):
    """Millimetres in one Blender unit, honouring the scene's Unit Scale."""
    return 1000.0 * (scene or bpy.context.scene).unit_settings.scale_length


def triangles_mm(obj, depsgraph=None, scene=None):
    """(vertices float64 Nx3 in world mm, triangles int32 Mx3) of the object with its modifiers applied.

    Uses the viewport state of modifiers. Winding is fixed for mirrored (negative) scale.
    """
    depsgraph = depsgraph or bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(depsgraph)
    me = ev.to_mesh()
    if me is None:
        return np.zeros((0, 3)), np.zeros((0, 3), np.int32)
    me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    tri = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", tri)
    tri = tri.reshape(-1, 3)
    m = np.array(ev.matrix_world, dtype=np.float64)
    ev.to_mesh_clear()
    v = (co.reshape(-1, 3).astype(np.float64) @ m[:3, :3].T + m[:3, 3]) * mm_per_unit(scene)
    if np.linalg.det(m[:3, :3]) < 0:
        tri = tri[:, ::-1].copy()
    return v, tri


def world_bounds(objects, depsgraph=None):
    """(min, max) corners in Blender units over evaluated objects."""
    from mathutils import Vector
    depsgraph = depsgraph or bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in objects:
        ev = o.evaluated_get(depsgraph)
        pts += [ev.matrix_world @ Vector(c) for c in ev.bound_box]
    if not pts:
        raise ValueError("no objects to measure")
    a = np.array(pts)
    return a.min(axis=0), a.max(axis=0)


def pick_meshes(names=None, collection=None):
    """Mesh-like objects by name, by collection, else every visible one."""
    kinds = {"MESH", "CURVE", "SURFACE", "FONT", "META"}
    if names:
        missing = [n for n in names if n not in bpy.data.objects]
        if missing:
            raise SystemExit(f"no such object: {', '.join(missing)}")
        return [bpy.data.objects[n] for n in names]
    pool = bpy.data.collections[collection].all_objects if collection else bpy.context.view_layer.objects
    return [o for o in pool if o.type in kinds and (collection or o.visible_get()) and not o.hide_render]


def solo(objects):
    """Hide every other mesh from the render. For background runs, where the file is not saved."""
    keep = set(objects)
    for o in bpy.context.scene.objects:
        if o.type in {"MESH", "CURVE", "SURFACE", "FONT", "META"} and o not in keep:
            o.hide_render = True


def enable_gpu(scene=None, order=("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"), change_user_prefs=False):
    """Use the GPU for Cycles. Returns the backend used, or 'CPU'.

    Compute devices live in the user's Preferences, so in a normal Blender window this
    does nothing unless change_user_prefs=True. Get the user's permission first.
    """
    scene = scene or bpy.context.scene
    if not bpy.app.background and not change_user_prefs:
        return scene.cycles.device
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in order:
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        hits = [d for d in prefs.devices if d.type == kind]
        if hits:
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            return kind
    prefs.compute_device_type = "NONE"
    scene.cycles.device = "CPU"
    return "CPU"


def safe_out(path, overwrite=False):
    """Absolute output path; refuses to replace a file unless told to."""
    path = os.path.abspath(bpy.path.abspath(path))
    if os.path.exists(path) and not overwrite:
        raise SystemExit(f"refusing to overwrite {path} (pass --overwrite)")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def emit(data, json_path=None, overwrite=False):
    """Print one JSON result, and write it to a file when asked."""
    text = json.dumps(data, indent=1, default=str)
    print("RESULT " + text)
    if json_path:
        with open(safe_out(json_path, overwrite), "w") as f:
            f.write(text)
