"""Separate 25-degree shoulder-girdle protraction audition; original preserved.

The failed fixed-girdle reach path cannot clear its metal bracers at midstroke.
Move the shoulder girdle forward with the trunk instead of bending wrists more.
Entry, native limb segments, source fists, geometry and materials are retained.
This is an artist movement trial, not a medically calibrated scapular limit.
"""
from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('shoulder_body.py');code=p.read_text()
replacements=[('math.radians(12*t*sign)','math.radians(25*t*sign)'),('angle)<15.0','angle)<27.0'),('Lord_R15_Shoulder_Girdle_Body','Lord_R15_Reach_Shoulder_Girdle_Body'),('Lord_R15_Shoulder_Body.blend','Lord_R15_Reach_Shoulder_Body.blend'),('targets_shoulder.json','targets_reach.json'),('12 degree symmetric protraction','25 degree symmetric protraction')]
for old,new in replacements:
 assert code.count(old)==1,(old,code.count(old));code=code.replace(old,new)
exec(compile(code,str(p),'exec'))
