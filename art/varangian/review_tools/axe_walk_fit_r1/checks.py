"""Complete reopened half-frame preservation and actual equipped-surface audit."""
import bpy,sys,json,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from geometry import surface,overlap,hand
x=json.loads((S/'manifest.json').read_text());assert sha(x['candidate'])==x['candidate_sha256']
source=np.load(S/'source_motion.npz');names=x['bone_order'];protected=[i for i,n in enumerate(names) if n not in x['allowed_bones']]
def setup(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
    return bpy.context.scene,bpy.data.objects['Shared_Humanoid_CC0_Rig']
sc,rig=setup(GUARD);ag=surface(bpy.data.objects['Male_Peasant_Arms'],True);inv=np.linalg.inv(np.array(rig.matrix_world@rig.pose.bones['hand_l'].matrix));normal=hand(ag,'l');normal=normal@inv[:3,:3].T+inv[:3,3]
sc,rig=setup(WALK);original_right=[];baseline=[]
targets=['Male_Peasant_Arms','Varangian_Armour_BG','Varangian_Armour_Torso','Walk R2 cloak | Back mantle','Walk R2 cloak | Shoulder wrap','CC0_Head_Only']
for i in range(121):
    f=i/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();a=surface(bpy.data.objects['Male_Peasant_Arms'],True);original_right.append(hand(a,'r'))
    if i%15==0 or i==120:
        board=surface(bpy.data.objects[x['shield']]);baseline.append(dict(frame=f,board_contacts={n:overlap(board,a if n=='Male_Peasant_Arms' else surface(bpy.data.objects[n])) for n in targets}))
record('baseline_contacts.json',dict(source_sha256=x['source_sha256'],samples=baseline,support_missing=True))
sc,rig=setup(x['candidate']);fail=[];rows=[];pose_max=cloth_max=right_max=normal_max=mount_max=0.;first=None;last=None
for i in range(121):
    f=i/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    world=np.array([rig.matrix_world@b.matrix for b in rig.pose.bones]);pose=float(np.max(np.abs(world[protected]-source['world'][i,protected])));pose_max=max(pose_max,pose)
    value=np.array([[k.value for k in bpy.data.objects[n].data.shape_keys.key_blocks] for n in x['cloth']]);cloth=float(np.max(np.abs(value-source['cloth_values'][i])));cloth_max=max(cloth_max,cloth)
    a=surface(bpy.data.objects['Male_Peasant_Arms'],True);right=float(np.max(np.linalg.norm(hand(a,'r')-original_right[i],axis=1)));right_max=max(right_max,right)
    left=hand(a,'l');inv=np.linalg.inv(np.array(rig.matrix_world@rig.pose.bones['hand_l'].matrix));local=left@inv[:3,:3].T+inv[:3,3];assert len(local)==len(normal);shape=float(np.max(np.linalg.norm(local-normal,axis=1)));normal_max=max(normal_max,shape)
    weapon_error=float(np.max(np.abs(np.array(bpy.data.objects[x['weapon']].matrix_world)-source['weapon'][i])))
    board=bpy.data.objects[x['shield']];relative=(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix).inverted()@board.matrix_world;mount=float(np.max(np.abs(np.array(relative)-np.array(x['shield_forearm_mount']))));mount_max=max(mount_max,mount)
    bank={n:(a if n=='Male_Peasant_Arms' else surface(bpy.data.objects[n])) for n in targets};b=surface(board);contacts={n:overlap(b,g) for n,g in bank.items()}
    hw={}
    for n in x['hardware_mounts']:
        g=surface(bpy.data.objects[n]);hw[n]={target:overlap(g,v) for target,v in bank.items()}
    # Contact of the accepted wooden/leather grip with the closed fist is intentional.
    bad={n:d for n,d in hw.items() if any(count and not(target=='Male_Peasant_Arms' and n in ['Left shield | hand grip','Left shield | leather grip wrap']) for target,count in d.items())}
    if any(contacts.values()):fail.append(dict(frame=f,type='board_surface',contacts=contacts))
    if bad:fail.append(dict(frame=f,type='support_surface',contacts=bad))
    if max(pose,right,cloth,shape,weapon_error,mount)>3e-6:fail.append(dict(frame=f,type='preservation',pose=pose,right=right,cloth=cloth,shape=shape,weapon=weapon_error,mount=mount))
    feet=surface(bpy.data.objects['Varangian_Armour_BG']);gear=surface(bpy.data.objects[x['weapon']])
    rows.append(dict(frame=f,protected_pose_error=pose,normal_left_fist_local_error_m=shape,right_hand_world_error_m=right,cloth_values_error=cloth,axe_world_error=weapon_error,shield_mount_error=mount,board_contacts=contacts,hardware_contacts=hw,minimum_armor_height_m=float(feet['lo'][2]),minimum_axe_height_m=float(gear['lo'][2])))
    if i==0:first=world.copy()
    if i==120:last=world.copy()
    if i%30==0:print('WALK_SAVED_CHECK',f,len(fail),flush=True)
result=dict(candidate_sha256=x['candidate_sha256'],samples=121,protected_bones=len(protected),normal_left_fist_vertices=len(normal),protected_pose_max_error=pose_max,cloth_values_max_error=cloth_max,right_hand_world_max_error_m=right_max,normal_left_fist_max_error_m=normal_max,shield_mount_max_error=mount_max,seam_pose_error=float(np.max(np.abs(first-last))),failures=fail,rows=rows,limits=['Actual half-frame surface crossings and source replay; not containment or continuous collision.','Grip/wood/leather closed-fist contact explicitly classified, no other support contact waived.','Original baked cloak crossfade and in-place gait retained; no new cloth dynamics or runtime cadence proof.','No clinical joint certificate. Original arm motion retained; only accepted left wrist/digit basis restored.'])
record('native_checks_a.json',result)
print('WALK_AUDIT',json.dumps({k:v for k,v in result.items() if k not in ['rows','failures']}),'failures',len(fail),flush=True)
if fail:raise SystemExit(2)
