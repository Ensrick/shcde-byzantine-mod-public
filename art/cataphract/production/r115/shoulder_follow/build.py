"""Repair anatomically invalid hip-only collar skin; retain the entry pose exactly."""
from pathlib import Path
import bpy,sys,json
import numpy as np
H=Path(__file__).resolve().parent;R=H.parents[4];W=H/'_work';W.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(R/'art/cataphract/review/relaxed_idle_r109'))
import native as n
rec=n.read(H.parent/'forward_cuff_D_receipt.json');path=R/rec['scene'];assert n.sha(path)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path))
s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();before=n.protected()
ob=next(o for o in s.objects if not o.hide_render and o.name.endswith('Full_Original_Torso'));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];assert len(ob.modifiers)==1 and ob.modifiers[0].type=='ARMATURE' and not ob.modifiers[0].use_deform_preserve_volume
q0,tr=n.gk.world_mesh(ob);groups={g.index:g.name for g in ob.vertex_groups};weights=[{groups[g.group]:g.weight for g in v.groups if groups[g.group] in rig.data.bones} for v in ob.data.vertices]
# Collar/cross-strap upper-body vertices must not be bound solely to the hips.
# These are the R83 no-eligible-nearby-body-skin fallback, not natural waist skin.
regions=n.read(H/'region_probe.json');assert regions['source_sha256']==rec['scene_sha256']
ids=sorted(set(i for region in regions['faulty_upper_skin_regions'] for i in region['ids']))
assert 0<len(ids)<150,('Bounded actual erroneous collar selection',len(ids))
assert all(weights[i].get('pelvis',0)>.999 and q0[i,2]>1.99 for i in ids)
skinmat={name:np.array(rig.matrix_world@rig.pose.bones[name].matrix@rig.data.bones[name].matrix_local.inverted())@np.array(rig.matrix_world.inverted()@ob.matrix_world) for name in rig.data.bones.keys()}
patches=[]
for i in ids:
 # This upper cuirass/collar trim is chest mounted; do not extrapolate distant
 # body-skin neighbors or repeat R83's nearest-surface fallback.
 target={'spine_03':1.0}
 m=sum(skinmat[name]*value for name,value in target.items());co=np.linalg.solve(m,np.r_[q0[i],1])[:3];v=ob.data.vertices[i];original=list(v.co)
 for name in weights[i]:ob.vertex_groups[name].remove([i])
 for name,value in target.items():ob.vertex_groups[name].add([i],value,'REPLACE')
 v.co=co;patches.append({'id':i,'original_co':original,'final_co':list(v.co),'original_weights':weights[i],'final_weights':target,'anatomical_attachment':'upper chest/cuirass, spine_03'})
ob.data.update();bpy.context.view_layer.update();q,_=n.gk.world_mesh(ob);entry_error=float(np.max(np.abs(q-q0)));assert entry_error<1e-6,entry_error
after=n.protected()
for key,vals in before.items():assert all(after[key].get(name)==val for name,val in vals.items() if key!='meshes' or name!=ob.name),key
dest=W/'Cataphract_Forward_Shoulder_Follow_F.blend';assert not dest.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
out={'source':rec['scene'],'source_sha256':rec['scene_sha256'],'scene':dest.relative_to(R).as_posix(),'scene_sha256':n.sha(dest),'object':ob.name,'patches':patches,'selected_vertices':len(ids),'original_entry_pose_error_m':entry_error,'protected':before,'scope':'Only erroneous hip-only collar skin and its bind coordinates; source appearance at entry, hands/cuffs/actions/rigs/UV/materials/cloth retained. Full action and visual/author review pending.'}
(H/'candidate_receipt.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');print('## Shoulder corrected',len(ids),'entry_error',entry_error,'native',out['scene_sha256'],flush=True)
