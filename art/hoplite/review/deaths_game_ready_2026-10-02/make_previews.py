"""Decode the delivered death sprites with the established native-timing preview tool."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent;HOP=HERE.parents[1]
source=HOP/'review/death_installed_2026-10-02/make_previews.py'
code=source.read_text()
if '--candidate' in sys.argv:
 start=code.index('TRACK=');end=code.index('\ndef sha',start)
 code=code[:start]+"TRACK=HOP/'deaths_game_ready_r1/out/staged/units/Hoplite/variants/plain_clean/body_pikeman'"+code[end:]
code=code.replace("actions=[('forward','Forward fall',986),('back','Backward fall',602),('arrow','Arrow death',794)]",
 "actions=[('forward','Approved R4 knees-first melee death',986),('arrow','Approved R2 ranged death',794)]")
code=code.replace('FH*3','FH*2').replace('assert len(checks)==144','assert len(checks)==96')
code=code.replace('Three approved death motions: forward fall, backward fall and backward fall with arrow.',
 'Two selected death motions: R4 knees-first melee and R2 arrow death, with blood beneath both settled corpses.')
code=code.replace('All 144 crops/slots','All 96 crops/slots')
exec(compile(code,str(source),'exec'),globals())
