"""Small left-collar cut allowance, set before physics and kept in chest space."""
import hashlib
from pathlib import Path
base=Path(__file__).with_name('native_chest_margin.py')
code=base.read_text()
old="exec(compile(code,str(base),'exec'),globals())"
insertion='''
# The first left pins intersect the existing shoulder-wrap edge in the source
# turn. Give the new cape cut35mm lateral allowance, tapered across6 columns
# and4 rows before generating its fixed flat rest and chest-bound targets.
marker="mantle_bind=bool(globals().get('MANTLE_SURFACE_BIND',False));surface_bindings={}"
assert code.count(marker)==1
allowance="for row in range(4):\\n for col in range(6):grid[row,col,0]-=.035*(1-row/4)*(1-col/6)\\n"
# Insert into native_death's already assembled frozen recipe, before its exec.
inject="code=code.replace("+repr(marker)+", "+repr(allowance)+"+"+repr(marker)+",1)\\n"
token="exec(compile(code,str(recipe),'exec'),globals())"
assert code.count(token)==1
code=code.replace(token,inject+token)
'''
assert code.count(old)==1;code=code.replace(old,insertion+'\n'+old)
exec(compile(code,str(base),'exec'),globals())
report.update(left_collar_cut_allowance_m=.035,left_collar_columns=6,left_collar_rows=4)
(OUT/'report.json').write_text(json.dumps(report,indent=2))
