from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('analytic_motion_render.py');code=p.read_text()
assert 'analytic_motion' in code;code=code.replace('analytic_motion','smooth_motion')
code=code.replace("exec(compile(code,str(p),'exec'))","code=code.replace('timesteps=list(range(45))','timesteps=list(range(89))').replace('timesteps=[0,12,20,28,36,44]','timesteps=[0,24,40,56,72,88]');exec(compile(code,str(p),'exec'))")
exec(compile(code,str(p),'exec'))
