"""Same four production cameras and accepted phase timing as R11."""
import hashlib, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
src=ROOT/'art/icon_bearer/review/varangian_cut_settle_r7/render.py'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='5388a1d7e6193e5824e8df0e72dccbf8d881e4a19495b018ff0570410461f51a'
sys.dont_write_bytecode=True
sys.path.insert(0,str(src.parent))
code=src.read_text()
old="\"'fps':30,'step':a.step,'clock':clock"
new="\"'fps':body['frames']['fps'],'step':a.step,'clock':clock"
assert code.count(old)==1
exec(compile(code.replace(old,new),str(__file__),'exec'),globals())
