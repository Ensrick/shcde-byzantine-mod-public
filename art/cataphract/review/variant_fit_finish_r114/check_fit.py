"""Saved complete rest: source preservation, actual cuff distance and shield support."""
from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
sys.path.insert(0,str(H.parent/'wrist_connection_r111'));from wrist_metrics import surface
sys.path.insert(0,str(R/'art/cataphract/review/shield_collision_r71'));from contact_geometry import crossing_pairs
rec=n.read(H/'fit_receipt.json');path=R/rec['scene'];assert n.sha(path)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene;bpy.context.view_layer.update()
allowed=set(rec['parts'])|{'Cataphract_Varangian_Gloved_Hands_R2'};saved=n.protected()
for key,values in rec['preserved_source_signatures'].items():assert all(saved[key].get(name)==value for name,value in values.items() if key!='meshes' or name not in allowed),key
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];relative=Matrix(rec['round_mount']['relative']);root=bpy.data.objects['R114_Round_Forearm_Mount'];rows=[]
for f in np.arange(0,144.1,6):
 s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();w=np.array(rig.matrix_world@rig.pose.bones['hand_l'].head);e=np.array(rig.matrix_world@rig.pose.bones['lowerarm_l'].head);axis=w-e;axis/=np.linalg.norm(axis)
 q,t,_,ws=surface(bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']);station=(q-w)@axis;rad=np.linalg.norm(q-w-station[:,None]*axis,axis=1)
 ids={i for i in range(len(q)) if -.09<station[i]<.10 and rad[i]<.11};faces=np.array([x for x in t if all(int(i) in ids for i in x)],np.int32);assert len(faces)>20
 tree=BVHTree.FromPolygons(q.tolist(),faces.tolist(),all_triangles=True);cuffs={}
 for name,patch in rec['parts'].items():
  v,tt,raw,_=surface(bpy.data.objects[name]);lookup={int(i):k for k,i in enumerate(raw)};assert set(patch['original_rim_ids'])<=set(lookup)
  rim=v[[lookup[i] for i in patch['original_rim_ids']]];dist=[float(tree.find_nearest(Vector(p))[3])for p in rim]
  cuffs[name]={'rim_points':len(rim),'wrist_distance_min_m':min(dist),'wrist_distance_max_m':max(dist)}
 crossings={}
 for name in ['R97_R72_10_00','R97_R72_10_01']:
  v,tt=n.gk.world_mesh(bpy.data.objects[name]);pairs=BVHTree.FromPolygons(v.tolist(),tt.tolist(),all_triangles=True).overlap(tree);crossings[name]=crossing_pairs(v,tt,q,faces,pairs)
 palm=rig.matrix_world@rig.pose.bones['hand_l'].matrix@Vector((-.022,.045,0));grip_distance=float(tree.find_nearest(palm)[3])
 expected=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix@relative;err=float(np.max(np.abs(np.array(root.matrix_world)-np.array(expected))))
 rows.append({'frame':float(f),'cuffs':cuffs,'shield_board_rim_to_local_hand_crossings':crossings,'palm_channel_to_glove_surface_m':grip_distance,'forearm_mount_matrix_error':err})
assert max(x['forearm_mount_matrix_error']for x in rows)<2e-6
assert all(not any(x['shield_board_rim_to_local_hand_crossings'].values())for x in rows)
assert max(x['cuffs']['R97_Cataphract_R83_Full_Original_boots']['wrist_distance_max_m']for x in rows)<.010
assert max(x['palm_channel_to_glove_surface_m']for x in rows)<.015
result={'scene_sha256':rec['scene_sha256'],'reopened_native':True,'protected_source_signatures_retained':True,'sampled_full_3_6second_action_phases':rows,'allowed_geometry_and_visibility':list(allowed),'no_hand_coordinates_or_deform_weight_joint_action_rest_or_cloth_edits':True,'limits':'Finite25 actual saved rest phases, actual local hand/board/rim crossings and rim distances. Intentional leather support contact is not zero collision; other actions/loadouts and author verdict remain open.'}
(H/'fit_checks.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print('## R114 saved full-rest fit checks pass',len(rows),'outer cuff max',max(x['cuffs']['R97_Cataphract_R83_Full_Original_boots']['wrist_distance_max_m']for x in rows),'mount',max(x['forearm_mount_matrix_error']for x in rows),flush=True)
