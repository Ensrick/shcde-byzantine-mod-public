"""Compare the protected current shield fit with the approved fall, before edits."""
import bpy,json,sys,hashlib,importlib.util,math
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/axe_weighted_death_r1';S=R/'art/varangian/review/axe_combat_idle_r1/candidate_a.blend';D=R/'art/varangian/review/sword_melee_cloak_join_r1/r10/Varangian_Sword_Melee_Joined_Cloak_R10.blend'
sys.path.insert(0,str(R/'art/varangian/review_tools/axe_overhead_r1'));from geometry import surface
def mat(m):return [list(r) for r in m]
def err(a,b):return max(abs(v-w) for ar,br in zip(a,b) for v,w in zip(ar,br))
inv=json.loads((O/'inventory.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];mount=(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix).inverted()@shield.matrix_world;hands={b.name:mat(b.matrix_basis) for b in rig.pose.bones if b.name.startswith(('hand_','index_','middle_','ring_','pinky_','thumb_'))};hardware=[o.name for o in sc.objects if o.name.startswith('Left shield |')];armco=[list(v.co) for v in bpy.data.objects['Male_Peasant_Arms'].data.vertices]
bpy.ops.wm.open_mainfile(filepath=str(D),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];shield.animation_data_clear();shield.parent=None
source_armco=[list(v.co) for v in bpy.data.objects['Male_Peasant_Arms'].data.vertices];arm_error=max(abs(a-b) for u,v in zip(armco,source_armco) for a,b in zip(u,v));rows=[]
for f in range(163):
 sc.frame_set(f);bpy.context.view_layer.update();original=rig.pose.bones['hand_l'].matrix_basis.copy()
 for n,m in hands.items():
  if n.endswith('_l'):rig.pose.bones[n].matrix_basis=Matrix(m)
 shield.matrix_world=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix@mount;bpy.context.view_layer.update();v,t,w=surface(shield.name);tree=BVHTree.FromPolygons(v,t,all_triangles=True);contacts={}
 for n in ['Varangian_Armour_Torso','Varangian_Armour_BG','CC0_Head_Only','Varangian_Helmet_Steel']:
  bv,bt,bw=surface(n);pairs=tree.overlap(BVHTree.FromPolygons(bv,bt,all_triangles=True)) if bt else [];contacts[n]=len(pairs)
 rows.append({'frame':f,'shield_min_z':min(p.z for p in v),'body_pairs':contacts,'normal_hand_basis_max_error':err(rig.pose.bones['hand_l'].matrix_basis,Matrix(hands['hand_l']))})
 if f%30==0:print('SHIELD_FALL_PROBE',f,rows[-1],flush=True)
(O/'shield_fit_probe.json').write_text(json.dumps({'current_arm_bind_vertex_error':arm_error,'normal_local_hands':hands,'current_shield_forearm_mount':mat(mount),'current_hardware':hardware,'source_rig_pose_except_hand_unchanged':True,'samples':rows,'scope':'Rigid current forearm mount on approved body motion. Diagnostic only; no current/approved source scene is saved or overwritten.'},indent=2));print('FALL_MOUNT_PROBE_READY',min(r['shield_min_z'] for r in rows),arm_error)
