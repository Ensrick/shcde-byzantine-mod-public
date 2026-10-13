"""Identify native wrist and prove whether the approved fitting shares raw sources."""
from pathlib import Path
import bpy,sys,json,numpy as np,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';old=H.parent/'rider_rest_r110'
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
donor=R.parent/'shcde-mameluke-design/art/mameluke/design_r101'
patch=n.read(donor/'real_wrist_mesh_delta.json');approval=n.read(donor/'CURRENT_REVIEW.json');donor_rec=n.read(donor/'scene_receipt.json')
assert approval['scene_sha256']==donor_rec['scene_sha256']==n.sha(Path(donor_rec['scene']))
source=n.read(old/'scene_receipt.json');assert n.sha(R/source['scene'])==source['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(R/source['scene']));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];hand=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
mapping={'Mameluke_R88_Cataphract_R83_Full_Original_Torso':'R97_Cataphract_R83_Full_Original_Torso',
         'Mameluke_R88_Cataphract_R83_Full_Original_boots':'R97_Cataphract_R83_Full_Original_boots'}
rows={};buffers={};group=hand.vertex_groups[patch['mask_group']]
for src,name in mapping.items():
    o=bpy.data.objects[name];part=patch['parts'][src];ids=np.array(part['changed_vertex_ids'],np.int32)
    raw=np.array([v.co[:] for v in o.data.vertices],np.float32)
    error=float(np.max(np.abs(raw[ids]-np.array(part['original_positions'],np.float32))))
    total=part['unchanged_vertices']+len(ids)
    rows[name]={'vertices':len(raw),'reference_vertices':total,'changed_source_coordinate_error_m':error,
                'material_slots':[m.name if m else None for m in o.data.materials],
                'right_lower_arm_group_count':sum(any(q.group==o.vertex_groups['lowerarm_r'].index and q.weight>0 for q in v.groups) for v in o.data.vertices),
                'native_twist_group_present':'CAT_R1_ARM_R_Twist' in o.vertex_groups,
                'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in o.modifiers]}
    buffers[name]=raw
mask={v.index:next((q.weight for q in v.groups if q.group==group.index),0) for v in hand.data.vertices}
restore=patch['restored_mask_vertices'];mask_error=max(abs(mask[i]-patch['old_mask_weights'][str(i)]) for i in restore)
axis=rig.matrix_world@rig.pose.bones['lowerarm_r'].matrix
rows['hand']={'object':hand.name,'vertices':len(hand.data.vertices),'mask_group':group.name,
    'restorable_reference_vertices':len(restore),'old_mask_weight_error':mask_error,
    'mask_modifiers':[(m.name,m.vertex_group,m.invert_vertex_group,m.show_viewport,m.show_render) for m in hand.modifiers if m.type=='MASK'],
    'native_wrist_world':list(rig.matrix_world@rig.pose.bones['hand_r'].head)}
report={'source':source['scene'],'source_sha256':source['scene_sha256'],
    'reference_approved_scene':donor_rec['scene'],'reference_approved_scene_sha256':donor_rec['scene_sha256'],
    'reference_current_review_sha256':n.sha(donor/'CURRENT_REVIEW.json'),
    'reference_patch_sha256':n.sha(donor/'real_wrist_mesh_delta.json'),'mapping':mapping,'identified_regions':rows,
    'raw_patch_candidate_compatible':all(x['vertices']==x['reference_vertices'] and x['changed_source_coordinate_error_m']<2e-6 for name,x in rows.items() if name!='hand') and mask_error<1e-6,
    'limits':'Source coordinate and visibility compatibility only. Complete donor topology/UV/bind match and actual native cuff fit are still required.'}
(H/'source_inventory.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
(W/'reference_patch.json').write_text(json.dumps(patch,indent=2)+'\n',encoding='utf8')
np.savez_compressed(W/'original_raw.npz',**buffers)
print('## R111 actual wrist source compatibility',json.dumps(rows),flush=True)
assert report['raw_patch_candidate_compatible'],'Cannot transfer an incompatible raw fitting; inspect actual sources first'
np.savez_compressed(W/'original_hand.npz',coordinates=np.array([v.co[:] for v in hand.data.vertices]),mask=np.array(list(mask.values())))
protected=n.protected();states={o.name:n.c.state(o) for o in s.objects}
(W/'protected.json').write_text(json.dumps({'assets':protected,'states':states},indent=2)+'\n',encoding='utf8')
names=[b.name for b in rig.pose.bones];poses=[];mounts=[];hashes=[]
gear=['Cataphract_Mace','R97_R72_10_00','R97_R72_10_01','R97_R72_10_02']
for f in range(145):
    s.frame_set(f);bpy.context.view_layer.update()
    poses.append([np.array(rig.pose.bones[x].matrix_basis) for x in names]);hashes.append(n.c.rig_hash(bpy.data.objects['AnimalArmature']))
    mounts.append([np.array(bpy.data.objects[x].matrix_world) for x in gear])
np.savez_compressed(W/'source_motion.npz',names=names,poses=poses,gear=gear,mounts=mounts)
(W/'horse_hashes.json').write_text(json.dumps(hashes)+'\n',encoding='utf8')
print('## R111 complete native source and original hand preserved',flush=True)
