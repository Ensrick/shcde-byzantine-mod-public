"""Matched R2/R3 full production-material review, including front arm view."""
from pathlib import Path
import sys
source=Path(__file__).resolve().parent.parent/'dig_back_fix_r1/render.py'
code=source.read_text()
code=code.replace("'b4_dig/dig.json' if variant=='before' else 'dig_back_fix_r1/dig.json'", "'dig_back_fix_r2/dig.json' if variant=='before' else 'dig_grip_r3/dig.json'")
code=code.replace("'Hoplite_B4_Dig_Phases' if variant=='before' else 'SharedHuman_Dig_R1_Phases'", "'SharedHuman_Dig_R2_Phases' if variant=='before' else 'SharedHuman_Dig_R3_Phases'")
code=code.replace("act=bpy.data.actions.new('SharedHuman_Dig_R1_Phases')", "act=bpy.data.actions.new('SharedHuman_Dig_R3_Phases')")
code=code.replace('hoplite_dig_back_fix_r1.blend','hoplite_dig_grip_r3.blend')
code=code.replace('cam.data.ortho_scale=3.10','cam.data.ortho_scale=3.45').replace("'ortho_scale':3.10","'ortho_scale':3.45")
code=code.replace("'rear':(7,Vector((0,-5,.8)))", "'rear':(7,Vector((0,-5,.8))), 'front':(3,Vector((0,-5,.5)))")
if '--probe' in sys.argv:
 code=code.replace("for phase,pose in poses.items():", "for phase,pose in [(p,poses[p]) for p in (6,12)]:")
 code=code.replace("'side':(1,Vector((0,-5,0)))", "'side':(1,Vector((0,-5,0)))")
 code=code[:code.index('# Save a full independently playable phase bank')]
exec(compile(code,str(source),'exec'))
