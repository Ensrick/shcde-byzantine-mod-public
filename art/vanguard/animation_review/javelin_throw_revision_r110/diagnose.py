"""Freeze the failed full-action source and measure the requested corrections."""
import bpy,json,sys,hashlib,math
from pathlib import Path
from types import SimpleNamespace
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'))
import common as h
m=json.loads((HERE.parent/'javelin_throw_grip_r109/manifest.json').read_text())
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256']
rig=bpy.data.objects[m['rig']];scene=bpy.context.scene;h.c.ac.play(rig,bpy.data.actions[m['action']]);ctx=SimpleNamespace(rig=rig,scene=scene)
rows=[]
for f in (1,10,18,22,30,38,45,49,54,57,58,60,65,72,80,90,98,110,121):
 scene.frame_set(f);bpy.context.view_layer.update();p=rig.pose.bones;t=h.b2.torso_frame(ctx);out=-t['lat'];row={'frame':f,'arm':h.metrics(ctx)}
 row['feet']={s:list(rig.matrix_world@p['foot_'+s].head) for s in 'lr'}
 row['lateral_stance_m']=float((p['foot_l'].head-p['foot_r'].head).dot(t['lat']))
 row['elbow_outside_shoulder_m']=float((p['lowerarm_r'].head-p['upperarm_r'].head).dot(out))
 row['palm']=list((rig.matrix_world@p['hand_r'].matrix).translation)
 rows.append(row)
result={'source_sha256':m['sha256'],'source_commit':'9049ff89','release_frame':58,'lowering_end':98,'lowering_seconds':1.0,'rows':rows,'scope':'Actual display-rig points; stance and elbow geometry proxies are not universal anatomy or visual approval.'}
(HERE/'baseline.json').write_text(json.dumps(result,indent=2)+'\n')
for r in rows:print('## phase',r['frame'],'feet',round(r['lateral_stance_m'],3),'elbow',round(r['elbow_outside_shoulder_m'],3),'wrist',round(r['arm']['wrist_deg'],1),'hinge',round(r['arm']['hinge_error_deg'],1),'palmZ',round(r['palm'][2],3),flush=True)
