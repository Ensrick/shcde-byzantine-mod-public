"""Read-only geometry probe for naminoff's CC BY Armored Horse Sketchfab download.

Run with Blender 4.4 in background mode. Outputs only to this candidate's _work/.
"""

import json
import sys
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ARCHIVE = Path(r"C:\Users\danjo\Downloads\armored-horse.zip")
WORK = HERE / "_work"


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    dae = WORK / "model.dae"
    with ZipFile(ARCHIVE) as outer:
        with ZipFile(BytesIO(outer.read("source/model.zip"))) as inner:
            dae.write_bytes(inner.read("model/model.dae"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.collada_import(filepath=str(dae))
    rows = []
    for o in bpy.context.scene.objects:
        if o.type != "MESH":
            continue
        corners = [o.matrix_world @ Vector(v) for v in o.bound_box]
        rows.append({
            "name": o.name,
            "verts": len(o.data.vertices),
            "faces": len(o.data.polygons),
            "materials": [m.name if m else None for m in o.data.materials],
            "bounds_world": [[round(min(v[i] for v in corners), 4), round(max(v[i] for v in corners), 4)] for i in range(3)],
            "parent": o.parent.name if o.parent else None,
            "modifiers": [(m.name, m.type) for m in o.modifiers],
        })
    out = {"archive": str(ARCHIVE), "source": "model/model.dae", "objects": rows}
    p = WORK / "import.json"
    p.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
