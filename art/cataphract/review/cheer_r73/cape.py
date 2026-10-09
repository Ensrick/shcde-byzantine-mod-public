"""Fresh action-bound soft cape solve; original R58 solver remains untouched."""
from pathlib import Path
import hashlib
H=Path(__file__).resolve().parent;R=H.parents[3]
source=R/'art/cataphract/review/soft_melee_cape_r58/solve.py'
code=source.read_text(encoding='utf-8')
old="OUT = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_melee_cape_r58')"
assert code.count(old)==1;code=code.replace(old,'OUT = R73_OUT')
assert code.count("INPUT = OUT.parent / 'mace_swing_r55'")==1
code=code.replace("INPUT = OUT.parent / 'mace_swing_r55'",'INPUT = OUT')
exec(compile(code,str(source),'exec'),{'__file__':str(source),'__name__':'__main__','R73_OUT':H/'_work'})
