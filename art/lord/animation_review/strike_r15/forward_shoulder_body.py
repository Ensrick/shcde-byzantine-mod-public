"""Separate stronger protraction test; preserve the original12/25-degree trials."""
from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('shoulder_body.py');code=p.read_text()
for old,new in [('math.radians(12*t*sign)','math.radians(35*t*sign)'),('angle)<15.0','angle)<37.0'),('Lord_R15_Shoulder_Girdle_Body','Lord_R15_Forward_Shoulder_Girdle_Body'),('Lord_R15_Shoulder_Body.blend','Lord_R15_Forward_Shoulder_Body.blend'),('targets_shoulder.json','targets_forward.json'),('12 degree symmetric protraction','35 degree symmetric protraction')]:
 assert code.count(old)==1,(old,code.count(old));code=code.replace(old,new)
exec(compile(code,str(p),'exec'))
