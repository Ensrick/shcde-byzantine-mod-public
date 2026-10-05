"""Package only direct saved-scene renders of this timing trial."""
from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('analytic_motion_package.py');code=p.read_text()
for old,new in [('Lord_R15_Analytic_Motion_Probe','Lord_R15_Coordinated_Motion_Probe'),('analytic_motion','coordinated_motion')]:
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(p),'exec'))
