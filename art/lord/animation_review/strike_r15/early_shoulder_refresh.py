from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('refresh_body.py')
code=p.read_text().replace("ROOT/'targets.json'","ROOT/'targets_early_shoulder.json'")
exec(compile(code,str(p),'exec'))
