"""Read-only native R29 deformation diagnosis; never save the Blender scene."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/lord/varangian_base/skirt_restore_r29')]
import gear_kit as gk
from evidence import write_evidence
source=Path(bpy.data.filepath)
assert hashlib.sha256(source.read_bytes()).hexdigest() in {'d94d13efdafa8a294ae486fe67ad8821f7eebb7fd699f2a7b7f6b05b7eb6896d','08a62ea7e0556faf000d8fa1d13697985acb49eb8840e9d75efdb46b83ef1cd0'}
names=['Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R14_Lamellar_Torso','Lord_R12_Articulated_Lamellar_Skirt']
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];s=bpy.context.scene
report=dict(status='READ-ONLY NATIVE DIAGNOSIS; NO CANDIDATE',source=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),objects={},frames=[])
bins=[(.58,.73),(.73,.80),(.80,.87),(.87,.945),(.945,1.025),(1.025,1.1),(1.1,1.4)]
def weights(o,v):
 return {o.vertex_groups[g.group].name:float(g.weight) for g in v.groups if g.weight>1e-7}
raw={};sp={};body_inv={}
for n in names:
 o=bpy.data.objects[n];q=np.asarray([v.co[:] for v in o.data.vertices]);raw[n]=q
 w=[weights(o,v) for v in o.data.vertices]
 entry=dict(vertices=len(q),raw_bounds=[q.min(0).tolist(),q.max(0).tolist()],modifiers=[dict(name=m.name,type=m.type,armature=m.object.name if m.type=='ARMATURE' and m.object else None,preserve_volume=m.use_deform_preserve_volume if m.type=='ARMATURE' else None) for m in o.modifiers],parent=o.parent.name if o.parent else None,bins=[])
 for lo,hi in bins:
  ids=np.where((q[:,2]>=lo)&(q[:,2]<hi))[0]
  if not len(ids):continue
  allgroups=sorted({k for i in ids for k in w[i]})
  entry['bins'].append(dict(z=[lo,hi],vertices=len(ids),weights={g:dict(mean=float(np.mean([w[i].get(g,0) for i in ids])),minimum=min(w[i].get(g,0) for i in ids),maximum=max(w[i].get(g,0) for i in ids)) for g in allgroups}))
 entry['raw_weights_by_id']=w
 report['objects'][n]=entry
for f in range(240,361,5):
 s.frame_set(f);bpy.context.view_layer.update();r=dict(frame=f,bones={},objects={})
 inv=(rig.matrix_world@rig.pose.bones['spine_01'].matrix@rig.data.bones['spine_01'].matrix_local.inverted()@rig.matrix_world.inverted()).inverted()
 for b in ['pelvis','spine_01','spine_02','spine_03','thigh_l','thigh_r']:
  pb=rig.pose.bones[b];r['bones'][b]=dict(euler_degrees=[float(x*180/np.pi) for x in pb.matrix_basis.to_euler()],world_matrix=[list(row) for row in (rig.matrix_world@pb.matrix)])
 for n in names:
  o=bpy.data.objects[n];V,T=gk.world_mesh(o);V=np.asarray(V);pred=np.asarray([(inv@Vector(v))[:] for v in V]);q=raw[n];d=pred-q;rows=[]
  for lo,hi in bins:
   ids=np.where((q[:,2]>=lo)&(q[:,2]<hi))[0]
   if not len(ids):continue
   radial=np.linalg.norm(pred[ids,:2],axis=1)-np.linalg.norm(q[ids,:2],axis=1)
   rows.append(dict(z=[lo,hi],vertices=len(ids),max_lumbar_relative_displacement=float(np.max(np.linalg.norm(d[ids],axis=1))),max_radial_out=float(radial.max()),max_radial_in=float(radial.min()),max_abs_z=float(np.max(abs(d[ids,2])))))
  r['objects'][n]=dict(bins=rows,world_bounds=[V.min(0).tolist(),V.max(0).tolist()])
 report['frames'].append(r)
write_evidence(out/'waist_diagnosis.json',report)
for n,e in report['objects'].items():
 print('## waist',n,e['vertices'],e['modifiers'],flush=True)
 for b in e['bins']:
  print('## weights',b['z'],b['vertices'],{k:round(v['mean'],4) for k,v in b['weights'].items()},flush=True)
print('## native waist diagnosis saved',str(out/'waist_diagnosis.json'),flush=True)
