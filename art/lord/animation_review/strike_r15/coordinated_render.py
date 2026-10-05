"""Render the complete saved timing trial, never refit during review."""
from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('analytic_motion_render.py');code=p.read_text()
for old,new in [('analytic_motion_report.json','coordinated_motion_report.json'),('analytic_motion','coordinated_motion')]:
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(p),'exec'))
