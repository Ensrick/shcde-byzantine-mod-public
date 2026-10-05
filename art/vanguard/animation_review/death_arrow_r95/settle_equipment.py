"""Guide post-impact equipment to one flat held landing, suppress repeated rocking."""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
m=json.loads((HERE/'manifest.json').read_text());scene=bpy.context.scene;record={}
for key in ('shield','sword'):
 o=bpy.data.objects['Vanguard_R95_Death_'+key];assert o.rotation_mode=='QUATERNION';coords=[v.co.copy() for v in o.data.vertices];samples=[]
 for i in range(449):
  f=i*.25;scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();samples.append(o.matrix_world.copy())
 array=np.asarray([list(v) for v in coords]);vals,axes=np.linalg.eigh(np.cov(array.T));normal=Vector(axes[:,0]);ref=samples[24*4];baseq=ref.to_quaternion();worldnormal=baseq@normal
 direction=Vector((0,0,1 if worldnormal.z>=0 else -1));targetq=worldnormal.rotation_difference(direction)@baseq
 targetloc=samples[82*4].translation.copy();scale=samples[82*4].to_scale();target=Matrix.LocRotScale(targetloc,targetq,scale)
 target.translation.z+=.004-min((target@v).z for v in coords)
 keys={};last=None
 for i,base in enumerate(samples):
  f=i*.25;w=max(0,min(1,(f-24)/20));w=w*w*(3-2*w);loc,q,s=base.decompose();lt,qt,st=target.decompose()
  matrix=Matrix.LocRotScale(loc.lerp(lt,w),q.slerp(qt,w),s.lerp(st,w));matrix.translation.z+=max(0,.004-min((matrix@v).z for v in coords))
  loc,q,s=matrix.decompose()
  if last:q.make_compatible(last)
  last=q.copy()
  for field,val in [('location',loc),('rotation_quaternion',q),('scale',s)]:
   for j,v in enumerate(val):keys.setdefault((field,j),[]).extend((f,float(v)))
 ac.write_keys('Vanguard_R95_'+key+'_Guided_Settle',o,keys);record[key]=dict(start_physics_frame=24,held_from_frame=44,flat_normal_world=list(targetq@normal),target_matrix=[list(r) for r in target])
out=Path(m['raw_render_root'])/'settled';out.mkdir(exist_ok=True);dest=out/'vanguard_arrow_death_r95.blend';scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m.update(pre_settle=dict(scene=m['scene'],sha256=m['sha256'],reason='Complete phase inspection shows excessive shield rocking after impact; not delivered as final.'),scene=str(dest),sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),raw_render_root=str(out),equipment_settle=record,kit='sword_shield_default',shield_guidance='Post-release +0.4m outward translation clears falling feet; post-impact equipment settle supersedes late Bullet wobble.',status='Post-impact settling correction pending checks and full preview')
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R95 one flat equipment settle saved',m['sha256'],flush=True)
