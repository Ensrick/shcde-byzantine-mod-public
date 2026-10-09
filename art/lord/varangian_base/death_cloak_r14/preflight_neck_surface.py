"""Unchanged source fabric points bound to actual animated shoulder skin.

Read-only. Surface barycentrics plus the original local offset preserve the
initial point exactly. Full649-time body/equipment/floor clearance is required.
No orphan vertex bounds, projected solver samples, or body/hand edits.
"""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth']
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=m.show_render=False
bpy.context.scene.frame_set(120);bpy.context.view_layer.update()
q=np.array([tuple(v.co) for v in cloth.data.shape_keys.key_blocks['Fixed connected fabric rest'].data])
body=bpy.data.objects['Male_Peasant_Body'];bv,bt=gk.world_mesh(body);tree=gk.world_bvh(body)
protected=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o!=cloth and o.name!='Lord_R11_Continuous_Cloak' and len(gk.world_mesh(o)[1])]
assert all('Cloak' not in o.name and 'Cloth' not in o.name for o in protected)
protected.append(bpy.data.objects['R14 thin helmet guard'])
def axes(v):
 a,b,c=v;e=b-a;e/=np.linalg.norm(e);n=np.cross(b-a,c-a);n/=np.linalg.norm(n);return np.array([e,np.cross(n,e),n]).T
ids=list(range(49))+list(range(735,784))+list(range(1470,1491))
bindings={};score={}
for index in ids:
 point,normal,face,d=tree.find_nearest(Vector(q[index]));assert face is not None
 triangle=bt[face];v=bv[triangle];a,b,c=v
 uv=np.linalg.lstsq(np.stack([b-a,c-a],axis=1),np.array(point)-a,rcond=None)[0];weights=np.array([1-uv.sum(),*uv])
 offset=axes(v).T@(q[index]-(weights[:,None]*v).sum(0))
 bindings[index]=dict(triangle=triangle.tolist(),weights=weights.tolist(),offset=offset.tolist())
 score[index]=dict(distance=1e9,floor_z=1e9,initial_body_distance=float(d),x=float(q[index,0]),y=float(q[index,1]),z=float(q[index,2]))
for step in range(649):
 f=120+step/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
 bv,nowt=gk.world_mesh(body);assert np.array_equal(nowt,bt)
 trees=[gk.world_bvh(o) for o in protected]
 for index,binding in bindings.items():
  v=bv[binding['triangle']];p=(np.array(binding['weights'])[:,None]*v).sum(0)+axes(v)@np.array(binding['offset'])
  distance=min(float(t.find_nearest(Vector(p))[3]) for t in trees)
  score[index]['distance']=min(score[index]['distance'],distance);score[index]['floor_z']=min(score[index]['floor_z'],float(p[2]))
 if step%80==0:print('## Neck surface preflight',step,649,flush=True)
safe=[i for i in ids if score[i]['distance']>=.005 and score[i]['floor_z']>=.005 and score[i]['initial_body_distance']<=.06]
result=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),samples=649,body=body.name,candidates=len(ids),safe=safe,bindings={str(i):b for i,b in bindings.items()},scores={str(i):s for i,s in score.items()},source_positions={str(i):q[i].tolist() for i in ids},required_gap_m=.005,
 scope='Empty polygon surfaces are excluded from nearest-surface checks. Unchanged source neckline fabric points on actual donor body surface triangles and preserved local offsets;649 sampled body/gear/z0-floor clearances. No cloth simulation or naturalness approval.')
(folder/'neck_surface_preflight.json').write_text(json.dumps(result,indent=2))
print('## Neck surface safe',len(safe),[(i,round(score[i]['x'],3),round(score[i]['y'],3)) for i in safe],flush=True)
