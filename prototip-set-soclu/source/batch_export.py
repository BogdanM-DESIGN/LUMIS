"""Export meshes for printing as binary STL and/or 3MF, in millimetres, one file per object.

blender -b FILE.blend --python-exit-code 1 --python batch_export.py -- --out DIR
        [--formats stl,3mf] [--objects A B] [--collection C] [--drop-to-bed] [--overwrite]

Writes from the evaluated mesh, so it needs no selection and changes nothing in the scene.
Every file is read back and its size compared with the model before it counts as exported.
"""
import argparse
import os
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c  # noqa: E402

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
STL = np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])


def write_stl(path, v, t):
    p = v[t]
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)
    rec = np.zeros(len(t), STL)
    rec["n"], rec["v"] = n, p.reshape(-1, 9)
    with open(path, "wb") as f:
        f.write(b"binary STL, millimetres".ljust(80, b" ") + struct.pack("<I", len(t)))
        f.write(rec.tobytes())


def read_stl_size(path):
    raw = open(path, "rb").read()
    n = struct.unpack("<I", raw[80:84])[0]
    return n, np.ptp(np.frombuffer(raw[84:], STL, n)["v"].reshape(-1, 3), axis=0)


def write_3mf(path, name, v, t):
    from xml.sax.saxutils import quoteattr
    vs = "".join('<vertex x="%.5f" y="%.5f" z="%.5f"/>' % tuple(p) for p in v.tolist())
    ts = "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(p) for p in t.tolist())
    model = (f'<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="{CORE}">'
             f'<resources><object id="1" type="model" name={quoteattr(name)}><mesh><vertices>{vs}</vertices>'
             f'<triangles>{ts}</triangles></mesh></object></resources><build><item objectid="1"/></build></model>')
    types = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/'
             'content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.'
             'relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.'
             '3dmanufacturing-3dmodel+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/'
            '2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", types)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)


def read_3mf_size(path):
    pts, tris = [], 0
    with zipfile.ZipFile(path) as z, z.open("3D/3dmodel.model") as f:
        for _, e in ET.iterparse(f):
            if e.tag == f"{{{CORE}}}vertex":
                pts.append([float(e.get(a)) for a in "xyz"])
            elif e.tag == f"{{{CORE}}}triangle":
                tris += 1
            e.clear()
    return tris, np.ptp(np.array(pts), axis=0)


def export(objects, out_dir, formats=("stl", "3mf"), drop_to_bed=False, overwrite=False):
    dg = bpy.context.evaluated_depsgraph_get()
    results = []
    for o in objects:
        v, t = c.triangles_mm(o, dg)
        if not len(t):
            results.append({"object": o.name, "error": "no faces (unrealized instances, or an empty mesh)"})
            continue
        if drop_to_bed:
            lo, hi = v.min(axis=0), v.max(axis=0)
            v = v - [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]
        want = np.ptp(v[np.unique(t)], axis=0)
        stem = re.sub(r"[^\w.-]+", "_", o.name).strip("_") or "object"
        for fmt in formats:
            path = c.safe_out(os.path.join(out_dir, f"{stem}.{fmt}"), overwrite)
            if fmt == "stl":
                write_stl(path, v, t)
                n, got = read_stl_size(path)
            else:
                write_3mf(path, o.name, v, t)
                n, got = read_3mf_size(path)
            ok = n == len(t) and bool(np.allclose(got, want, atol=0.01))
            results.append({"object": o.name, "file": path, "triangles": n, "size_mm": np.round(got, 3).tolist(),
                            "verified": ok, "kb": os.path.getsize(path) // 1024})
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--formats", default="stl,3mf")
    p.add_argument("--objects", nargs="*")
    p.add_argument("--collection")
    p.add_argument("--drop-to-bed", action="store_true")
    p.add_argument("--overwrite", action="store_true")
    a = p.parse_args(c.cli_args())
    fmts = a.formats.lower().split(",")
    if set(fmts) - {"stl", "3mf"}:
        raise SystemExit("formats: stl, 3mf")
    res = export(c.pick_meshes(a.objects, a.collection), a.out, fmts, a.drop_to_bed, a.overwrite)
    c.emit(res)
    if not res or any(not r.get("verified") for r in res):
        raise RuntimeError("some exports failed")
