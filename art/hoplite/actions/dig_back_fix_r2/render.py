"""Reuse inspected atlas review renderer in this independent R2 folder."""
from pathlib import Path
import sys
source=Path(__file__).resolve().parent.parent/'dig_back_fix_r1/render.py'
code=source.read_text()
code=code.replace("'b4_dig/dig.json' if variant=='before' else 'dig_back_fix_r1/dig.json'", "'dig_back_fix_r1/dig.json' if variant=='before' else 'dig_back_fix_r2/dig.json'")
code=code.replace("'Hoplite_B4_Dig_Phases' if variant=='before' else 'SharedHuman_Dig_R1_Phases'", "'SharedHuman_Dig_R1_Phases' if variant=='before' else 'SharedHuman_Dig_R2_Phases'")
code=code.replace("act=bpy.data.actions.new('SharedHuman_Dig_R1_Phases')", "act=bpy.data.actions.new('SharedHuman_Dig_R2_Phases')")
code=code.replace('hoplite_dig_back_fix_r1.blend','hoplite_dig_back_fix_r2.blend')
if '--probe' in sys.argv:
 code=code.replace("for phase,pose in poses.items():", "for phase,pose in [(8,poses[8])]:")
 code=code[:code.index('# Save a full independently playable phase bank')]
exec(compile(code,str(source),'exec'))
