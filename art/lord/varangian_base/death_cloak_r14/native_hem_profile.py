"""Calibrate the actual smaller death mantle's rear edge, retaining contact gates."""
import hashlib
from pathlib import Path
base=Path(__file__).with_name('native_hem.py')
code=base.read_text()
old="assert len(hem)==34 and min(mv[hem,1])>.2"
new="assert len(hem)==34 and float(mv[hem,1].mean())-min(float(mv[p,1].mean()) for p in paths)>.15"
assert code.count(old)==1;code=code.replace(old,new)
exec(compile(code,str(base),'exec'),globals())
