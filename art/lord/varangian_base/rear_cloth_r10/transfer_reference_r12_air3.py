"""Scoped native air damping1->3 on reference recipe, three warmup swings."""
from pathlib import Path
base=Path(__file__).with_name('transfer_reference_r12.py');code=base.read_text()
needle="code=code.replace('OUT.mkdir(parents=True);',";assert code.count(needle)==1
insert="code=code.replace(\"CYCLIC='Walk' in SOURCE.stem\", \"CYCLIC=True\")\nassert code.count('s.air_damping=1;')==1\ncode=code.replace('s.air_damping=1;', 's.air_damping=3;')\n"
code=code.replace(needle,insert+needle)
exec(compile(code,str(base),'exec'),globals())
