from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('analytic_motion_package.py');code=p.read_text()
for old,new in [('Lord_R15_Analytic_Motion_Probe','Lord_R15_Smooth_Downstroke'),('analytic_motion','smooth_motion'),('subset=list(range(0,45,3))','subset=list(range(0,89,6))')]:
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(p),'exec'))
