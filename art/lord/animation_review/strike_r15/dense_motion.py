"""Half-frame solve of the whole segment, not interpolation of valid poses.

The integer-key candidate failed between-frame grip/clearance checks. Preserve
it as negative evidence. Author a distinct denser trial with the same joint and
contact acceptance rules; quarter-frame verification and visual review remain
mandatory. The impact ends the hand descent near f35; the body then settles.
"""
from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('analytic_motion_probe.py');code=p.read_text()
changes=[
 ("ROOT/'targets_forward.json'","ROOT/'targets_early_shoulder.json'"),
 ("phase=smooth((f-8)/36)","phase=action_phase(f)"),
 ("endRelative=Vector((.02,-.26,.30))","endRelative=Vector((.02,-.36,.16))"),
 ("relative=sourceRelative.lerp(endRelative,phase)-Vector((0,0,.15*math.sin(math.pi*phase)))","relative=sourceRelative.lerp(endRelative,smooth((min(f,35)-8)/36))"),
 ('Lord_R15_Analytic_Motion_Probe','Lord_R15_Dense_Motion_Probe'),
 ('analytic_motion_report.json','dense_motion_report.json'),
 ('analytic_motion_near_misses_','dense_motion_near_misses_'),
 ('len(history)==45','len(history)==89'),
 ('scene.frame_set(f);bpy.context.view_layer.update()',"scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()"),
 ('scene.frame_set(scene.frame_end)','scene.frame_set(int(validFrames[-1]),subframe=validFrames[-1]%1)'),
 ('scene.frame_end=validFrames[-1]','scene.frame_end=int(validFrames[-1])')]
for old,new in changes:
 assert old in code,old
 code=code.replace(old,new)
old="for row in data['frames']:\n f=row['frame'];scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()"
new="""import copy
integerRows=data['frames']
data['frames']=[dict(copy.deepcopy(integerRows[int(f)]),frame=float(f)) for f in np.arange(0,44.01,.5)]
for row in data['frames']:
 f=row['frame'];scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 left=(rig.pose.bones['upperarm_l'].head-rig.pose.bones['upperarm_r'].head).normalized()
 up=(rig.pose.bones['Head'].head-rig.pose.bones['pelvis'].head).normalized();forward=left.cross(up).normalized()
 for s,c in row['arms'].items():c['body_frame']={'out':list(left if s=='l' else -left),'up':list(up),'forward':list(forward)}"""
assert code.count(old)==1;code=code.replace(old,new)
exec(compile(code,str(p),'exec'))
