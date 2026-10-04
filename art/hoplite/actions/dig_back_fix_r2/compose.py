"""Independent R2 review clips using the inspected tint/timing/pixel composer."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'dig_back_fix_r1/compose.py'
code=source.read_text().replace('dig_back_fix_r1_2026-10-03','dig_back_fix_r2_2026-10-03').replace('hoplite_dig_back_fix_r1.blend','hoplite_dig_back_fix_r2.blend')
code=code.replace('_r1.gif','_r2.gif').replace('dig R1 | forward knee + shield fixed to torso','dig R2 | shield brought against the back').replace('fill R1','fill R2').replace('dig R1','dig R2').replace('Installed source','Rejected floating mount').replace('Correction','Closer back mount')
exec(compile(code,str(source),'exec'))
