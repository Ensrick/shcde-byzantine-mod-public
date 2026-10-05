from pathlib import Path
F=Path(__file__).resolve()
s=(F.parent/'refresh_body.py').read_text().replace("ROOT/'targets.json'","ROOT/'targets_shoulder.json'")
exec(compile(s,str(F),'exec'))
