"""Scoped adaptation of inspected E preservation recipe; no old helper overwritten."""
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3]
s=(R/'art/varangian/review_tools/sword_weighted_sword_idle_r5/check_b_reproduction.py').read_text()
replacements=[("O=R/'art/varangian/review/sword_weighted_sword_idle_r5'","O=R/'art/varangian/review/sword_alert_idle_r1'"),("n in ['clavicle_l','upperarm_l','lowerarm_l','hand_l','hand_r']","n in ['hand_l','hand_r','root','pelvis'] or n.startswith(('thigh','calf','foot','ball','VG_ANAT'))"),('range(169)','range(181)'),("source_preservation_b_reproduced.json","source_preservation_a.json"),("manifest_b_reproduced.json","manifest_a.json"),("Original wrists/digits/left arm channels changed","Original wrists/digits/root/pelvis/legs channels changed"),("'frames':[0,84]","'frames':[0,90]"),("'native_unique_frames':84,'sampled_poses':169","'native_unique_frames':90,'sampled_poses':181"),('geometry at169 half-frame','geometry at181 half-frame')]
for old,new in replacements:
 assert s.count(old)==1,(old,s.count(old));s=s.replace(old,new)
# Both arms require actual elbow flex and low elbow heights, plus guard palm elevation.
old="elbow=rig.matrix_world@rig.pose.bones['lowerarm_r'].head;wrist=rig.matrix_world@rig.pose.bones['hand_r'].head;shoulder=rig.matrix_world@rig.pose.bones['upperarm_r'].head;flex=math.degrees((elbow-shoulder).angle(wrist-elbow));demand(5<flex<130,'Elbow geometric flex outside5..130deg')"
assert s.count(old)==1
new="""arm_metrics={}
 for side in 'lr':
  elbow=rig.matrix_world@rig.pose.bones['lowerarm_'+side].head;wrist=rig.matrix_world@rig.pose.bones['hand_'+side].head;shoulder=rig.matrix_world@rig.pose.bones['upperarm_'+side].head;flex=math.degrees((elbow-shoulder).angle(wrist-elbow));arm_metrics[side]={'flex_deg':flex,'elbow_above_shoulder_m':elbow.z-shoulder.z,'wrist_z':wrist.z};demand(5<flex<130,'Elbow geometric flex outside5..130deg '+side);demand(elbow.z<shoulder.z,'Elbow above shoulder '+side)
 elbow=rig.matrix_world@rig.pose.bones['lowerarm_r'].head;wrist=rig.matrix_world@rig.pose.bones['hand_r'].head;flex=arm_metrics['r']['flex_deg']
 demand(arm_metrics['r']['wrist_z']>1.05,'Sword wrist below readied guard');demand(arm_metrics['l']['wrist_z']>1.0,'Shield wrist below readied guard')"""
s=s.replace(old,new).replace("'elbow_geometric_flex_deg':flex","'elbow_geometric_flex_deg':flex,'both_arms':arm_metrics")
# Source-calibrated elbow planes supplement flex; no new rest/mode or loosened bound.
anchor="targets=['Varangian_Armour_BG'"
assert s.count(anchor)==1
extra="""hinges={}
for side in 'lr':
 s0,e0,w0=[rig.matrix_world@rig.pose.bones[n+'_'+side].head for n in ['upperarm','lowerarm','hand']];u0=(rig.matrix_world@rig.pose.bones['upperarm_'+side].matrix).to_3x3();hinges[side]=u0.inverted()@((e0-s0).cross(w0-e0).normalized())

"""
s=s.replace(anchor,extra+anchor)
anchor="arm_metrics[side]={'flex_deg':flex"
replacement="""u=(rig.matrix_world@rig.pose.bones['upperarm_'+side].matrix).to_3x3();hn=(elbow-shoulder).cross(wrist-elbow).normalized();hinge=math.degrees(hn.angle((u@hinges[side]).normalized()));demand(hinge<1,'Source calibrated elbow plane changed '+side);arm_metrics[side]={'hinge_error_deg':hinge,'flex_deg':flex"""
assert s.count(anchor)==1;s=s.replace(anchor,replacement)
anchor="surf={n:surface(bpy.data.objects[n]) for n in targets+['Male_Peasant_Arms',board.name,weapon.name]+hardware}"
replacement="decor=[o.name for o in board.children_recursive if o.type=='MESH' and not o.hide_render and o.name not in hardware];surf={n:surface(bpy.data.objects[n]) for n in targets+['Male_Peasant_Arms',board.name,weapon.name]+hardware+decor}"
assert s.count(anchor)==1;s=s.replace(anchor,replacement)
anchor="return record,surf"
replacement="""record['weapon_shield']={n:len(trees[weapon.name].overlap(trees[n])) for n in [board.name]+decor}
 record['shield_decoration']={n:{t:len(trees[n].overlap(trees[t])) for t in targets+['Male_Peasant_Arms']} for n in decor}
 record['forearm_body']={}
 for side in 'lr':
  lowergroups={g.index for g in arms.vertex_groups if g.name=='lowerarm_'+side};ids={i for i,weights in enumerate(w) if sum(weights.get(g,0) for g in lowergroups)>.75};tris=[tri for tri in t if all(i in ids for i in tri)];assert len(tris)>100,(side,len(tris));tree=BVHTree.FromPolygons(v,tris,all_triangles=True);record['forearm_body'][side]={n:len(tree.overlap(trees[n])) for n in ['Varangian_Armour_Torso','Walk R2 cloak | Shoulder wrap','Walk R2 cloak | Back mantle']}
 return record,surf"""
assert s.count(anchor)==1;s=s.replace(anchor,replacement)
(H/'check_a.py').write_text(s)
