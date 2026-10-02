import sys,json,collections,math
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'team_shield_r9'))
import paint_common as r9
rig,cam,objects=r9.setup_after();r9.h.render.HERE=HERE
boss=bpy.data.objects[r9.r8.PREFIX+'VikingShieldMiddle_Circle.008'];wood=bpy.data.objects[r9.WOOD]
proof=r9.h.render.diagnostic([boss.name]);r9.h.render.render('selection',180)
mesh=wood.data;edges=collections.Counter()
for p in mesh.polygons:
    for a,b in zip(p.vertices,list(p.vertices[1:])+[p.vertices[0]]):edges[tuple(sorted((a,b)))]+=1
boundary=[e for e,n in edges.items() if n==1];nonmanifold=[(e,n) for e,n in edges.items() if n!=2]
# Inspect all connected radial regions and front-face open boundaries separately.
front=collections.Counter()
for p in mesh.polygons:
    if p.normal.z>.1:
        for a,b in zip(p.vertices,list(p.vertices[1:])+[p.vertices[0]]):front[tuple(sorted((a,b)))]+=1
front_boundary=[e for e,n in front.items() if n==1]
vertices=sorted({v for e in front_boundary for v in e})
report={'boss':proof,'wood_vertices':len(mesh.vertices),'wood_faces':len(mesh.polygons),'boundary_edges':boundary,'nonmanifold_edge_count':len(nonmanifold),'front_boundary':front_boundary,'front_boundary_points':{i:list(mesh.vertices[i].co) for i in vertices}}
(HERE/'probe.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='front_boundary_points'}),flush=True)
boss.hide_render=True
r9.h.render.render('hole_diagnostic',180)
