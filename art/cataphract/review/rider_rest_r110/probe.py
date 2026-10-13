"""Read actual complete R109 rider motion before choosing amplification."""
from pathlib import Path
import bpy,sys,json,numpy as np,math
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
rec=n.read(H.parent/'relaxed_idle_r109/head_turn_scene_receipt.json');p=R/rec['scene'];assert n.sha(p)==rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
names=[b.name for b in rig.pose.bones];allowed=['spine_01','spine_02','spine_03','neck_01','Head']
assets=n.protected();states={o.name:n.c.state(o) for o in s.objects}
rows=[];bases=[];worlds=[];chests=[];heads=[];capes=[];plumes=[];horses=[]
for f in range(145):
    s.frame_set(f);bpy.context.view_layer.update()
    bases.append([np.array(rig.pose.bones[x].matrix_basis) for x in names]);worlds.append(np.array(rig.matrix_world))
    chests.append(np.array(rig.matrix_world@rig.pose.bones['spine_03'].matrix));heads.append(np.array(bpy.data.objects['R97_Cataphract_Helmet'].matrix_world))
    capes.append(n.raw(bpy.data.objects['R109_Current_Idle_Cloth']));plumes.append(n.raw(bpy.data.objects['R109_Current_Idle_Plume']))
    horses.append(n.c.rig_hash(horse))
    if f%36==0:print('## R110 source rider motion captured',f,flush=True)
a=np.array(bases);metrics={}
for name in allowed:
    i=names.index(name);q0=Matrix(a[0,i]).to_quaternion();angles=[]
    for v in a[:,i]:angles.append(math.degrees(q0.rotation_difference(Matrix(v).to_quaternion()).angle))
    metrics[name]={'source_rotation_extent_deg':max(angles),'source_translation_extent_m':float(np.linalg.norm(a[:,i,:3,3]-a[0,i,:3,3],axis=1).max())}
np.savez_compressed(W/'source_head_turn.npz',names=names,bases=a,worlds=worlds,chests=chests,heads=heads,cape=capes,plume=plumes)
(W/'source_protected.json').write_text(json.dumps({'source':rec,'assets':assets,'states':states,'horse_rig_hashes':horses},indent=2)+'\n',encoding='utf8')
report={'source_sha256':rec['scene_sha256'],'source_relative_axial_ranges':metrics,'full_source_joint_count':len(names),'samples':145,'rider_world_travel_m':float(np.linalg.norm(np.array(worlds)[:,:3,3]-worlds[0][:3,3],axis=1).max()),'plan':'Amplify existing coupled axial deltas only; keep native horse/seat, lower body and limb bases, original shape/material/constraints and fixed native fists. Transport original cape/plume relative secondary motion via measured current chest/helmet frames. Not new cloth physics.'}
(H/'source_motion.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print('## R110 actual source axial ranges',json.dumps(metrics),flush=True)
