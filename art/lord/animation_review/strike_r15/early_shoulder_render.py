from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('analytic_motion_render.py');code=p.read_text()
assert 'analytic_motion' in code
code=code.replace('analytic_motion','early_shoulder_motion')
exec(compile(code,str(p),'exec'))
