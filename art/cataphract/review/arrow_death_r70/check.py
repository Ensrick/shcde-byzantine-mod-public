from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import *
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'))
import common as c
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));protected={};metrics=[]
for label,path in [('source',rec['source']),('candidate',rec['scene'])]:
 assert sha(Path(path))==rec['source_sha256' if label=='source' else 'sha256'];bpy.ops.wm.open_mainfile(filepath=path);s=bpy.context.scene
 meshes=[o for o in s.objects if o.type=='MESH' and o.name!=rec['arrow']];rigs=[o for o in s.objects if o.type=='ARMATURE']
 assets={'meshes':{o.name:c.mesh_hash(o) for o in meshes},'rest':{o.name:{b.name:np.array(b.matrix_local).tolist() for b in o.data.bones} for o in rigs}}
 if label=='source':
  protected['assets']=assets;protected['materials']={m.name:c.material_hash(m) for m in bpy.data.materials}
 else:
  assert assets==protected['assets']
  assert all(c.material_hash(bpy.data.materials[n])==h for n,h in protected['materials'].items())
 for k in range(385):
  f=1+k/2;frame(f);dg=bpy.context.evaluated_depsgraph_get();state={}
  for o in meshes:
   ev=o.evaluated_get(dg);me=ev.to_mesh();co=np.empty((len(me.vertices),3),dtype=np.float32);me.vertices.foreach_get('co',co.ravel());ev.to_mesh_clear();state[o.name]=hashlib.sha256(co.tobytes()+np.array(ev.matrix_world,dtype=np.float32).tobytes()).hexdigest()
  for o in rigs:state['rig:'+o.name]=hashlib.sha256(np.array([b.matrix_basis for b in o.pose.bones],dtype=np.float32).tobytes()).hexdigest()
  if label=='source':protected[k]=state
  else:assert state==protected[k],f
  if k%96==0:print('## protected saved whole animation',label,f,flush=True)
 if label=='candidate':
  arrow=bpy.data.objects[rec['arrow']];pool=bpy.data.objects[rec['rider_pool']]
  for k in range(769):
   f=1+k/4;frame(f);p,m=pose(rec['anchor']);expected=m@Vector(rec['anchor']['outward_local']);err=(arrow.matrix_world.translation-p).length;angle=arrow.matrix_world.to_3x3().col[2].angle(expected)
   v,_=world(arrow);low=min(q.z for q,local in zip(v,arrow.data.vertices) if local.co.z>=0)
   assert err<1e-5 and angle<.002,(f,err,angle);assert low>=-.002,(f,'arrow floor',low)
   if f>=73:assert (pool.scale-Vector((1,1,1))).length<1e-6,(f,'rider blood missing')
   metrics.append([f,err,angle,low])
(H/'saved_checks.json').write_text(json.dumps({'candidate_sha256':rec['sha256'],'protected_samples_per_scene':385,'preserved':'All original meshes, UV/weights, rest rigs, materials; evaluated meshes/world matrices including lance/pool and local rig poses identical at all193integers192half frames.','arrow_samples':769,'maximum_anchor_error_m':max(x[1] for x in metrics),'maximum_axis_error_rad':max(x[2] for x in metrics),'minimum_exposed_arrow_z_m':min(x[3] for x in metrics),'blood_full_frames':[73,193],'limitations':'Sampled actual native attachment/floor; not continuous collision, runtime projectile routing or game approval.'},indent=2),encoding='utf-8')
print('## all protected motion unchanged; arrow quarterframes and rider blood verified',flush=True)
