"""Isolated Naminoff gear on Kenchoo body driven by registered CC0 horse gaits.

Requires both upstream candidate .blends; does not edit either one, production
sprites, Cataphract art, or the installed game. All outputs stay in _work/.
"""

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
WORK = HERE / "_work"
WORK.mkdir(exist_ok=True)
BODY_BLEND = HERE.parent / "kenchoo_body" / "_work" / "kenchoo_body_cc0_registered_PROOF.blend"
GEAR_BLEND = HERE.parent / "kenchoo_gear" / "_work" / "kenchoo_with_naminoff_gear.blend"
GEAR_NAMES = [f"Naminoff_Gear_{i:02d}" for i in range(1, 9)]
BODY_NAME = "Kenchoo_Body_CC0_Gaits_PROOF"
RIG_NAME = "AnimalArmature"


def barycentric(p, a, b, c):
    ab, ac, ap = b - a, c - a, p - a
    d00, d01, d11 = ab.dot(ab), ab.dot(ac), ac.dot(ac)
    d20, d21 = ap.dot(ab), ap.dot(ac)
    denominator = d00 * d11 - d01 * d01
    if abs(denominator) < 1e-12:
        return 1.0, 0.0, 0.0
    v = (d11 * d20 - d01 * d21) / denominator
    w = (d00 * d21 - d01 * d20) / denominator
    raw = [max(0.0, value) for value in (1.0 - v - w, v, w)]
    total = sum(raw)
    return tuple(value / total for value in raw)


def bind_gear(body, rig, gear):
    body.data.calc_loop_triangles()
    points = [body.matrix_world @ v.co for v in body.data.vertices]
    faces = [tuple(t.vertices) for t in body.data.loop_triangles]
    bvh = BVHTree.FromPolygons(points, faces, all_triangles=True)
    bone_names = {group.index: group.name for group in body.vertex_groups}
    source_weights = [{bone_names[w.group]: w.weight for w in v.groups} for v in body.data.vertices]
    report = {}
    for part in gear:
        groups = {}
        distances = []
        for vertex in part.data.vertices:
            p = part.matrix_world @ vertex.co
            hit, _normal, tri, distance = bvh.find_nearest(p)
            if tri is None:
                raise RuntimeError(f"No body surface for {part.name}:{vertex.index}")
            distances.append(distance)
            indexes = faces[tri]
            fractions = barycentric(hit, *(points[i] for i in indexes))
            transferred = {}
            for body_index, factor in zip(indexes, fractions):
                for name, weight in source_weights[body_index].items():
                    transferred[name] = transferred.get(name, 0.0) + factor * weight
            total = sum(transferred.values())
            if total <= 1e-8:
                raise RuntimeError(f"No skin weights for {part.name}:{vertex.index}")
            for name, weight in transferred.items():
                if weight / total < 0.001:
                    continue
                group = groups.get(name)
                if group is None:
                    group = part.vertex_groups.new(name=name)
                    groups[name] = group
                group.add([vertex.index], weight / total, "REPLACE")
        modifier = part.modifiers.new("Kenchoo_CC0_Registered_Gaits", "ARMATURE")
        modifier.object = rig
        distances.sort()
        report[part.name] = {
            "vertices": len(part.data.vertices),
            "bound_groups": sorted(groups),
            "source_surface_distance_median_m": round(distances[len(distances) // 2], 4),
            "source_surface_distance_p95_m": round(distances[int(len(distances) * 0.95)], 4),
        }
    return report


def setup_render():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.render.film_transparent = True
    scene.render.resolution_x = 170
    scene.render.resolution_y = 170
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    world = bpy.data.worlds.new("Composite_Review_World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.64, 0.67, 0.72, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.65
    scene.world = world
    for name, location, power, size in (
        ("Composite_Key", (3, -4, 7), 650, 5),
        ("Composite_Fill", (-4, 2, 5), 230, 6),
    ):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = power
        data.shape = "DISK"
        data.size = size
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = location
        obj.rotation_euler = (Vector((0, 0, 1.0)) - obj.location).to_track_quat("-Z", "Y").to_euler()
    cam_data = bpy.data.cameras.new("Composite_Native_Camera")
    cam = bpy.data.objects.new("Composite_Native_Camera", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 170 / 57.37
    return cam


def aim_facing(cam, facing):
    theta = math.radians((3 - facing) * 45)
    distance = 12.0
    target = Vector((0.0, -0.25, 1.0))
    cam.location = target + Vector((
        math.sin(theta) * math.cos(math.radians(30)) * distance,
        math.cos(theta) * math.cos(math.radians(30)) * distance,
        math.sin(math.radians(30)) * distance,
    ))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()


def main():
    bpy.ops.wm.open_mainfile(filepath=str(BODY_BLEND))
    body = bpy.data.objects[BODY_NAME]
    rig = bpy.data.objects[RIG_NAME]
    rig.data.pose_position = "REST"
    bpy.context.scene.frame_set(0)
    with bpy.data.libraries.load(str(GEAR_BLEND), link=False) as (source, dest):
        missing = set(GEAR_NAMES) - set(source.objects)
        if missing:
            raise RuntimeError(f"Missing fitted gear: {sorted(missing)}")
        dest.objects = GEAR_NAMES
    gear = list(dest.objects)
    for part in gear:
        bpy.context.scene.collection.objects.link(part)
        part.hide_render = False
    bpy.context.view_layer.update()

    # These are intentionally separate proofs. Never expose donor meshes or
    # the Kenchoo import rig in the composite render.
    for name in ("Horse", "Horse-rig", "Icosphere"):
        if name in bpy.data.objects:
            bpy.data.objects[name].hide_render = True
    body.hide_render = False
    rig.hide_render = True
    report = {
        "body_blend": str(BODY_BLEND),
        "gear_blend": str(GEAR_BLEND),
        "body_vertex_count": len(body.data.vertices),
        "gear": bind_gear(body, rig, gear),
        "samples": {},
        "native_pixels_per_metre": 57.37,
        "sample_resolution": [170, 170],
    }
    rig.data.pose_position = "POSE"
    cam = setup_render()
    scene = bpy.context.scene
    render_dir = WORK / "native"
    render_dir.mkdir(exist_ok=True)
    for label, action, frame in (
        ("idle", "Horse_Idle", 1),
        ("walk", "Kenchoo_Proof_Walk_Registered", 8),
        ("canter", "Kenchoo_Proof_Canter_Registered", 16),
        ("gallop", "Kenchoo_Proof_Gallop_Registered", 16),
    ):
        rig.animation_data_create().action = bpy.data.actions[action]
        scene.frame_set(frame)
        report["samples"][label] = {"action": action, "frame": frame}
        for facing in range(8):
            aim_facing(cam, facing)
            scene.render.filepath = str(render_dir / f"{label}_{facing}.png")
            bpy.ops.render.render(write_still=True)
            print("COMPOSITE_RENDER", label, facing, flush=True)
    (WORK / "composite_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    rig.animation_data.action = bpy.data.actions["Horse_Idle"]
    scene.frame_set(1)
    aim_facing(cam, 0)
    bpy.ops.wm.save_as_mainfile(filepath=str(WORK / "kenchoo_cc0_geared_PROOF.blend"), compress=True)
    print("COMPOSITE_PROOF", WORK / "kenchoo_cc0_geared_PROOF.blend")


if __name__ == "__main__":
    main()
