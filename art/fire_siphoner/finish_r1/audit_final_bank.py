"""All saved animation/plume pairs and synchronized death visibility in a fresh process."""
import bpy,sys,json,math,hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;sys.path[:0]=[str(HERE),str(UNIT/'transition_cloth_r1')]
import finish_common,preserve
from motion_common import ac
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((HERE/'final_receipt.json').read_text());assert sha(bpy.data.filepath)==r['candidate_sha256'];old=json.loads((UNIT/'plume_motion_r3/cloth_receipt.json').read_text());plume=bpy.data.objects['IB_Helmet10_plume'];rows={}
for label,pair in {**r['pairs'],**{'death_'+label:pair for label,pair in r['deaths'].items()}}.items():
 path=pair['display_file'] if label.startswith('death_') else old['clips'][label.replace('_low','').replace('_high','')]['file'];array=np.load(path)['display'];error=0;visibility=[]
 for u in np.linspace(0,1,9):
  t=1+u*(pair['range'][1]-1);finish_common.pose(r,label,t);ev=plume.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();actual=np.array([v.co[:] for v in mesh.vertices]);ev.to_mesh_clear();index=u*(len(array)-1) if pair['range'][1]>1 else 0.;lo=int(index);hi=min(lo+1,len(array)-1);expected=array[lo]*(1-index+lo)+array[hi]*(index-lo);sample=float(np.linalg.norm((actual-expected)*70,axis=1).max()*1000);assert np.isfinite(actual).all() and sample<.01,(label,t,sample);error=max(error,sample)
  if label.startswith('death_'):
   for key,name in pair['objects'].items():
    if not name:continue
    visible=not bpy.data.objects[name].hide_render;wanted=t>=pair['release'] if key=='drop' else t>=pair['blood_from'] if key=='blood' else True;assert visible==wanted,(label,key,t,visible,wanted)
   assert bpy.data.objects['Sol_Hand_Siphon'].hide_render==(t>=pair['release'])
  else:assert not any(not o.hide_render for o in bpy.data.objects if o.name.startswith(('FS_Finish_Death_','FS_Death_','Fire_Siphoner_Death_'))),('Death object leaking into living clip',label,t)
 rows[label]={'samples':9,'max_saved_plume_error_mm':error,'finite_geometry':True,'synchronized_visibility':True}
# Preserve the original baseline master, including all earlier actions.
protected=json.loads((UNIT/'plume_motion_r3/protected_motion_source.json').read_text());after=preserve.manifest()
for kind,entries in protected.items():assert all(after[kind].get(name)==value for name,value in entries.items()),('Original protected data changed',kind)
(HERE/'final_bank_checks.json').write_text(json.dumps({'candidate_sha256':r['candidate_sha256'],'complete':True,'living_banks':len(r['pairs']),'death_banks':len(r['deaths']),'clips':rows,'protected_baseline_preserved':{k:len(v) for k,v in protected.items()},'death_track_time_map':'All owners use source frame 1–90; terminal blood visible at 90; preview-only 91–120 omitted'},indent=2));print('ALL FINAL BANKS CHECKED',len(rows),max(row['max_saved_plume_error_mm'] for row in rows.values()),flush=True)
