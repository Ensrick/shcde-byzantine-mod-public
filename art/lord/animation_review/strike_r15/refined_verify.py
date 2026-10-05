from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('smooth_verify.py');code=p.read_text()
assert 'smooth_motion' in code;code=code.replace('smooth_motion','refined_motion')
exec(compile(code,str(p),'exec'))
