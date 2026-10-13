"""Saved whole-gait fidelity and actual fitted wrist/lance geometry, integer/half phases."""
from pathlib import Path
import bpy, sys, json, numpy as np, math
from mathutils import Vector, Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
sys.path.insert(0,str(H.parent/'wrist_connection_r111'));import wrist_metrics as wm
sys.path.insert(0,str(R/'art/cataphract/candidates/right_arm_guard_r1'));import safe_pose
rec=n.read(H/'scene_receipt.json');patch=n.read(H.parent/'wrist_connection_r111/_work/reference_patch.json');before=n.read(W/'protected_before.json')
wm.LAYERS=list(rec['parts']);assert wm.LAYERS[-1].endswith('boots')
assert n.sha(R/rec['source'])==rec['source_sha256'];assert n.sha(R/rec['scene'])==rec['scene_sha256']
allowed=set(rec['parts'])|{wm.HAND}
def structure(o):
 excluded={o.vertex_groups[patch['mask_group']].index} if o.name==wm.HAND else set();me=o.data
 return n.c.digest({'polygons':[(list(p.vertices),p.material_index) for p in me.polygons],'edges':[list(e.vertices) for e in me.edges],
   'UVs':{u.name:[list(x.uv) for x in u.data] for u in me.uv_layers},'groups':[g.name for g in o.vertex_groups],
   'deform_weights':[[(g.group,g.weight) for g in v.groups if g.group not in excluded] for v in me.vertices],
   'shape_keys':None if me.shape_keys is None else [(k.name,[list(v.co) for v in k.data]) for k in me.shape_keys.key_blocks]})
bpy.ops.wm.open_mainfile(filepath=str(R/rec['source']));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
structures={name:structure(bpy.data.objects[name]) for name in allowed};baseline=wm.metrics()
rig_names=[o.name for o in s.objects if o.type=='ARMATURE'];bones={name:list(bpy.data.objects[name].pose.bones.keys()) for name in rig_names}
gear=['Cataphract_Right_Palm_Socket_R1','Cataphract_Shield']+[o.name for o in s.objects if o.type=='MESH' and o.name.startswith('R72_') and not o.hide_render]
secondary=['R92_Cataphract_Native_Cloth_Cloak_R1','R50_Physics_Cataphract_Plume','R50_Physics_Cataphract_R6_Front_Quarter_Armor','R50_Physics_Cataphract_R7_Hind_Quarter_Armor','Cataphract_R8_Fitted_Throat_Neck_Armor','Cataphract_R9_Joined_Poll_Face_Armor','Cataphract_R13_Upper_Tail_Lamellar_Closure']
samples=[];geometry={}
for half in range(257):
 phase=half/2;s.frame_set(int(phase),subframe=phase%1);bpy.context.view_layer.update()
 samples.append({'rigs':{name:np.array([np.array(bpy.data.objects[name].matrix_world@bpy.data.objects[name].pose.bones[b].matrix) for b in bones[name]]) for name in rig_names},'gear':{name:np.array(bpy.data.objects[name].matrix_world) for name in gear}})
 if half%4==0:geometry[half]={name:n.gk.world_mesh(bpy.data.objects[name])[0] for name in secondary}
 if half%64==0:print('## R112 protected native source gait captured',phase,flush=True)
bpy.ops.wm.open_mainfile(filepath=str(R/rec['scene']));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();actual=n.protected()
for field,items in before.items():assert all(actual[field].get(name)==value for name,value in items.items() if field!='meshes' or name not in allowed),field
for name,value in structures.items():assert structure(bpy.data.objects[name])==value,('Topology/UV/deform/finger change',name)
for donor,p in patch['parts'].items():
 suffix='boots' if 'boots' in donor else 'Torso';name='R92_Cataphract_R83_Full_Original_'+suffix;raw=np.array([v.co[:] for v in bpy.data.objects[name].data.vertices],np.float32)
 ids=np.array(p['changed_vertex_ids']);fixed=np.setdiff1d(np.arange(len(raw)),ids)
 assert np.array_equal(raw[ids],np.array(p['final_positions'],np.float32));assert np.array_equal(raw[fixed],np.load(W/(suffix+'_original.npy'))[fixed])
hand=bpy.data.objects[wm.HAND];reference=np.load(W/'original_hand.npz');assert np.array_equal(np.array([v.co[:] for v in hand.data.vertices]),reference['coordinates'])
mask=hand.vertex_groups[patch['mask_group']];weights=np.array([next((g.weight for g in v.groups if g.group==mask.index),0) for v in hand.data.vertices]);expected=reference['mask'].copy();expected[rec['restored_mask_vertices']]=1;assert np.array_equal(weights,expected)
states=n.read(W/'object_states_before.json');changes={'Cataphract_Lance','Cataphract_Mace','R92_Cataphract_Helmet'}
for name,value in states.items():
 state=n.c.state(bpy.data.objects[name])
 if name=='Cataphract_Mace':state['hide_render']=value['hide_render']
 elif name=='R92_Cataphract_Helmet':state['materials']=value['materials']
 elif name=='Cataphract_Lance':continue
 assert n.c.digest(state)==n.c.digest(value),('Unrelated attachment/object change',name)
