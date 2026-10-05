from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('smooth_package.py');code=p.read_text()
code=code.replace('smooth_motion','refined_motion').replace('Lord_R15_Smooth_Downstroke','Lord_R15_Refined_Downstroke')
exec(compile(code,str(p),'exec'))
