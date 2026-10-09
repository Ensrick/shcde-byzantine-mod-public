"""Single-variable collision correction: add the unchanged mace to the solve."""
import hashlib
from pathlib import Path
base=Path(__file__).with_name('native_death.py')
assert hashlib.sha256(base.read_bytes()).hexdigest()=='527a09cf10bf99250bcf729162a727e4b378d58cbe05a7c5a62c0ecda1268f68'
code=base.read_text()
old='CLOTH_CLOCK_SCALE=2'
new='code=code.replace("collider_names=[", "collider_names=[\\\'Lord_Mace\\\',",1)\n'+old
assert code.count(old)==1
code=code.replace(old,new)
exec(compile(code,str(base),'exec'),globals())
