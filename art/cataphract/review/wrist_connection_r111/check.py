"""Reopen complete native action and verify exact scoped wrist correction."""
from pathlib import Path
import bpy,sys,json,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
sys.path.insert(0,str(R/'art/cataphract/candidates/right_arm_guard_r1'));import safe_pose
sys.path.insert(0,str(H))
import wrist_metrics as wm
rare='--' in sys.argv and sys.argv[-1]=='rare';prefix='rare_' if rare else ''
rec=n.read(H/(prefix+'scene_receipt.json'));patch=n.read(W/'reference_patch.json');original=np.load(W/'original_raw.npz');hand_ref=np.load(W/'original_hand.npz')
assert n.sha(R/rec['scene'])==rec['scene_sha256'];assert n.sha(R/rec['source'])==rec['source_sha256']
before=n.read(W/(prefix+'protected_before.json'));allowed=set(rec['parts'])|{wm.HAND}

def structure(ob):
    m=ob.data;excluded={ob.vertex_groups[patch['mask_group']].index} if ob.name==wm.HAND else set()
    return n.c.digest({'topology':[(list(p.vertices),p.material_index) for p in m.polygons],
        'edges':[list(e.vertices) for e in m.edges],'uv':{u.name:[list(x.uv) for x in u.data] for u in m.uv_layers},
        'groups':[g.name for g in ob.vertex_groups],
        'weights':[[(g.group,g.weight) for g in v.groups if g.group not in excluded] for v in m.vertices],
        'shape_keys':None if m.shape_keys is None else [(k.name,[list(v.co) for v in k.data]) for k in m.shape_keys.key_blocks]})

bpy.ops.wm.open_mainfile(filepath=str(R/rec['source']));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
source_structures={name:structure(bpy.data.objects[name]) for name in allowed};rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
states={o.name:n.c.state(o) for o in s.objects};baseline=wm.metrics();samples=[]
names=[b.name for b in rig.pose.bones]
gear=['Cataphract_Mace','Cataphract_Right_Palm_Socket_R1','R97_R72_10_00','R97_R72_10_01','R97_R72_10_02']
for half in range(289):
    phase=half/2;s.frame_set(int(phase),subframe=phase%1);bpy.context.view_layer.update()
    samples.append({'rigs':{o.name:n.c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'},
                    'pose':np.array([np.array(rig.pose.bones[x].matrix) for x in names]),
                    'world':np.array(rig.matrix_world),'gear':{x:np.array(bpy.data.objects[x].matrix_world) for x in gear}})
bpy.ops.wm.open_mainfile(filepath=str(R/rec['scene']));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
actual=n.protected()
for key,items in before.items():
    assert all(actual[key].get(name)==value for name,value in items.items() if key!='meshes' or name not in allowed),key
for name,value in states.items():assert n.c.digest(n.c.state(bpy.data.objects[name]))==n.c.digest(value),name
for name,value in source_structures.items():assert structure(bpy.data.objects[name])==value,('Changed topology/UV/deform weights/fingers/shapes',name)
for donor,name in n.read(H/'source_inventory.json')['mapping'].items():
    raw=np.array([v.co[:] for v in bpy.data.objects[name].data.vertices],np.float32);part=patch['parts'][donor];ids=np.array(part['changed_vertex_ids'])
    fixed=np.setdiff1d(np.arange(len(raw)),ids)
    assert np.array_equal(raw[ids],np.array(part['final_positions'],np.float32))
    assert np.array_equal(raw[fixed],original[name][fixed])
hand=bpy.data.objects[wm.HAND];assert np.array_equal(np.array([v.co[:] for v in hand.data.vertices]),hand_ref['coordinates'])
group=hand.vertex_groups[patch['mask_group']];mask=np.array([next((g.weight for g in v.groups if g.group==group.index),0) for v in hand.data.vertices])
expected=hand_ref['mask'].copy();expected[rec['restored_mask_vertices']]=1;assert np.array_equal(mask,expected)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];setup=json.loads(rig['cataphract_arm_guard_setup']);rows=[]
for half,sample in enumerate(samples):
    phase=half/2;s.frame_set(int(phase),subframe=phase%1);bpy.context.view_layer.update();safe_pose.require_safe(rig,setup)
    assert {o.name:n.c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'}==sample['rigs']
    assert np.max(np.abs(np.array(rig.matrix_world)-sample['world']))<3e-6
    assert np.max(np.abs(np.array([np.array(rig.pose.bones[x].matrix) for x in names])-sample['pose']))<3e-6
    for name,value in sample['gear'].items():assert np.max(np.abs(np.array(bpy.data.objects[name].matrix_world)-value))<3e-6,(phase,name)
    row=wm.metrics();row['phase']=phase;rows.append(row)
    if half%48==0:print('## R111 actual fitted wrist and original complete action checked',phase,flush=True)
report={'candidate_sha256':rec['scene_sha256'],'source_sha256':rec['source_sha256'],'source_baseline_actual_wrist':baseline,
    'saved_native_half_phases':289,'whole_original_pose_mounts_horse_and_rig_preserved':True,
    'protected_hand_coordinates_topology_UVs_all_deform_weights_and_fingers':True,
    'exact_restored_wrist_visibility_and_matched_cuff_coordinates':True,
    'all_other_meshes_materials_images_actions_rest_and_object_states_retained':True,
    'actual_phases':rows,'maximum_rim_wrist_distance_m':max(x['outer_rim_to_actual_wrist_distance_m']['max'] for x in rows),
    'maximum_fist_crossings':max(sum(v['fist_crossing_pairs'] for v in x['layers'].values()) for x in rows),
    'status':'PROPOSED; finite native checks and visual agent review, author verdict pending. No installation.'}
(H/(prefix+'saved_checks.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
assert report['maximum_rim_wrist_distance_m']<.010,'Visible rim must closely fit the actual original wrist'
assert report['maximum_fist_crossings']==0,'Cuff must not pierce the actual original hand/fingers'
print('## R111 complete saved original-action/wrist checks pass',report['maximum_rim_wrist_distance_m'],flush=True)
