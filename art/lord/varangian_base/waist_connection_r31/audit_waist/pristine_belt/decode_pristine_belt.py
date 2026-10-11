"""Decode pristine Quaternius belt evidence; no Blender/native model mutations.

python decode_pristine_belt.py --source art/shared_humanoid/assets/Male_Peasant.gltf
    --output <new evidence directory>

Global IDs mean indices in Male_Peasant_Body primitive 0 POSITION/index
accessors. They are NOT assumed to equal Blender-imported vertex/polygon IDs.
"""
import argparse
import hashlib
import json
import math
import struct
from pathlib import Path

EXPECTED = {
    "Male_Peasant.gltf": "8f5a6cf6c1cf96e0a0f8e1a861b4245d42b7f88d44e5076da3d48f3fc52f4e76",
    "Male_Peasant.bin": "e46bde795f7b69b351d322d7a5628e07131cfb48ed0afe366293f1b3f530433c",
}
CENTRAL = ["pelvis", "spine_01", "spine_02"]


def inverse(matrix):
    q = [r[:] + [int(i == j) for j in range(4)] for i, r in enumerate(matrix)]
    for i in range(4):
        k = max(range(i, 4), key=lambda k: abs(q[k][i]))
        q[i], q[k] = q[k], q[i]
        assert abs(q[i][i]) > 1e-15
        d = q[i][i]
        q[i] = [x / d for x in q[i]]
        for k in range(4):
            if k != i:
                d = q[k][i]
                q[k] = [x - d * y for x, y in zip(q[k], q[i])]
    return [r[4:] for r in q]


def accessor(gltf, binary, index):
    a = gltf["accessors"][index]
    assert "sparse" not in a
    view = gltf["bufferViews"][a["bufferView"]]
    assert view["buffer"] == 0
    count = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
    fmt = "<" + {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}[a["componentType"]] * count
    size = struct.calcsize(fmt)
    offset = view.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = view.get("byteStride", size)
    rows = [struct.unpack_from(fmt, binary, offset + k * stride) for k in range(a["count"])]
    assert not a.get("normalized", False), "Source float weights expected"
    return rows


def centerline(height, landmarks):
    points = [landmarks[n]["blender_head"] for n in CENTRAL]
    interval = 0 if height <= points[1][2] else 1
    a, b = points[interval:interval + 2]
    t = (height - a[2]) / (b[2] - a[2])
    return [(1 - t) * a[k] + t * b[k] for k in range(3)]


def anatomical_height(height, landmarks):
    a, b, c = [landmarks[n]["blender_head"][2] for n in CENTRAL]
    return (height - a) / (b - a) if height <= b else 1 + (height - b) / (c - b)


def angle(point, landmarks):
    c = centerline(point[2], landmarks)
    return math.atan2(point[1] - c[1], point[0] - c[0])


def area(points):
    a, b, c = points
    u = [b[k] - a[k] for k in range(3)]
    v = [c[k] - a[k] for k in range(3)]
    cross = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
    return .5 * math.sqrt(sum(x * x for x in cross))


