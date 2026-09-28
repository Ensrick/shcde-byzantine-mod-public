"""Headless, read-only inventory of the Vanguard coat pieces for the icon renderer."""

import bpy
from mathutils import Vector

for obj in bpy.data.objects:
    if not any(s in obj.name for s in ("Lamellar", "Shoulder", "Mail", "Belt", "Padded")):
        continue
    if obj.type != "MESH":
        continue
    world = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    lo = tuple(round(min(v[i] for v in world), 3) for i in range(3))
    hi = tuple(round(max(v[i] for v in world), 3) for i in range(3))
    print(obj.name, "verts", len(obj.data.vertices), "bounds", lo, hi,
          "materials", [m.name if m else "?" for m in obj.data.materials],
          "modifiers", [m.type for m in obj.modifiers])

print("armatures", [(o.name, o.animation_data.action.name if o.animation_data and o.animation_data.action else None)
                    for o in bpy.data.objects if o.type == "ARMATURE"])
print("idle_actions", [a.name for a in bpy.data.actions if "idle" in a.name.lower()][:30])
for name in ("Sol_Lamellar_Light", "Sol_Lamellar_Dark", "Sol_Lamellar_Undercoat"):
    mat = bpy.data.materials[name]
    node = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    print("material", name, "color", tuple(node.inputs["Base Color"].default_value),
          "metal", node.inputs["Metallic"].default_value,
          "rough", node.inputs["Roughness"].default_value)
