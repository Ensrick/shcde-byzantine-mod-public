"""Complete walk carry preview; original right-hand/body action retained."""
import bpy,json,math,hashlib,sys
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_walk_carry_loop_r1'
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def mat(m):return [list(x) for x in m]
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];local=[tuple(p.co) for p in m.vertices];materials=[p.material_index for p in m.loop_triangles];names={g.index:g.name for g in o.vertex_groups};weights=[{names[g.group]:g.weight for g in p.groups} for p in m.vertices];e.to_mesh_clear();return v,t,local,materials,weights
S=R/'art/varangian/review/onehand_walk_r2/Varangian_OneHand_Walk_R2_sword.blend';source_sha='300906a0923ebd5f13c51bfb8727ef399c69c87ede2657a16c107fbbc08c96b3';assert sha(S)==source_sha
angle_report=R/'art/varangian/review/sword_walk_weapon_only_r1/candidate/report.json';assert json.loads(angle_report.read_text(encoding='utf-8'))['roll_degrees']==30
shield_report=R/'art/varangian/review/onehand_shield_tilt_r2/report.json';shield_target=Matrix(json.loads(shield_report.read_text(encoding='utf-8'))['before_after']['top_out']['matrix'])
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bone_names=[b.name for b in rig.pose.bones];source_action_name=rig.animation_data.action.name;constraint_inventory={b.name:[{'name':c.name,'type':c.type,'mute':c.mute,'influence':c.influence} for c in b.constraints] for b in rig.pose.bones};archive=np.load(O/'source_pose.npz');source=[];skin=archive['skin']
for i,f in enumerate(archive['frames']):source.append({'frame':float(f),'basis':{n:Matrix(archive['basis'][i,j].tolist()) for j,n in enumerate(bone_names)},'hand_world':Matrix(archive['hand_world'][i].tolist()),'weapon':Matrix(archive['weapon_world'][i].tolist())})
expected=json.loads((O/'failed_reopen_bookkeeping/failure_record.json').read_text(encoding='utf-8'));candidate_sha=sha(O/'candidate.blend');assert candidate_sha==expected['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(O/'candidate.blend'),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];arms=bpy.data.objects['Male_Peasant_Arms'];turn.rotation_euler.z=0;sc.frame_set(15);bpy.context.view_layer.update();left_delta=source[30]['basis']['upperarm_l'].inverted()@rig.pose.bones['upperarm_l'].matrix_basis;mount=(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix).inverted()@shield.matrix_world
assert {b.name:[{'name':c.name,'type':c.type,'mute':c.mute,'influence':c.influence} for c in b.constraints] for b in rig.pose.bones}==constraint_inventory
sc.frame_set(0);v,t,l,m,w=surface(arms);hand_indices=[j for j,groups in enumerate(w) if sum(value for n,value in groups.items() if n=='hand_r' or (n.endswith('_r') and n.startswith(('index','middle','ring','pinky','thumb'))))>=.95];assert len(hand_indices)==skin.shape[1]
rows=[]
for index,row in enumerate(source):
 f=row['frame'];sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 errors={n:max(abs(a-b) for x,y in zip(m,rig.pose.bones[n].matrix_basis) for a,b in zip(x,y)) for n,m in row['basis'].items() if n!='upperarm_l'};assert max(errors.values())<1e-6,'Unrelated source pose changed'
 hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix;hand_error=max(abs(a-b) for x,y in zip(hand,row['hand_world']) for a,b in zip(x,y));assert hand_error<1e-6
 av,at,al,ami,aw=surface(arms);hand_error_skin=float(np.max(np.linalg.norm(np.array([av[j][:] for j in hand_indices])-skin[index],axis=1)));assert hand_error_skin<1e-6
 origin=(weapon.matrix_world.translation-row['weapon'].translation).length;axis=((weapon.matrix_world.to_3x3()@Vector((0,0,1))).normalized()-(row['weapon'].to_3x3()@Vector((0,0,1))).normalized()).length;assert origin<1e-6 and axis<1e-6
 bank={n:surface(bpy.data.objects[n]) for n in ['Varangian_Armour_Torso','Varangian_Armour_BG','CC0_Head_Only']};bank['Male_Peasant_Arms']=(av,at,al,ami,aw)
 wv,wt,wl,wmi,ww=surface(weapon);sv,st,sl,smi,sw=surface(shield);wb=BVHTree.FromPolygons(wv,wt,all_triangles=True);sb=BVHTree.FromPolygons(sv,st,all_triangles=True);weapon_counts={};shield_counts={};unexpected=[]
 for n,(v,t,local,mats,weights) in bank.items():
  target=BVHTree.FromPolygons(v,t,all_triangles=True);pairs=wb.overlap(target);weapon_counts[n]=len(pairs);shield_counts[n]=len(sb.overlap(target))
  if n=='Male_Peasant_Arms':
   for i,j in pairs:
    name=weapon.data.materials[wmi[i]].name;zs=[wl[k][2] for k in wt[i]];grip=(name=='varangian_sword_grip' and min(zs)>=-.055 and max(zs)<=.049) or (name=='varangian_sword_gold_restored' and min(zs)>=-.055 and max(zs)<-.045);palm=[sum(w for key,w in weights[k].items() if key=='hand_r' or (key.endswith('_r') and key.startswith(('index','middle','ring','pinky','thumb')))) for k in t[j]]
    if not(grip and min(palm)>=.95):unexpected.append([i,j,name,min(zs),max(zs),min(palm)])
 weapon_counts['Shield']=len(wb.overlap(sb));clear=all(v==0 for k,v in weapon_counts.items() if k!='Male_Peasant_Arms') and not unexpected
 shield_mount_error=max(abs(a-b) for x,y in zip((rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix).inverted()@shield.matrix_world,mount) for a,b in zip(x,y));assert shield_mount_error<5e-6
 rows.append({'frame':f,'unchanged_pose_max_error':max(errors.values()),'hand_world_error':hand_error,'actual_hand_skin_error_m':hand_error_skin,'weapon_origin_error_m':origin,'weapon_axis_error':axis,'shield_forearm_mount_error':shield_mount_error,'weapon_contacts':weapon_counts,'unexpected_grip_pairs':unexpected,'shield_contacts':shield_counts,'weapon_clearance_passed':clear})
 if index%30==0:print('SAVED_NATIVE_CHECK',f,flush=True)
assert sha(S)==source_sha
seam={n:max(abs(a-b) for x,y in zip(source[0]['basis'][n],source[-1]['basis'][n]) for a,b in zip(x,y)) for n in bone_names};assert max(seam.values())<1e-5
report={'state':'FULL_LOOP_PREVIEW_AUTHOR_PENDING','source':str(S.relative_to(R)),'source_sha256':source_sha,'candidate':'candidate.blend','candidate_sha256':candidate_sha,'source_action':source_action_name,'donor':'art/shared_humanoid/assets/UAL2_Standard.glb','donor_action':'Walk_Carry_Loop','frames':[0,60],'unique_native_frames':60,'fps':30,'duration_seconds':2,'weapon_roll_degrees':30,'wrist_roll_degrees_added':0,'actual_hand_vertex_count':len(hand_indices),'rows':rows,'seam_source_pose_error':max(seam.values()),'constraint_inventory':constraint_inventory,'shield_mount':mat(mount),'left_upperarm_basis_delta':mat(left_delta),'physical_clearance_passed':all(r['weapon_clearance_passed'] for r in rows),'helper_sha256':sha(Path(__file__)),'limits':['Existing complete walk body/timing/legs/right arm and hand/wrist/fingers unchanged.','Source baked cloak/shape-key action preserved, no new cloth solve for altered shield carry.','Original in-place motion; runtime travel/cadence untested.','Known pommel/backing fit is still unresolved; actual contacts reported, not waived.','Half-frame saved checks cover named surfaces only; no containment or clinical anatomy certificate.','Preview only, no export/install/runtime/game/desktop changes.']}
(O/'manifest.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('SAVED_WALK_CARRY_READY',candidate_sha,flush=True)
