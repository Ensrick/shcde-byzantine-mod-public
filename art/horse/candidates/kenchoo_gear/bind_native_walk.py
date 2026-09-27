"""Transfer Kenchoo body skin weights to fitted gear for its native walk only.

This is a separate experimental .blend. The static fit remains untouched, as
do approved Cataphract/Border Rider art, atlases and installed files.
"""

import json
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
WORK = HERE / "_work"
STATIC = WORK / "kenchoo_with_naminoff_gear.blend"
bpy.ops.wm.open_mainfile(filepath=str(STATIC))
body = bpy.data.objects["Kenchoo_Bare_Body"]
rig = bpy.data.objects["Horse-rig"]
gear = [bpy.data.objects[f"Naminoff_Gear_{i:02d}"] for i in range(1, 9)]
rig.data.pose_position = "REST"
bpy.context.view_layer.update()

body.data.calc_loop_triangles()
points = [body.matrix_world @ v.co for v in body.data.vertices]
faces = [tuple(t.vertices) for t in body.data.loop_triangles]
bvh = BVHTree.FromPolygons(points, faces, all_triangles=True)
names = {g.index: g.name for g in body.vertex_groups}
weights = [{names[w.group]: w.weight for w in v.groups} for v in body.data.vertices]


def barycentric(p, a, b, c):
    v0, v1, v2 = b - a, c - a, p - a
    d00, d01, d11 = v0.dot(v0), v0.dot(v1), v1.dot(v1)
    d20, d21 = v2.dot(v0), v2.dot(v1)
    denominator = d00 * d11 - d01 * d01
    if abs(denominator) < 1e-12:
        return (1.0, 0.0, 0.0)
    v = (d11 * d20 - d01 * d21) / denominator
    w = (d00 * d21 - d01 * d20) / denominator
    raw = [max(0.0, t) for t in (1.0 - v - w, v, w)]
    total = sum(raw)
    return tuple(t / total for t in raw)


report = {}
for part in gear:
    groups = {}
    distances = []
    for vertex in part.data.vertices:
        p = part.matrix_world @ vertex.co
        hit, _normal, face, distance = bvh.find_nearest(p)
        if face is None:
            raise RuntimeError(f"No body face for {part.name}:{vertex.index}")
        distances.append(distance)
        tri = faces[face]
        blend = barycentric(hit, *(points[k] for k in tri))
        transferred = {}
        for body_index, fraction in zip(tri, blend):
            for bone, value in weights[body_index].items():
                transferred[bone] = transferred.get(bone, 0.0) + fraction * value
        total = sum(transferred.values())
        for bone, value in transferred.items():
            if value / total < 0.001:
                continue
            group = groups.get(bone)
            if group is None:
                group = part.vertex_groups.new(name=bone)
                groups[bone] = group
            group.add([vertex.index], value / total, "REPLACE")
    modifier = part.modifiers.new("Kenchoo_Native_Rig", "ARMATURE")
    modifier.object = rig
    distances.sort()
    report[part.name] = {
        "vertices": len(distances),
        "bound_bones": sorted(groups),
        "bind_surface_distance_median_m": round(distances[len(distances) // 2], 4),
        "bind_surface_distance_p95_m": round(distances[int(len(distances) * 0.95)], 4),
    }

rig.data.pose_position = "POSE"
walk = bpy.data.actions["Horse_walk"]
rig.animation_data_create()
rig.animation_data.action = walk
scene = bpy.context.scene
camera = bpy.data.objects["Review_Camera"]
target = Vector((0, -0.2, 0.95))
for view, vector in (("side", (4.5, 0, 1.0)), ("three_quarter", (3.5, -4.2, 2.3))):
    camera.location = target + Vector(vector)
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    for frame in (1, 12, 23, 34):
        scene.frame_set(frame)
        scene.render.filepath = str(WORK / f"walk_{view}_{frame:02d}.png")
        bpy.ops.render.render(write_still=True)

(WORK / "native_walk_binding.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
bpy.ops.wm.save_as_mainfile(filepath=str(WORK / "kenchoo_gear_native_walk.blend"), compress=True)
print("NATIVE_WALK_BOUND", sum(len(o.data.vertices) for o in gear), "gear vertices")
