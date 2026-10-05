"""Isolated timing/path test; fail closed on grip/joint/equipment checks."""
from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('analytic_motion_probe.py');code=p.read_text()
changes=[
 ("ROOT/'targets_forward.json'","ROOT/'targets_delayed.json'"),
 ("phase=smooth((f-8)/36)","phase=action_phase(f)"),
 ("endRelative=Vector((.02,-.26,.30))","endRelative=Vector((.02,-.36,.16))"),
 ("relative=sourceRelative.lerp(endRelative,phase)-Vector((0,0,.15*math.sin(math.pi*phase)))","relative=sourceRelative.lerp(endRelative,smooth((f-8)/36))"),
 ('Lord_R15_Analytic_Motion_Probe','Lord_R15_Coordinated_Motion_Probe'),
 ('analytic_motion_report.json','coordinated_motion_report.json'),
 ('analytic_motion_near_misses_','coordinated_motion_near_misses_')]
for old,new in changes:
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(p),'exec'))
