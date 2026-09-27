"""List connected body islands and UV bounds in the CC0 Peasant glTF.

This is an offline source-only aid to choosing a reliable team-cloth mask. It
does not load Blender, change art, or infer a garment from raster colours.
"""

import json
import struct
from collections import defaultdict
from pathlib import Path


ASSETS = Path(__file__).resolve().parents[1] / "shared_humanoid" / "assets"
GLTF = json.loads((ASSETS / "Male_Peasant.gltf").read_text(encoding="utf-8"))
DATA = (ASSETS / "Male_Peasant.bin").read_bytes()
FMT = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}
SIZE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def accessor(index):
    spec = GLTF["accessors"][index]
    view = GLTF["bufferViews"][spec["bufferView"]]
    width = SIZE[spec["type"]]
    fmt = "<" + FMT[spec["componentType"]] * width
    byte_width = struct.calcsize(fmt)
    stride = view.get("byteStride", byte_width)
    offset = view.get("byteOffset", 0) + spec.get("byteOffset", 0)
    return [struct.unpack_from(fmt, DATA, offset + i * stride) for i in range(spec["count"])]


mesh = next(m for m in GLTF["meshes"] if m["name"] == "Male_Peasant_Body")
primitive = mesh["primitives"][0]
points = accessor(primitive["attributes"]["POSITION"])
uvs = accessor(primitive["attributes"]["TEXCOORD_0"])
indices = [row[0] for row in accessor(primitive["indices"])]
assert len(indices) % 3 == 0 and len(points) == len(uvs)

parent = list(range(len(points)))


def find(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


for i in range(0, len(indices), 3):
    a, b, c = indices[i:i + 3]
    pa, pb, pc = find(a), find(b), find(c)
    parent[pb] = pa
    parent[pc] = pa

components = defaultdict(lambda: {"vertices": set(), "faces": 0})
for i in range(0, len(indices), 3):
    tri = indices[i:i + 3]
    bucket = components[find(tri[0])]
    bucket["faces"] += 1
    bucket["vertices"].update(tri)

result = []
for root, component in components.items():
    vertices = sorted(component["vertices"])
    bbox = [[min(points[i][axis] for i in vertices), max(points[i][axis] for i in vertices)]
            for axis in range(3)]
    uvbox = [[min(uvs[i][axis] for i in vertices), max(uvs[i][axis] for i in vertices)]
             for axis in range(2)]
    result.append({"root": root, "vertices": len(vertices), "faces": component["faces"],
                   "xyz_bounds": bbox, "uv_bounds": uvbox})
result.sort(key=lambda row: -row["faces"])
print(json.dumps({"total_vertices": len(points), "total_triangles": len(indices) // 3,
                  "component_count": len(result), "largest_components": result[:12],
                  "faces_in_largest_two": sum(row["faces"] for row in result[:2])},
                 separators=(",", ":")))
