"""Repeat three warmup swings natively before the original final body action.

No pose/key/cloth-output filtering or endpoint blending. The final full action
retains the original source curves; earlier warmup cycles use their samples.
"""
from pathlib import Path
base=Path(__file__).with_name('transfer_reference_r12.py')
code=base.read_text()
needle="code=code.replace('OUT.mkdir(parents=True);',"
assert code.count(needle)==1
code=code.replace(needle,"code=code.replace(\"CYCLIC='Walk' in SOURCE.stem\", \"CYCLIC=True\")\n"+needle)
exec(compile(code,str(base),'exec'),globals())
