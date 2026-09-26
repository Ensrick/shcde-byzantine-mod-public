"""Read-only mesh/material inventory for the Hoplite's isolated sprite candidate."""

import json
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[4]
BASE = ROOT / "shared_humanoid" / "candidates" / "uniform_scale" / "Byzantine_Spearman_UniformScale_CANDIDATE.blend"
bpy.ops.wm.open_mainfile(filepath=str(BASE))

report = []
for obj in bpy.data.objects:
    if obj.type != "MESH":
        continue
    mesh = obj.data
    mats = []
    for idx, mat in enumerate(mesh.materials):
        if mat is None:
            continue
        polygons = [p for p in mesh.polygons if p.material_index == idx]
        if not polygons:
            continue
        verts = {v for p in polygons for v in p.vertices}
        zs = [mesh.vertices[v].co.z for v in verts]
        ys = [mesh.vertices[v].co.y for v in verts]
        xs = [mesh.vertices[v].co.x for v in verts]
        mats.append({
            "slot": idx,
            "name": mat.name,
            "faces": len(polygons),
            "local_bbox": [[round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
                           [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)]],
        })
    report.append({
        "object": obj.name,
        "verts": len(mesh.vertices),
        "faces": len(mesh.polygons),
        "groups": [g.name for g in obj.vertex_groups],
        "materials": mats,
    })
print("REGION_INVENTORY_BEGIN")
print(json.dumps(report, indent=2))
print("REGION_INVENTORY_END")

arm = bpy.data.objects["Male_Peasant_Arms"]
counts = {}
for poly in arm.data.polygons:
    mat = arm.data.materials[poly.material_index].name
    groups = {}
    for vi in poly.vertices:
        for member in arm.data.vertices[vi].groups:
            name = arm.vertex_groups[member.group].name
            groups[name] = groups.get(name, 0.0) + member.weight
    dominant = max(groups, key=groups.get) if groups else "unweighted"
    z = sum(arm.data.vertices[vi].co.z for vi in poly.vertices) / len(poly.vertices)
    key = (mat, dominant, round(z * 10) / 10)
    counts[key] = counts.get(key, 0) + 1
print("ARM_FACE_COUNTS_BEGIN")
print(json.dumps([{"material": k[0], "group": k[1], "z_bin": k[2], "faces": v}
                  for k, v in sorted(counts.items())], indent=2))
print("ARM_FACE_COUNTS_END")

obj = bpy.data.objects["Byzantine_Quilted_Cuirass"]
mesh = obj.data
owner = {}
parent = list(range(len(mesh.polygons)))


def root(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


for poly in mesh.polygons:
    for vi in poly.vertices:
        if vi in owner:
            a, b = root(poly.index), root(owner[vi])
            parent[a] = b
        else:
            owner[vi] = poly.index

components = {}
for poly in mesh.polygons:
    components.setdefault(root(poly.index), []).append(poly)
data = []
for polys in components.values():
    verts = {vi for p in polys for vi in p.vertices}
    vco = [mesh.vertices[i].co for i in verts]
    mats = {}
    for p in polys:
        name = mesh.materials[p.material_index].name
        mats[name] = mats.get(name, 0) + 1
    data.append({"faces": len(polys), "materials": mats,
                 "bbox": [[round(min(v[j] for v in vco), 3) for j in range(3)],
                          [round(max(v[j] for v in vco), 3) for j in range(3)]]})
print("CUIRASS_COMPONENTS_BEGIN")
print(json.dumps(sorted(data, key=lambda x: -x["faces"]), indent=2))
print("CUIRASS_COMPONENTS_END")

body = bpy.data.objects["Male_Peasant_Body"]
print("BODY_ARM_GROUP_FACE_COUNTS_BEGIN")
for name in ("clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r"):
    g = body.vertex_groups[name].index
    weight = {}
    for v in body.data.vertices:
        weight[v.index] = next((e.weight for e in v.groups if e.group == g), 0.0)
    counts = {str(t): {mat.name: sum(all(weight[vi] >= t for vi in p.vertices) and
                                    body.data.materials[p.material_index] == mat
                                    for p in body.data.polygons)
                       for mat in body.data.materials}
              for t in (0.1, 0.25, 0.5, 0.75)}
    print(name, json.dumps(counts))
print("BODY_ARM_GROUP_FACE_COUNTS_END")

body = bpy.data.objects["Male_Peasant_Body"]
mesh = body.data
faces = [p for p in mesh.polygons if mesh.materials[p.material_index].name == "MI_Peasant"]
parent = {p.index: p.index for p in faces}
owner = {}


def find(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


for poly in faces:
    for vi in poly.vertices:
        if vi in owner:
            parent[find(poly.index)] = find(owner[vi])
        else:
            owner[vi] = poly.index
components = {}
for poly in faces:
    components.setdefault(find(poly.index), []).append(poly)
data = []
for polys in components.values():
    verts = {vi for p in polys for vi in p.vertices}
    vco = [mesh.vertices[i].co for i in verts]
    data.append({"faces": len(polys),
                 "bbox": [[round(min(v[j] for v in vco), 3) for j in range(3)],
                          [round(max(v[j] for v in vco), 3) for j in range(3)]]})
print("SKIRT_COMPONENTS_BEGIN")
print(json.dumps(sorted(data, key=lambda x: -x["faces"]), indent=2))
print("SKIRT_COMPONENTS_END")
print("BODY_MI_PEASANT_POLY_VERT_COUNTS_BEGIN")
print(json.dumps({n: sum(len(p.vertices) == n and mesh.materials[p.material_index].name == "MI_Peasant"
                         for p in mesh.polygons) for n in range(3, 9)}))
print("BODY_MI_PEASANT_POLY_VERT_COUNTS_END")
