"""Explicit one-shot jitter filtering and gradual frozen corpse clothing.

Native trajectories remain untouched in their raw archives. This is a proposed
display treatment, requiring fresh finished-surface checks and author review.
"""
from pathlib import Path
import bpy,json,sys,numpy as np,hashlib
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/border_death_r68')
bpy.ops.wm.open_mainfile(filepath=str(W/'Cataphract_Death_R68_Body.blend'));scene=bpy.context.scene
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];frames={k:[] for k in ['cape','plume','armor']}
for f in range(1,194):
 scene.frame_set(f);bpy.context.view_layer.update()
 for k,a,b in [('cape',rig,'spine_03'),('plume',rig,'Head'),('armor',horse,'Torso2')]:frames[k].append(np.array(a.matrix_world@a.pose.bones[b].matrix))
frames={k:np.array(v) for k,v in frames.items()};report={'status':'PROPOSED explicit display filtering and settled corpse; not raw physics','filter':'Five (1,2,1)/4 passes in moving anchor coordinates; exact sewn vertices retained; mean final native hold blended over frames113..153 then held through193','cloth':{}}
for src,dst in [('armor_native_raw.npz','armor_processed.npz'),('cloth_native_raw.npz','cloth_processed.npz')]:
 raw=np.load(W/src);out={}
 for name in raw.files:
  q=raw[name];anchor='cape' if 'Cloak' in name else ('plume' if 'Plume' in name else 'armor');m=frames[anchor];inv=np.linalg.inv(m)
  local=np.einsum('fij,fnj->fni',inv[:,:3,:3],q-m[:,:3,3][:,None,:]);filtered=local.copy()
  for i in range(5):filtered=(np.concatenate([filtered[:1],filtered[:-1]])+2*filtered+np.concatenate([filtered[1:],filtered[-1:]]))/4
  t=np.clip((np.arange(1,194)-113)/40,0,1);t=t*t*(3-2*t);held=local[-40:].mean(0);filtered=filtered*(1-t[:,None,None])+held[None,:,:]*t[:,None,None]
  result=np.einsum('fij,fnj->fni',m[:,:3,:3],filtered)+m[:,:3,3][:,None,:]
  if anchor=='armor':
   threshold=1.24 if 'Front' in name else 1.16;pin=np.flatnonzero(q[0,:,2]>=threshold)
  else:pin=np.arange(15 if anchor=='cape' else 11)
  result[:,pin]=q[:,pin]
  # Filtering in a rotating frame can move a formerly grounded hem through
  # the plane. This is an explicit bounded display contact constraint, not
  # a claim that the raw solver produced these coordinates.
  before=result.copy();free=np.setdiff1d(np.arange(q.shape[1]),pin)
  floor=.036 if anchor=='armor' else (.016 if anchor=='cape' else .008)
  result[:,free,2]=np.maximum(result[:,free,2],floor)
  report['cloth'][name]={'vertices':q.shape[1],'pins':len(pin),'raw_hold_max_step_m':float(np.linalg.norm(np.diff(q[-41:],axis=0),axis=2).max()),'processed_hold_max_step_m':float(np.linalg.norm(np.diff(result[-41:],axis=0),axis=2).max()),'display_change_max_m':float(np.linalg.norm(result-q,axis=2).max()),'pins_error_m':float(np.abs(result[:,pin]-q[:,pin]).max())}
  report['cloth'][name]['floor_projection_max_m']=float(np.linalg.norm(result-before,axis=2).max());report['cloth'][name]['floor_projected_samples']=int(np.count_nonzero(result[:,:,2]!=before[:,:,2]))
  out[name]=result
 np.savez_compressed(W/dst,**out)
 report[dst+'_sha256']=hashlib.sha256((W/dst).read_bytes()).hexdigest()
(H/'display_processing.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('## explicit corpse filtering',report['cloth'],flush=True)
