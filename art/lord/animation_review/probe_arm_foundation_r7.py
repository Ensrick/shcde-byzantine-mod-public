"""Read-only calibration, independently compare source and rejected layout."""
from pathlib import Path
p=Path(__file__).with_name('tilted_guard_r5.py')
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
OUT=ART/'lord/animation_review/arm_foundation_r7';OUT.mkdir(exist_ok=True)
def axes_info():
 S=rig.pose.bones['upperarm_l'].head;E=rig.pose.bones['lowerarm_l'].head;W=rig.pose.bones['hand_l'].head
 U=(E-S).normalized();F=(W-E).normalized();H=U.cross(F).normalized()
 return {'S':list(S),'E':list(E),'W':list(W),'U':list(U),'F':list(F),'H':list(H),
  'elbow_down_m':S.z-E.z,'elbow_outside_m':E.x-S.x,'upperarm_angle_from_down_deg':math.degrees(U.angle(Vector((0,0,-1)))),
  'signed_flex_deg':math.degrees(math.atan2(H.dot(U.cross(F)),U.dot(F))),
  'pose_matrices':{n:[list(row) for row in rig.pose.bones[n].matrix] for n in ['upperarm_l','lowerarm_l','hand_l']}}
report={'R5':axes_info()}
rig.animation_data.action=None
for n in ['upperarm_l','lowerarm_l','hand_l']:rig.pose.bones[n].matrix_basis=Matrix(BASE['protected']['joints'][n])
bpy.context.view_layer.update();report['preserved_Apose']=axes_info();cal=calibrate('l')
report['glove_axes']={k:list(cal[k]) for k in ['palm','D','W']}
path=ART/'lord/animation_review/guard_r6_left_overhand/Lord_Guard_R6_Left_Overhand.blend'
bpy.ops.wm.open_mainfile(filepath=str(path));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];report['rejected_R6']=axes_info()
(OUT/'baseline_diagnostic.json').write_text(json.dumps(report,indent=2))
print('## R7 source and rejected anatomy',json.dumps(report),flush=True)
