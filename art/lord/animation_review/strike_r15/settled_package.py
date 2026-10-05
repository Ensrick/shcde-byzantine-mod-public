from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('analytic_motion_package.py');code=p.read_text()
for old,new in [('Lord_R15_Analytic_Motion_Probe','Lord_R15_Shoulder_Led_Downstroke'),('analytic_motion','settled_motion')]:
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(p),'exec'))
