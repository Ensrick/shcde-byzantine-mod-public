"""Read-only120-point saved target, anatomical ownership and skin-binding gate."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;root=folder.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
preflight=root/'unified_collar_v1/shoulder_surface_preflight.json'
assert sha(preflight)=='0230afc9f074ab56eed5fd6b2e83c31966ffb952e214fa9d0e48457d7b1dc976'
SHOULDER_DATA=json.loads(preflight.read_text());SHOULDER_PINS=[367,375,1098,1102]
neck=set(json.loads((root/'unified_guard_v1/anatomical_collar_preflight_v2.json').read_text())['safe_indices']['neck_01'])
chest=set(range(1491,1524))|set(json.loads((root/'front_socket_preflight_v2.json').read_text())['front_pins'])
expected=neck|chest|set(SHOULDER_PINS);assert len(neck)==77 and len(chest)==39 and len(expected)==120
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH');group=cloth.vertex_groups[cl.settings.vertex_group_mass]
weights={v.index:g.weight for v in cloth.data.vertices for g in v.groups if g.group==group.index and g.weight>0}
assert set(weights)==expected and all(abs(w-1)<1e-7 for w in weights.values())
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=m.show_render=False
protected=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o!=cloth and o.name!='Lord_R11_Continuous_Cloak']
assert all('Cloth' not in o.name and 'Cloak' not in o.name and 'cloak' not in o.name for o in protected)
protected.append(bpy.data.objects['R14 thin helmet guard'])
body=bpy.data.objects[SHOULDER_DATA['body']];minimum=1e9;floor=1e9;error=0;bad=[]
def goal(index,vertices):
 b=SHOULDER_DATA['bindings'][str(index)];v=vertices[b['triangle']];a,d,c=v;e=d-a;e=e/np.linalg.norm(e);n=np.cross(d-a,c-a);n=n/np.linalg.norm(n)
 return (np.array(b['weights'])[:,None]*v).sum(0)+np.array([e,np.cross(n,e),n]).T@np.array(b['offset'])
for step in range(649):
 f=120+step/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
 q,_=gk.world_mesh(cloth);trees=[gk.world_bvh(o) for o in protected]
 for index in sorted(expected):
  point=Vector(q[index]);distances=[float(hit[3]) for tree in trees if (hit:=tree.find_nearest(point))[0] is not None];assert distances
  d=min(distances);minimum=min(minimum,d);floor=min(floor,float(point.z))
  if d<.005 or point.z<.005:bad.append(dict(frame=f,index=index,distance=d,z=float(point.z)))
 if step%2==0:
  vertices,_=gk.world_mesh(body)
  for index in SHOULDER_PINS:error=max(error,float(np.linalg.norm(q[index]-goal(index,vertices))))
 if step%100==0:print('## Saved shoulder targets',step,649,'bad',len(bad),flush=True)
result=dict(setup_sha256=sha(bpy.data.filepath),preflight_sha256=sha(preflight),samples=649,pins=120,neck_indices=sorted(neck),chest_indices=sorted(chest),shoulder_indices=SHOULDER_PINS,weights_all_one=True,minimum_actual_distance_m=minimum,minimum_actual_z_m=floor,maximum_integer_surface_binding_error_m=error,unsafe=bad,pass_targets=not bad and error<1e-5,
 scope='Actual saved120 mass pins and target shape-key mesh, including half-key interpolation, against original body/gear/private guard and z0-floor,5mm margins. Four integer skin bindings reproduce unchanged source attachment offsets. Not simulated cloth approval.')
(folder/'shoulder_saved_target_audit.json').write_text(json.dumps(result,indent=2));assert result['pass_targets'],bad[:3]
print('## Saved120 targets PASS',minimum,error,flush=True)
