"""Run headlessly: blender -b --python art/shared_gear/spathion_r1/test_append_asset.py"""

import bpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from append_asset import append_spathion


bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

first = append_spathion(bpy.context.collection)
second = append_spathion(bpy.context.collection)
for kit in (first, second):
    drawn, sheathed = kit["drawn_root"], kit["sheathed_root"]
    assert tuple(drawn.location) == (0.0, 0.0, 0.0)
    assert tuple(sheathed.location) == (0.0, 0.0, 0.0)
    assert all(obj.parent == drawn for obj in kit["drawn_sword"])
    assert all(obj.parent == sheathed for obj in kit["sheathed_sword"] + kit["scabbard"])
    assert len(kit["drawn_sword"]) == 12
    assert len(kit["sheathed_sword"]) == 11
    assert len(kit["scabbard"]) == 7
    assert all(obj.type == "MESH" for group in
               ("drawn_sword", "sheathed_sword", "scabbard") for obj in kit[group])
    assert all(obj.name in bpy.context.collection.objects for group in
               ("drawn_sword", "sheathed_sword", "scabbard") for obj in kit[group])
assert first["drawn_root"] != second["drawn_root"]
assert first["sheathed_root"] != second["sheathed_root"]
assert not any(obj.type in {"LIGHT", "CAMERA"} for obj in bpy.data.objects)
print("SPATHION_APPEND_OK: two independent kits, parented meshes, no preview props")
