"""Read-only skin/sleeve and contact receipt for the isolated R26 target."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;ACTION=HERE.parent
sys.path.insert(0,str(ACTION));import validate_cycle as checks
K=json.loads((ACTION.parent/'dig_r20'/'out'/'key'/'p14_key.json').read_text())
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];W=rig.matrix_world;pb=rig.pose.bones
receipt=json.loads((HERE/'stationary_arm_push_targets.json').read_text());sl=receipt['targets'][0]['left_slide_up_shaft_m']
T=bpy.data.objects['B3_Shovel'].matrix_world
contact={}
for s in 'lr':
 G=Matrix(K['hand_rel'][s])
 if s=='l':G.translation.z-=sl
 contact[s]=checks.matrix_error(W@pb['hand_'+s].matrix,T@G)
torso=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)
shield=checks.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],rig)
mesh={}
for s in 'lr':
 arm=checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],rig,s,distal=True)
 mesh[s]={n:checks.overlap_report(arm,o)['narrow_phase'] for n,o in [('cuirass',torso),('shield',shield)]}
core={n:checks.matrix_error(pb[n].matrix_basis,Matrix(K['basis'][n])) for n in ('pelvis','spine_01','spine_02','spine_03')}
finger_names=[n for n in K['basis'] if any(n.startswith(t) for t in ('thumb_','index_','middle_','ring_','pinky_'))]
fingers=max(max(abs(pb[n].matrix_basis[r][c]-K['basis'][n][r][c]) for r in range(4) for c in range(4)) for n in finger_names)
out={'scene':'art/hoplite/actions/dig_arm_push_r26/out/stationary_arm_push_endpoint.blend','left_slide_up_shaft_m':sl,
 'complete_contact_position_m_rotation_deg_max_element':contact,'source_core_basis_errors':core,'max_finger_basis_element_error':fingers,
 'distal_mesh_pairs':mesh,'scope':'Isolated saved pose only. Native distal skin and sleeves against cuirass/back shield; proximal intentional joins excluded. No pixel or connected-motion approval.'}
(HERE/'static_endpoint_audit.json').write_text(json.dumps(out,indent=2));print('R26_STATIC_AUDIT',json.dumps(out),flush=True)
