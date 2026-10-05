from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('analytic_motion_verify.py');code=p.read_text()
for old,new in [('analytic_motion_report.json','settled_motion_report.json'),('targets_forward.json','targets_early_shoulder.json'),('analytic_motion_verification.json','settled_motion_verification.json')]:
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(p),'exec'))
