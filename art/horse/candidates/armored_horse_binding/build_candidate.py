"""Isolated, headless CC-BY armored-horse skinning experiment.

The naminoff Sketchfab DAE is *static*.  This script leaves the project's horse
and all installed art untouched, binds the static mesh to our existing 50-bone
Quaternius rig, and renders a rest/idle/walk/canter geometry proof into _work/.
The output is experimental, not a replacement atlas.

Run from the repo root:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
    --python art/horse/candidates/armored_horse_binding/build_candidate.py
"""

from collections import Counter
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
HORSE = HERE.parents[1]
ARCHIVE = Path(r"C:\Users\danjo\Downloads\armored-horse.zip")
WORK = HERE / "_work"
MODEL = WORK / "model.dae"
GAITS = HORSE / "Horse_Gaits.blend"
REVIEW = WORK / "review"

# Assimp's Y-up DAE imports Z-up; its nose is already -Y as on our horse.
# 1.10 brings its height and girth close to the 1.50 m-withers Quaternius
# horse.  The source's whole silhouette sits about 0.22 m behind ours at rest.
# This is a review registration, not an approved anatomical fit.
SCALE = 1.10
Y_OFFSET = -0.22
HEAD_ARMOR_FORWARD = -0.10
GROUND_Z = -0.004


def extract_dae():
    WORK.mkdir(parents=True, exist_ok=True)
    with ZipFile(ARCHIVE) as outer:
        with ZipFile(BytesIO(outer.read("source/model.zip"))) as inner:
            MODEL.write_bytes(inner.read("model/model.dae"))
        texdir = WORK / "textures"
        texdir.mkdir(exist_ok=True)
        for name in outer.namelist():
            if name.startswith("textures/") and name.endswith("_albedo.jpeg"):
                (texdir / Path(name).name).write_bytes(outer.read(name))


def source_textures():
    """Use the artist's albedo maps, rather than prototype flat colours."""
    for mat in bpy.data.materials:
        path = WORK / "textures" / f"{mat.name}_albedo.jpeg"
        if not path.is_file():
            continue
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        principled = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
        if principled is None:
            continue
        node = nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(path), check_existing=True)
        node.name = "Original_Artist_Albedo"
        mat.node_tree.links.new(node.outputs["Color"], principled.inputs["Base Color"])
        nodes.active = node


def barycentric(p, a, b, c):
    ab, ac, ap = b - a, c - a, p - a
    d00, d01, d11 = ab.dot(ab), ab.dot(ac), ac.dot(ac)
    d20, d21 = ap.dot(ab), ap.dot(ac)
    den = d00 * d11 - d01 * d01
    if abs(den) < 1e-15:
        return (1.0, 0.0, 0.0)
    v = (d11 * d20 - d01 * d21) / den
    w = (d00 * d21 - d01 * d20) / den
    u = 1.0 - v - w
    ws = [max(0.0, x) for x in (u, v, w)]
    n = sum(ws)
    return tuple(x / n for x in ws)


