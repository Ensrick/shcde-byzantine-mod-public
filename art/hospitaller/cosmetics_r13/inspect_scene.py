"""Inventory real helmet openings and current bridle surface before editing."""
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector

source, report = [Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:][:2]]
assert not report.exists()
bpy.ops.wm.open_mainfile(filepath=str(source))
for obj in bpy.context.scene.objects:
    obj.hide_viewport = False
    obj.hide_set(False)
bpy.context.view_layer.update()
bank = json.loads(bpy.context.scene['r12_bank'])
helmet = bpy.data.objects[bank['helmet']]
edges = {}
for polygon in helmet.data.polygons:
    for key in polygon.edge_keys:
        key = tuple(sorted(key))
        edges[key] = edges.get(key, 0) + 1
boundaries = []
for ids, count in edges.items():
    if count != 1:
        continue
    points = [helmet.data.vertices[i].co for i in ids]
    center = (points[0]+points[1])/2
    boundaries.append(dict(ids=ids,points=[list(p) for p in points],center=list(center)))
tack = bpy.data.objects['Crusader R9 | quarter-turned stirrup irons']
result = dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
              helmet=helmet.name,helmet_vertices=[list(v.co) for v in helmet.data.vertices],
              boundaries=boundaries,front_faces=[dict(index=p.index,center=list(p.center),normal=list(p.normal)) for p in helmet.data.polygons if p.center.y<-.15],
              tack=tack.name,tack_parent=tack.parent.name if tack.parent else None,
              tack_modifiers=[dict(name=m.name,type=m.type) for m in tack.modifiers],
              tack_groups=[g.name for g in tack.vertex_groups],
              tack_vertices_world=[list(tack.matrix_world@v.co) for v in tack.data.vertices])
report.parent.mkdir(parents=True,exist_ok=True)
report.write_text(json.dumps(result,indent=2))
print(json.dumps(dict(boundary_edges=len(boundaries),front_faces=len(result['front_faces']),tack_groups=result['tack_groups'],tack_modifiers=result['tack_modifiers'])),flush=True)
