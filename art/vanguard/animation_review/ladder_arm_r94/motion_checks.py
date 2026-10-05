"""Original-curve fidelity and dense saved source-relative left-arm audit."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE/'manifest.json').read_text());assert h.sha(bpy.data.filepath)==m['sha256'];rig=bpy.data.objects[m['rig']];ps=rig.pose.bones;scene=bpy.context.scene
source=bpy.data.actions[m['source_action']];candidate=bpy.data.actions[m['action']];edited={f'pose.bones["{n}"].rotation_quaternion' for n in ('upperarm_l','lowerarm_l','hand_l')}
def curves(a):
 return {(fc.data_path,fc.array_index):dict(extrapolation=fc.extrapolation,mute=fc.mute,keys=[dict(co=list(k.co),left=list(k.handle_left),right=list(k.handle_right),left_type=k.handle_left_type,right_type=k.handle_right_type,interpolation=k.interpolation,easing=k.easing) for k in fc.keyframe_points]) for fc in h.c.ac.channelbag(a).fcurves if fc.data_path not in edited}
old=curves(source);new=curves(candidate);assert old and old==new,('Protected F-curves changed',len(old),len(new))
frames=[1+.375*i for i in range(769)];base=[];h.c.ac.play(rig,source)
for f in frames:
 scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();up=(ps['spine_03'].matrix@ps['spine_03'].bone.matrix_local.inverted()).to_quaternion()@Vector((0,0,1))
 base.append(dict(locals={n:p.matrix_basis.copy() for n,p in ps.items()},hand=ps['hand_l'].matrix.copy(),elbow=ps['lowerarm_l'].head.copy(),up=up))
h.c.ac.play(rig,candidate);rows=[];maxlocal=0;maxgrip=0;maxorient=0
for f,b in zip(frames,base):
 scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 err=max(abs(x-y) for n,p in ps.items() if n not in ('upperarm_l','lowerarm_l','hand_l') for ra,rb in zip(p.matrix_basis,b['locals'][n]) for x,y in zip(ra,rb));maxlocal=max(maxlocal,err)
 grip=(ps['hand_l'].head-(b['hand'].translation-b['up']*.08)).length;maxgrip=max(maxgrip,grip)
 q=ps['hand_l'].matrix.to_quaternion().rotation_difference(b['hand'].to_quaternion());orient=min(math.degrees(q.angle),360-math.degrees(q.angle));maxorient=max(maxorient,orient)
 drop=(b['elbow']-ps['lowerarm_l'].head).dot(b['up']);rows.append(dict(frame=f,elbow_lowering_m=drop,grip_target_error_m=grip,hand_orientation_error_deg=orient,protected_local_error=err))
report=dict(sha256=m['sha256'],protected_fcurve_count=len(old),protected_fcurves_exact=True,samples=len(rows),maximum_protected_local_error=maxlocal,maximum_grip_target_error_m=maxgrip,maximum_hand_orientation_error_deg=maxorient,elbow_lowering_range_m=[min(r['elbow_lowering_m'] for r in rows),max(r['elbow_lowering_m'] for r in rows)],rows=rows,scope='All unedited source F-curves exact; source-relative saved motion checked every 6.25ms, including between fitted keys. Left shoulder/elbow/hand rotations only; 8cm lower grip, original hand orientation/finger locals retained. No anatomical certificate or exact guide-rung grasp claim.')
(HERE/'motion_checks.json').write_text(json.dumps(report,indent=2)+'\n')
assert maxlocal<3e-5 and maxgrip<.002 and maxorient<.3,(maxlocal,maxgrip,maxorient)
assert min(r['elbow_lowering_m'] for r in rows)>.05
print('## R94 exact protected curves',len(old),'dense samples',len(rows),'max grip error',maxgrip,'orientation',maxorient,flush=True)
