"""Full native-loop tinted review with pixel/timing verification."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'dig_back_fix_r1/compose.py'
code=source.read_text().replace('dig_back_fix_r1_2026-10-03','dig_wrist_r4_2026-10-03').replace('hoplite_dig_back_fix_r1.blend','hoplite_dig_wrist_r4.blend')
code=code.replace('_r1.gif','_r4.gif').replace('dig R1 | forward knee + shield fixed to torso','dig R4 | right wrist/forearm correction').replace('fill R1','fill R4').replace('dig R1','dig R4').replace('Installed source','Previous wrist').replace('Correction','Corrected wrist')
code=code.replace('knee_shield_before_after.png','wrist_before_after.png')
code=code.replace("for view in ('game','side','rear'):","movie('hoplite_dig_front_r4.gif',[('candidate','front','Front grip')],list(range(1,16)),'Hoplite dig R4 | full arm and grip view')\nfor view in ('game','side','rear','front'):")
exec(compile(code,str(source),'exec'))