assert [n.graph(slot.material) for slot in bpy.data.objects['R92_Cataphract_Helmet'].material_slots]==rec['approved_helmet_graphs']
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];setup=json.loads(rig['cataphract_arm_guard_setup']);lance=bpy.data.objects['Cataphract_Lance'];socket=bpy.data.objects['Cataphract_Right_Palm_Socket_R1'];mount=Matrix(rec['approved_lance_palm_mount']);grip=Vector(rec['grip_palm_local'])
blockers=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name not in [lance.name,wm.HAND,'Ground']]
assert len(blockers)>25,'Contact blocker selection must cover actual actor/horse/gear'
rows=[];max_pose=max_geometry=max_mount=max_grip=0
for half,sample in enumerate(samples):
 phase=half/2;s.frame_set(int(phase),subframe=phase%1);bpy.context.view_layer.update();safe_pose.require_safe(rig,setup)
 for name in rig_names:
  pose=np.array([np.array(bpy.data.objects[name].matrix_world@bpy.data.objects[name].pose.bones[b].matrix) for b in bones[name]]);max_pose=max(max_pose,float(np.abs(pose-sample['rigs'][name]).max()))
 for name,value in sample['gear'].items():max_mount=max(max_mount,float(np.abs(np.array(bpy.data.objects[name].matrix_world)-value).max()))
 assert np.max(np.abs(np.array(lance.matrix_world)-np.array(socket.matrix_world@mount)))<3e-6
 max_grip=max(max_grip,float(((lance.matrix_world@Vector((0,0,rec['actual_grip_station_m'])))-(socket.matrix_world@grip)).length))
 if half in geometry:
  for name,old in geometry[half].items():
   q=n.gk.world_mesh(bpy.data.objects[name])[0];assert q.shape==old.shape;max_geometry=max(max_geometry,float(np.abs(q-old).max()))
 wrist=wm.metrics();tree=n.gk.FrameTrees();q,tri=n.gk.world_mesh(lance);contacts={}
 from contact_geometry import crossing_pairs
 from mathutils.bvhtree import BVHTree
 pole=BVHTree.FromPolygons(q.tolist(),tri.tolist(),all_triangles=True)
 for ob in blockers:
  v,t=n.gk.world_mesh(ob)
  if not len(t):continue
  pairs=pole.overlap(BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True))
  if pairs:contacts[ob.name]=crossing_pairs(q,tri,v,t,pairs)
 axis=(lance.matrix_world.to_3x3()@Vector((0,0,1))).normalized();rows.append({'phase':phase,'wrist':wrist,'lance_crossings':{k:v for k,v in contacts.items() if v},'lance_tilt_from_vertical_deg':math.degrees(axis.angle(Vector((0,0,1))))})
 if half%48==0:print('## R112 saved gait, fitted wrist and lance checked',phase,flush=True)
report={'candidate_sha256':rec['scene_sha256'],'source_sha256':rec['source_sha256'],'native_half_phases':257,'baseline_wrist':baseline,
 'full_original_rider_horse_pose_error':max_pose,'source_shield_socket_world_error':max_mount,'approved_grip_error_m':max_grip,
 'native_secondary_and_barding_samples':len(geometry),'original_secondary_and_barding_maximum_world_error_m':max_geometry,
 'all_original_meshes_except_exact_cuff_visibility_fit_preserved':True,'all_original_UVs_deform_weights_fist_shapes_actions_rest_bind_and_material_graphs_preserved':True,
 'approved_bright_helmet_object_slots_match':True,'actual_contact_blockers':[o.name for o in blockers],
 'maximum_rim_wrist_distance_m':max(x['wrist']['outer_rim_to_actual_wrist_distance_m']['max'] for x in rows),
 'maximum_fist_crossings':max(sum(v['fist_crossing_pairs'] for v in x['wrist']['layers'].values()) for x in rows),
 'maximum_lance_crossings':max(sum(x['lance_crossings'].values()) for x in rows),'phases':rows,
 'limits':'Finite integer/half-phase native surface and source-relative guard checks, not continuous containment or universal human limits. Shaft/finger contact is intentional; explicit source-approved palm station/direction and native closeups check that grasp. Source128frame/four-stride cloth timing preserved; single-gait export cadence, other loadouts and game acceptance remain pending.',
 'status':'CHECKED native source fidelity; actual visual review and author verdict separate.'}
(H/'saved_checks_A.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
assert max_pose<3e-6 and max_mount<3e-6 and max_grip<3e-6 and max_geometry<3e-6
assert report['maximum_rim_wrist_distance_m']<.010;assert report['maximum_fist_crossings']==0;assert report['maximum_lance_crossings']==0
print('## R112 complete saved-action fidelity/contact checks pass',flush=True)