def source_surface(mesh):
    """Barycentrically interpolate the existing skin from nearest donor face."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = mesh.evaluated_get(dg)
    me = ev.to_mesh()
    points = [mesh.matrix_world @ v.co for v in me.vertices]
    me.calc_loop_triangles()
    faces = [tuple(t.vertices) for t in me.loop_triangles]
    bvh = BVHTree.FromPolygons(points, faces, all_triangles=True)
    weights = [{g.group: g.weight for g in v.groups} for v in mesh.data.vertices]
    if len(weights) != len(points):
        raise ValueError("The donor's evaluated vertex order changed")
    ev.to_mesh_clear()
    return bvh, points, faces, weights


def bind_piece(piece, donor, rig, surface):
    bvh, points, faces, weights = surface
    groups = {g.index: piece.vertex_groups.new(name=g.name) for g in donor.vertex_groups}
    distances = []
    dominant = Counter()
    low_weight = 0
    for v in piece.data.vertices:
        p = piece.matrix_world @ v.co
        hit, _normal, face, dist = bvh.find_nearest(p)
        if face is None:
            raise ValueError(f"No CC0 surface found for {piece.name} vertex {v.index}")
        tri = faces[face]
        bary = barycentric(hit, *(points[i] for i in tri))
        transferred = {}
        for idx, blend in zip(tri, bary):
            for gi, gw in weights[idx].items():
                transferred[gi] = transferred.get(gi, 0.0) + blend * gw
        total = sum(transferred.values())
        if total < 0.999:
            low_weight += 1
        if total > 1e-8:
            for gi, gw in transferred.items():
                if gw >= 0.002:
                    groups[gi].add([v.index], gw / total, "REPLACE")
            dominant[donor.vertex_groups[max(transferred, key=transferred.get)].name] += 1
        distances.append(dist)
    mod = piece.modifiers.new("Canonical_50_Bone_Horse", "ARMATURE")
    mod.object = rig
    ds = sorted(distances)
    return {
        "name": piece.name,
        "vertices": len(piece.data.vertices),
        "nearest_surface_distance_m": {
            "median": round(ds[len(ds) // 2], 4),
            "p95": round(ds[int(len(ds) * 0.95)], 4),
            "max": round(ds[-1], 4),
            "over_0p10m": sum(d > 0.10 for d in ds),
        },
        "vertices_with_donor_weight_sum_under_0p999": low_weight,
        "dominant_bones": dominant.most_common(8),
    }


def omit_ill_fitting_rump_straps(piece):
    """Keep original mesh intact; make a gear-only variant without rear tack.

    The source's rump harness sits beyond the CC0 horse's hindquarters in the
    gait.  Its many disconnected little meshes can be omitted as whole islands
    without cutting a strap in half.
    """
    clone = piece.copy()
    clone.data = piece.data.copy()
    clone.name = "Candidate_Gear_Without_Rump_Straps"
    bpy.context.scene.collection.objects.link(clone)
    verts = clone.data.vertices
    graph = [[] for _ in verts]
    for edge in clone.data.edges:
        a, b = edge.vertices
        graph[a].append(b)
        graph[b].append(a)
    seen = set()
    remove = []
    for start in range(len(verts)):
        if start in seen:
            continue
        seen.add(start)
        todo = [start]
        component = []
        while todo:
            i = todo.pop()
            component.append(i)
            for j in graph[i]:
                if j not in seen:
                    seen.add(j)
                    todo.append(j)
        if sum(verts[i].co.y for i in component) / len(component) > 0.30:
            remove.extend(component)
    bm = bmesh.new()
    bm.from_mesh(clone.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in remove], context="VERTS")
    bm.to_mesh(clone.data)
    bm.free()
    clone.data.update()
    return clone, len(remove)


def setup_render():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.render_aa = "8"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "TEXTURE"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.show_object_outline = False
    scene.render.film_transparent = True
    scene.render.resolution_x = 600
    scene.render.resolution_y = 600
    scene.render.resolution_percentage = 100
    cams = {}
    for view, raw_dir in (("3q", (4.65, 3.26, -0.85)), ("side", (1.0, 0.0, -0.15))):
        cam_data = bpy.data.cameras.new(f"Candidate_{view}_Camera")
        cam = bpy.data.objects.new(f"Candidate_{view}_Camera", cam_data)
        scene.collection.objects.link(cam)
        direction = Vector(raw_dir).normalized()
        target = Vector((0.0, 0.0, 0.98))
        cam.location = target - direction * 25.0
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = 3.5
        cams[view] = cam
    return cams


def render_frames(rig, donor, parts, trimmed_straps, cams):
    REVIEW.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    frames = {"Horse_Idle": (0, 8, 16), "Horse_Walk": (0, 8, 16), "Horse_Canter": (0, 8, 16)}
    for action_name, samples in frames.items():
        rig.animation_data.action = bpy.data.actions[action_name]
        for f in samples:
            scene.frame_set(f)
            bpy.context.view_layer.update()
            for view, cam in cams.items():
                if view == "side" and f not in (0, 8):
                    continue
                scene.camera = cam
                for label, visible in (
                    ("cc0", set()),
                    ("full_armored", set(parts)),
                    ("gear_on_cc0", set(parts[1:])),
                    ("trimmed_gear_on_cc0", {parts[1], trimmed_straps, *parts[3:]}),
                ):
                    donor.hide_render = label == "full_armored"
                    for p in [*parts, trimmed_straps]:
                        p.hide_render = p not in visible
                    scene.render.filepath = str(REVIEW / f"{action_name}_{f:02d}_{view}_{label}.png")
                    bpy.ops.render.render(write_still=True)
    donor.hide_render = True
    for p in parts:
        p.hide_render = False
    trimmed_straps.hide_render = True


def deformed_report(rig, donor, parts):
    """Check ground contact and large edge stretches, not just picture quality."""
    scene = bpy.context.scene
    body = parts[0]
    rest = [v.co.copy() for v in body.data.vertices]
    edges = [(e.vertices[0], e.vertices[1]) for e in body.data.edges]
    original_lengths = [(rest[b] - rest[a]).length for a, b in edges]
    out = {}
    for action_name in ("Horse_Idle", "Horse_Walk", "Horse_Canter"):
        rig.animation_data.action = bpy.data.actions[action_name]
        out[action_name] = {}
        for f in (0, 8, 16):
            scene.frame_set(f)
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            ev = body.evaluated_get(dg)
            me = ev.to_mesh()
            co = [ev.matrix_world @ v.co for v in me.vertices]
            zmin, zmax = min(v.z for v in co), max(v.z for v in co)
            stretch = sorted((co[b] - co[a]).length / old for (a, b), old in zip(edges, original_lengths) if old > 0.001)
            ev.to_mesh_clear()
            out[action_name][str(f)] = {
                "body_z_min_m": round(zmin, 4),
                "body_z_max_m": round(zmax, 4),
                "body_edge_stretch_p95": round(stretch[int(len(stretch) * 0.95)], 3),
                "body_edge_stretch_max": round(stretch[-1], 3),
            }
    return out


def main():
    extract_dae()
    bpy.ops.wm.open_mainfile(filepath=str(GAITS))
    rig = bpy.data.objects["AnimalArmature"]
    donor = bpy.data.objects["Horse"]
    rig.animation_data.action = None
    rig.data.pose_position = "REST"
    bpy.context.view_layer.update()
    source = source_surface(donor)
    bpy.ops.wm.collada_import(filepath=str(MODEL))
    source_textures()
    parts = sorted((o for o in bpy.context.selected_objects if o.type == "MESH"), key=lambda o: o.name)
    if len(parts) != 9:
        raise ValueError(f"Expected nine source mesh objects, found {len(parts)}")
    zmin = min((o.matrix_world @ Vector(c)).z for o in parts for c in o.bound_box)
    dz = GROUND_Z - SCALE * zmin
    palette = (
        (0.42, 0.26, 0.15, 1), (0.38, 0.23, 0.15, 1), (0.53, 0.57, 0.61, 1),
        *((0.55, 0.57, 0.60, 1),) * 4, (0.35, 0.20, 0.14, 1), (0.57, 0.61, 0.65, 1),
    )
    for i, p in enumerate(parts):
        p.name = f"Candidate_ArmoredHorse_{i:02d}"
        # Bake registration into mesh positions; the Armature modifier then
        # sees the exact same coordinate frame as the canonical source horse.
        for v in p.data.vertices:
            world = p.matrix_world @ v.co
            v.co = (world.x * SCALE,
                    world.y * SCALE + Y_OFFSET + (HEAD_ARMOR_FORWARD if i == 8 else 0.0),
                    world.z * SCALE + dz)
        p.matrix_world.identity()
        p.color = palette[i]
    bpy.context.view_layer.update()
    report = {
        "source": "naminoff, Armored Horse, CC Attribution, Sketchfab 98c3f1c40a6b422dba76bf5403e0a3d8",
        "source_archive": str(ARCHIVE),
        "canonical": str(GAITS),
        "alignment": {"uniform_scale": SCALE, "y_offset_m": Y_OFFSET, "z_offset_m": round(dz, 4),
                      "head_armor_extra_y_m": HEAD_ARMOR_FORWARD},
        "parts": [bind_piece(p, donor, rig, source) for p in parts],
    }
    trimmed_straps, omitted = omit_ill_fitting_rump_straps(parts[2])
    report["trimmed_gear"] = {"omitted_disconnected_rump_strap_vertices": omitted,
                              "remaining_strap_vertices": len(trimmed_straps.data.vertices)}
    rig.data.pose_position = "POSE"
    donor.color = (0.42, 0.26, 0.15, 1)
    cams = setup_render()
    render_frames(rig, donor, parts, trimmed_straps, cams)
    report["deformed"] = deformed_report(rig, donor, parts)
    report_path = WORK / "proof_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(WORK / "Armored_Horse_Binding_Proof.blend"), compress=True)
    print("PROOF_REPORT", report_path)


if __name__ == "__main__":
    main()
