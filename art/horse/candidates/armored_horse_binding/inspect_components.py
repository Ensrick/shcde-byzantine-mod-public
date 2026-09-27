"""Print connected-component bounds of the private armored-horse proof meshes."""

from collections import defaultdict, deque
import json
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
BLEND = HERE / "_work" / "Armored_Horse_Binding_Proof.blend"


def components(obj):
    n = len(obj.data.vertices)
    graph = [[] for _ in range(n)]
    for e in obj.data.edges:
        a, b = e.vertices
        graph[a].append(b)
        graph[b].append(a)
    seen = set()
    out = []
    for start in range(n):
        if start in seen:
            continue
        seen.add(start)
        todo = deque([start])
        ids = []
        while todo:
            a = todo.popleft()
            ids.append(a)
            for b in graph[a]:
                if b not in seen:
                    seen.add(b)
                    todo.append(b)
        xyz = [obj.data.vertices[i].co for i in ids]
        out.append({
            "size": len(ids),
            "bounds": [[round(min(p[j] for p in xyz), 3), round(max(p[j] for p in xyz), 3)] for j in range(3)],
            "center": [round(sum(p[j] for p in xyz) / len(xyz), 3) for j in range(3)],
        })
    return sorted(out, key=lambda x: -x["size"])


bpy.ops.wm.open_mainfile(filepath=str(BLEND))
for k in (0, 1, 2, 7, 8):
    name = f"Candidate_ArmoredHorse_{k:02d}"
    cs = components(bpy.data.objects[name])
    print(name, "count", len(cs), json.dumps(cs[:20]))
    if k == 2:
        print("REAR_COMPONENTS", json.dumps([x for x in cs if x["center"][1] > 0.3][:40]))
