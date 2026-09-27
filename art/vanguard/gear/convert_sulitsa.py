"""Blender 5.2 only, once per download: the author's sulitsa.FBX (ASCII FBX 7400, which Blender 4.4's
importer refuses) read with 5.2's FBX importer and written as a binary .glb to art/vanguard/gear/_source/
(git-ignored), where the 4.4 pipeline (prepare_sulitsa.py) reads it. The original is only read.

  "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" --background --factory-startup \
      --python-exit-code 1 --python art/vanguard/gear/convert_sulitsa.py -- <path to sulitsa.FBX>
"""

import hashlib
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SOURCE = Path(ARGS[0] if ARGS else Path.home() / "Downloads" / "sulitsa.FBX")
OUT = HERE / "_source" / "sulitsa.glb"


def main():
    assert SOURCE.exists(), SOURCE
    digest = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.fbx_import(filepath=str(SOURCE))
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(OUT), export_format="GLB", export_apply=True, export_yup=True,
                              export_materials="EXPORT", export_texcoords=True, export_normals=True)
    print("## converted", json.dumps({
        "source": str(SOURCE), "source_bytes": SOURCE.stat().st_size, "source_sha256": digest,
        "blender": bpy.app.version_string, "out": str(OUT), "out_bytes": OUT.stat().st_size,
        "objects": [{"name": o.name, "vertices": len(o.data.vertices), "polygons": len(o.data.polygons),
                     "uv_layers": [u.name for u in o.data.uv_layers],
                     "materials": [m.name for m in o.data.materials if m]} for o in meshes],
        "world_bbox_m": [list(map(lambda x: round(x, 4), lo)), list(map(lambda x: round(x, 4), hi))]}))


main()