def decode(source):
    g = json.loads(source.read_text(encoding="utf-8"))
    binary_path = source.parent / g["buffers"][0]["uri"]
    binary = binary_path.read_bytes()
    sources = []
    for p in [source, binary_path]:
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        assert h == EXPECTED[p.name], (str(p), h)
        sources.append(dict(path=str(p.resolve()), sha256=h, bytes=p.stat().st_size))
    mesh_index = next(i for i, m in enumerate(g["meshes"]) if m["name"] == "Male_Peasant_Body")
    primitive = g["meshes"][mesh_index]["primitives"][0]
    assert len(g["meshes"][mesh_index]["primitives"]) == 1
    a = primitive["attributes"]
    positions = accessor(g, binary, a["POSITION"])
    joints = accessor(g, binary, a["JOINTS_0"])
    values = accessor(g, binary, a["WEIGHTS_0"])
    indices = [x[0] for x in accessor(g, binary, primitive["indices"])]
    triangles = [list(t) for t in zip(indices[::3], indices[1::3], indices[2::3])]
    skin = g["skins"][0]
    names = [g["nodes"][i]["name"] for i in skin["joints"]]
    weights = []
    for js, ws in zip(joints, values):
        row = {}
        for j, w in zip(js, ws):
            if w != 0:
                row[names[j]] = row.get(names[j], 0) + w
        weights.append(row)
    ibm = accessor(g, binary, skin["inverseBindMatrices"])
    landmarks = {}
    for name in ["root", "pelvis", "spine_01", "spine_02", "spine_03", "thigh_l", "thigh_r"]:
        slot = names.index(name)
        f = ibm[slot]
        bind = inverse([[f[4 * j + i] for j in range(4)] for i in range(4)])
        p = [bind[i][3] for i in range(3)]
        landmarks[name] = dict(joint_slot=slot, node_index=skin["joints"][slot], gltf_head=p, blender_head=[p[0], -p[2], p[1]], gltf_bind_matrix=bind)
    blender = [[p[0], -p[2], p[1]] for p in positions]
    # glTF has render-seam duplicates. Join geometric positions only for
    # component discovery; exported IDs and exact Float32 positions survive.
    keys, canonical, parent = {}, [], []
    for p in positions:
        key = tuple(round(x, 6) for x in p)
        if key not in keys:
            keys[key] = len(parent)
            parent.append(len(parent))
        canonical.append(keys[key])
    def find(x):
        while x != parent[x]:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for t in triangles:
        for v in t[1:]:
            parent[find(canonical[v])] = find(canonical[t[0]])
    comps = {}
    for i in range(len(positions)):
        comps.setdefault(find(canonical[i]), []).append(i)
    summaries = []
    for ids in sorted(comps.values(), key=lambda ids: min(ids)):
        angles = sorted(set(angle(blender[i], landmarks) for i in ids))
        gaps = [b - a for a, b in zip(angles, angles[1:])] + [angles[0] + 2 * math.pi - angles[-1]]
        bins = sorted({min(71, int((x + math.pi) / (2 * math.pi) * 72)) for x in angles})
        bounds = [[min(blender[i][k] for i in ids) for k in range(3)], [max(blender[i][k] for i in ids) for k in range(3)]]
        tri_ids = [i for i, t in enumerate(triangles) if find(canonical[t[0]]) == find(canonical[ids[0]])]
        summaries.append(dict(component=len(summaries), global_vertex_ids=ids, global_triangle_ids=tri_ids, exported_vertices=len(ids), unique_geometric_positions=len({canonical[i] for i in ids}), bounds_blender=bounds, angular_bins_5deg_occupied=len(bins), angular_occupied_bin_ids=bins, largest_vertex_angular_gap_degrees=max(gaps) * 180 / math.pi))
    # A compact waist-only component spanning all72 angular sectors, with
    # no gap >15degrees, is the belt ring. The forward buckle fails wrap.
    candidates = [c for c in summaries if c["bounds_blender"][0][2] > landmarks["pelvis"]["blender_head"][2] and c["bounds_blender"][1][2] < landmarks["spine_02"]["blender_head"][2] and c["angular_bins_5deg_occupied"] == 72 and c["largest_vertex_angular_gap_degrees"] < 15]
    assert len(candidates) == 1, [(c["component"], c["exported_vertices"]) for c in candidates]
    chosen = candidates[0]
    vids, tids = chosen["global_vertex_ids"], chosen["global_triangle_ids"]
    assert len(vids) == 1424 and len(tids) == 1408
    local = {v: i for i, v in enumerate(vids)}
    full = [weights[i] for i in vids]
    central = []
    for row in full:
        s = sum(row.get(n, 0) for n in CENTRAL)
        assert s > .9, "Belt central-owner sum unexpectedly small"
        central.append({n: row.get(n, 0) / s for n in CENTRAL})
    source_triangles = [triangles[i] for i in tids]
    pts = [blender[i] for i in vids]
    report = dict(status="PRISTINE SOURCE EVIDENCE; NO NATIVE MODEL MUTATED; MAPPING/ART REVIEW REQUIRED", source_files=sources, provenance=dict(author="Quaternius", pack="Modular Character Outfits - Fantasy, free Standard", license="CC0 1.0 Universal", source_url="https://quaternius.com/packs/modularcharacteroutfitsfantasy.html", local_license=str((source.parent / "LICENSE_Outfits.txt").resolve())), mesh="Male_Peasant_Body", gltf_mesh_index=mesh_index, primitive_index=0, accessors=dict(position=a["POSITION"], joints=a["JOINTS_0"], weights=a["WEIGHTS_0"], indices=primitive["indices"], inverse_bind=skin["inverseBindMatrices"]), global_id_definition="Vertex IDs index original Body POSITION accessor; triangle IDs index original Body primitive0 index triplets. Blender-imported/current-native IDs require separate correspondence proof.", coordinate_conversion="glTF(X,Y,Z) -> Blender(X,-Z,Y); +Y source is height, +Z Blender is height. Mesh and Armature node transforms are identity.", component_discovery="Triangle connectivity after position rounding to1e-6 m; exact source IDs/Float32 positions and full weights retained", component_summaries=summaries, selected_component=chosen["component"], wrap_verification={k: chosen[k] for k in ["bounds_blender", "angular_bins_5deg_occupied", "angular_occupied_bin_ids", "largest_vertex_angular_gap_degrees"]}, bind_landmarks=landmarks, bone_names=names, central_owners=CENTRAL, source_global_vertex_ids=vids, source_global_triangle_ids=tids, positions_gltf=[list(positions[i]) for i in vids], positions_blender=pts, triangles_global=source_triangles, triangles_local=[[local[v] for v in t] for t in source_triangles], named_weights_full=full, named_weights_central_normalized=central, central_mass_before_normalization=[sum(row.get(n, 0) for n in CENTRAL) for row in full], angular_height_coordinates=[dict(theta_radians=angle(p, landmarks), anatomical_height=anatomical_height(p[2], landmarks), source_blender_height=p[2]) for p in pts], periodic_mapping_contract=dict(theta="atan2(y-centerline_y,x-centerline_x),0=+X,front=-Y; interpolate skeleton centerline at point height; period2pi", height="H=(z-pelvis_z)/(spine1_z-pelvis_z) below spine1; H=1+(z-spine1_z)/(spine2_z-spine1_z) above. Use actual current and pristine bind heads separately.", geometry="Use only these belt triangles. Unwrap each triangle around its first vertex by shortest angular differences; evaluate query copies theta-2pi,theta,theta+2pi, with deterministic source triangle-ID tie-break.", height_clamp="Clamp anatomical height to actual source belt domain; record original and clampedH and extrapolated=true. No claim of pristine source coverage below/above belt.", interpolation="Interpolate FULL named source weights barycentrically, then renormalize requested central-owner sum. Retain full evidence including small thighs. Do not interpolate pre-normalized values then call it original full source skin.", duplicate_sheets="Coincident theta/H can hit inner/outer or overlapping triangles. Record all tied triangles and reject ambiguous owner differences; original source full weights are the reference. Do not silently pick a different side or source buckle.", common_field="Evaluate same continuous theta/H field on adjacent waist surfaces; lower<=.80 remains exact original skin; upper torso>=1.12 remains exact. Guide alone cannot repair absent geometry or certify visible fit."))
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = decode(args.source)
    args.output.mkdir(parents=True, exist_ok=True)
    path = args.output / "pristine_belt_source.json"
    assert not path.exists(), path
    encoded = json.dumps(report, indent=2, sort_keys=True) + "\n"
    path.write_text(encoded, encoding="utf-8")
    print(json.dumps(dict(path=str(path.resolve()), sha256=hashlib.sha256(path.read_bytes()).hexdigest(), vertices=len(report["source_global_vertex_ids"]), triangles=len(report["source_global_triangle_ids"]), wrap=report["wrap_verification"], bind_heads={n: x["blender_head"] for n, x in report["bind_landmarks"].items()}), indent=2))


if __name__ == "__main__":
    main()
