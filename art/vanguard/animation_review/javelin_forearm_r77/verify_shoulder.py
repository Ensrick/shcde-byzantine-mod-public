"""Independent actual-pose shoulder roll versus transferred R76 frame 57."""
import bpy,json,sys,math,hashlib
import numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'))
import common as h
m=json.loads((HERE/'manifest.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(bpy.data.filepath)==m['sha256']
bpy.ops.wm.open_mainfile(filepath=m['rejected_source_scene']);r=bpy.data.objects[m['rig']];old=json.loads((HERE.parent/'javelin_overhand_r76/manifest.json').read_text());h.c.ac.play(r,bpy.data.actions[old['action']]);bpy.context.scene.frame_set(57);bpy.context.view_layer.update();reference_q=r.pose.bones['upperarm_r'].rotation_quaternion.copy()
assert sha(m['rejected_source_scene'])==m['rejected_source_sha256'];bpy.ops.wm.open_mainfile(filepath=m['scene']);rig=bpy.data.objects[m['rig']];scene=bpy.context.scene;h.c.ac.play(rig,bpy.data.actions[m['action']]);rows=[]
for f in range(18,58):
 scene.frame_set(f);bpy.context.view_layer.update();p=rig.pose.bones['upperarm_r'];actual=p.matrix.to_3x3().normalized();q=p.rotation_quaternion.copy();p.rotation_quaternion=reference_q;bpy.context.view_layer.update();ref=p.matrix.to_3x3().normalized().copy();p.rotation_quaternion=q;bpy.context.view_layer.update()
 y0,z0=ref.col[1],ref.col[2];y,z=actual.col[1],actual.col[2];transported=y0.rotation_difference(y)@z0
 axial=math.degrees(math.atan2(transported.cross(z).dot(y),transported.dot(z)));full=math.degrees(ref.to_quaternion().rotation_difference(actual.to_quaternion()).angle)
 height=(rig.matrix_world@rig.pose.bones['hand_r'].head).z-(rig.matrix_world@rig.pose.bones['lowerarm_r'].head).z
 assert abs(axial)<=15.01 and full<=30.01 and height>=.0249,(f,axial,full,height)
 rows.append({'frame':f,'actual_shoulder_axial_delta_deg':axial,'actual_full_upperarm_delta_deg':full,'actual_wrist_above_elbow_m':height})
(HERE/'shoulder_verification.json').write_text(json.dumps({'scene_sha256':m['sha256'],'reference_scene_sha256':m['rejected_source_sha256'],'reference_frame':57,'samples':40,'rows':rows,'scope':'Actual saved pose matrices compared to transferred limited author pose guide; not clinical or artistic certification'},indent=2))
print('## R77 measured shoulder axial max',max(abs(r['actual_shoulder_axial_delta_deg']) for r in rows),'loaded-pose elbow below wrist',min(r['actual_wrist_above_elbow_m'] for r in rows),flush=True)
