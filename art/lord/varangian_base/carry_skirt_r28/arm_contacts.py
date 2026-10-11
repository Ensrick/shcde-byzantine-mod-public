import bpy,sys,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path.insert(0,str(repo/'art/tools'));import gear_kit as gk
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);bpy.context.scene.frame_set(240);bpy.context.view_layer.update()
arm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];V,T=gk.world_mesh(arm);w=[{arm.vertex_groups[g.group].name:g.weight for g in v.groups} for v in arm.data.vertices]
ids={i for i,weights in enumerate(w) if sum(x for n,x in weights.items() if n in ['lowerarm_r','hand_r'] or n.endswith('_r') and n.startswith(('thumb','index','middle','ring','pinky')))>.6};tri=[t for t in T if all(i in ids for i in t)];a=BVHTree.FromPolygons(V,tri,all_triangles=True);b=BVHTree.FromPolygons(*gk.world_mesh(bpy.data.objects['Lord_R14_Lamellar_Torso']),all_triangles=True);pairs=a.overlap(b);points={i for j,k in pairs for i in tri[j]}
report=[dict(id=int(i),world=V[i].tolist(),weights=w[i]) for i in sorted(points)];(out/'contacts.json').write_text(json.dumps(report,indent=2));print('## R28 intersecting native arm vertices',json.dumps(report),flush=True)
