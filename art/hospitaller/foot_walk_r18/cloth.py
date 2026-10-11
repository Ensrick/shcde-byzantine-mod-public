"""Existing guided native recipe, new action copies, exact initial pose per garment."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
source = HERE.parent/'quiet_idle_cloth_r14/cloth.py'
code = source.read_text()
changes = {
    "scene.frame_set(1)\n    for obj in scene.objects:":
        "scene.frame_set(1)\n    approved = {role:bpy.data.objects['R12 | frozen native '+role].data.materials[0] for role in ('mantle','cloak')}\n    for role in ('mantle','cloak'):\n        bpy.data.objects['R12 | frozen native '+role].hide_render = True\n    for obj in scene.objects:",
    "for role, name in zip(('mantle','cloak'), GARMENTS):\n        old =":
        "for role, name in zip(('mantle','cloak'), GARMENTS):\n        scene.frame_set(1)\n        old =",
    "obj.data = old.data.copy()\n        obj.name =":
        "obj.data = old.data.copy()\n        obj.data.materials[0] = approved[role]\n        obj.name =",
    "cloth.point_cache.use_disk_cache = True": "cloth.point_cache.use_disk_cache = False",
    "obj.name = 'R12 | native '+role": "obj.name = 'R18 | native '+role",
    "display.name = 'R12 | frozen native '+role": "display.name = 'R18 | frozen native '+role",
}
for before,after in changes.items():
    assert code.count(before) == 1, before
    code = code.replace(before,after)
namespace = dict(__file__=str(source),__name__='r18_native_cloth')
exec(compile(code,str(source),'exec'),namespace)
namespace['main']()
