"""Approved whole gait, exact approved rigid lance mount and source-matched wrist fit."""
from pathlib import Path
import bpy, sys, json, numpy as np
from mathutils import Matrix, Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
inventory=n.read(H/'source_inventory.json');rec=inventory['walk'];helmet=inventory['helmet']
patch=n.read(H.parent/'wrist_connection_r111/_work/reference_patch.json')
reference=n.read(H.parent/'wrist_connection_r111/_work/protected_before.json')
assert n.sha(R/rec['source'])==rec['sha256'];assert n.sha(R/helmet['source'])==helmet['sha256']
bpy.ops.wm.open_mainfile(filepath=str(R/helmet['source']));original=bpy.data.objects['R93_Cataphract_Helmet']
material_names=[s.material.name for s in original.material_slots];material_graphs=[n.graph(s.material) for s in original.material_slots]
bpy.ops.wm.open_mainfile(filepath=str(R/rec['source']));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();n.retain()
before=n.protected();states={o.name:n.c.state(o) for o in s.objects}
hand=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
assert n.c.mesh_hash(hand)==reference['meshes'][hand.name]
groups={g.index:g.name for g in hand.vertex_groups};native={'lowerarm_r','hand_r','CAT_R1_ARM_R_Twist'}|{b.name for b in rig.data.bones['hand_r'].children_recursive}
ids=[v.index for v in hand.data.vertices if sum(g.weight for g in v.groups if groups[g.group] in native)>.65]
weights=[[(groups[g.group],g.weight) for g in hand.data.vertices[i].groups if groups[g.group] in rig.data.bones and rig.data.bones[groups[g.group]].use_deform] for i in ids]
used={name for row in weights for name,_ in row};binds={name:n.c.matrix(rig.data.bones[name].matrix_local) for name in sorted(used)}
right={'selected_right_vertices':ids,'weights_sha256':n.c.digest(weights),'rest_bind_sha256':n.c.digest(binds),'actual_deform_bones':sorted(used)}
assert right==n.read(H.parent/'wrist_connection_r111/right_source_compatibility.json')['actual_right_region'],'Right hand source binding mismatch'
parts={}
for donor,p in patch['parts'].items():
 suffix='boots' if 'boots' in donor else 'Torso';name='R92_Cataphract_R83_Full_Original_'+suffix;o=bpy.data.objects[name]
 assert n.c.mesh_hash(o)==reference['meshes']['R97_Cataphract_R83_Full_Original_'+suffix],name
 target=np.array(p['changed_vertex_ids']);raw=np.array([v.co[:] for v in o.data.vertices],np.float32)
 assert np.array_equal(raw[target],np.array(p['original_positions'],np.float32))
 np.save(W/(suffix+'_original.npy'),raw)
 for i,co in zip(target,p['final_positions']):o.data.vertices[int(i)].co=co
 o.data.update();parts[name]={'changed_vertex_ids':target.tolist(),'raw_original_file':suffix+'_original.npy'}
group=hand.vertex_groups[patch['mask_group']];mask=np.array([next((g.weight for g in v.groups if g.group==group.index),0) for v in hand.data.vertices])
np.savez_compressed(W/'original_hand.npz',coordinates=np.array([v.co[:] for v in hand.data.vertices]),mask=mask)
for i in patch['restored_mask_vertices']:
 assert abs(mask[i]-patch['old_mask_weights'][str(i)])<1e-6;group.add([i],1,'REPLACE')
lance=bpy.data.objects['Cataphract_Lance'];mace=bpy.data.objects['Cataphract_Mace'];socket=bpy.data.objects['Cataphract_Right_Palm_Socket_R1']
approved_lance=next(o for o in inventory['lance']['objects'] if o['name']=='Cataphract_Lance')
assert n.c.mesh_hash(lance)==approved_lance['mesh_signature']
mount=Matrix(approved_lance['basis']);lance.animation_data_clear();lance.parent=socket;lance.parent_type='OBJECT';lance.parent_bone='';lance.matrix_parent_inverse=Matrix.Identity(4);lance.matrix_basis=mount
lance.hide_render=False;lance.hide_viewport=False;lance.hide_set(False);mace.hide_render=True
station=3.3*n.read(H.parent/'border_lance_r66/donor_samples.json')['pole']['grip_fraction_from_butt']
grip=mace.matrix_basis@Vector((0,0,.12));assert (mount@Vector((0,0,station))-grip).length<3e-6,'Approved shaft station must match actual original mace grip'
with bpy.data.libraries.load(str(R/helmet['source']),link=False) as (_,dst):dst.materials=list(material_names)
helm=bpy.data.objects['R92_Cataphract_Helmet']
for i,mat in enumerate(dst.materials):
 assert n.graph(mat)==material_graphs[i];mat.use_fake_user=True;helm.material_slots[i].link='OBJECT';helm.material_slots[i].material=mat
after=n.protected();allowed=set(parts)|{hand.name}
for field,items in before.items():assert all(after[field].get(name)==value for name,value in items.items() if field!='meshes' or name not in allowed),field
(W/'protected_before.json').write_text(json.dumps(before,indent=2)+'\n',encoding='utf8');(W/'object_states_before.json').write_text(json.dumps(states,indent=2)+'\n',encoding='utf8')
s.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
dest=W/'Cataphract_Scale_Lance_Walk_R112A.blend';assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
(H/'scene_receipt.json').write_text(json.dumps({'source':rec['source'],'source_sha256':rec['sha256'],'scene':dest.relative_to(R).as_posix(),'scene_sha256':n.sha(dest),
 'lance_authority':inventory['lance']['source'],'lance_authority_sha256':inventory['lance']['sha256'],'approved_lance_palm_mount':approved_lance['basis'],
 'actual_grip_station_m':station,'grip_palm_local':list(grip),'helmet_authority_sha256':helmet['sha256'],'approved_helmet_graphs':material_graphs,
 'wrist_authority_sha256':n.read(H.parent/'wrist_connection_r111/scene_receipt.json')['scene_sha256'],'parts':parts,'right_region_binding_match':right,
 'restored_mask_vertices':patch['restored_mask_vertices'],'period_frames':128,'fps':40,
 'scope':'Rigid lance swap using the approved palm-relative shaft/grip, exact source-matched R111 wrist/cuff fitting, original approved brighter R108 helmet shaders. No action, limb/finger pose, UV/deform weight, horse, shield, cape/plume or barding changes.',
 'status':'PROPOSED; saved complete-action equipment/contact checks and native visual review required. Four-stride native timing unchanged; production single-gait continuity, other loadouts and game stages pending.'},indent=2)+'\n',encoding='utf8')
print('## R112 source-matched walking lance/wrist/helmet native saved',n.sha(dest),flush=True)
