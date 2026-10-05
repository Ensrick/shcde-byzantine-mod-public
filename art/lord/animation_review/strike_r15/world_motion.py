"""Let the body move beneath a world-space two-hand impact trajectory.

The earlier chest-relative goal rotated with the body, leaving essentially the
same arm problem underneath its visible torso motion. Here the swing plane
comes from the actual held haft and vertical; the body follows the inspected
prior independently. Native limbs, fists and all clearance checks stay intact.
"""
from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('dense_motion.py');code=p.read_text()
code=code.replace('Lord_R15_Dense_Motion_Probe','Lord_R15_World_Target_Downstroke')
code=code.replace('dense_motion_report.json','world_motion_report.json').replace('dense_motion_near_misses_','world_motion_near_misses_')
needle="exec(compile(code,str(p),'exec'))"
assert code.count(needle)==1
extra="""
worldChanges=[
 (\"sourceAxis=Vector(data['frames'][0]['arms']['l']['body_frame']['out']).normalized()\",\"sourceAxis=sourceW.col[2].to_3d().cross(Vector((0,0,1))).normalized()\"),
 ('q=bodyDelta@Quaternion(sourceAxis,math.radians(160*phase))','q=Quaternion(sourceAxis,math.radians(192*phase))'),
 ('pivot=anchor+bodyDelta@relative',\"pivot=sourcePalms['l'].lerp(Vector((.04,-.32,1.17)),smooth((f-8)/26))\"),
 ('dense_checkpoint_report.json','world_checkpoint_report.json')]
for old,new in worldChanges:
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(p),'exec'))
"""
code=code.replace(needle,extra)
exec(compile(code,str(p),'exec'))
