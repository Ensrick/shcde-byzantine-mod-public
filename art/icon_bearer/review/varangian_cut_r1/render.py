"""Read-only multi-angle render through the approved Icon production appearance."""
import hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
src=ROOT/'art/icon_bearer/review/victory_r8/render_victory.py'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='95de9f0844afd2db5cf85c5ac9994b5d4fa38cb8eeb5b6e383a7548b522a4700'
code=src.read_text(encoding='utf-8')
assert code.count('sc.cycles.samples=12')==1
code=code.replace('sc.cycles.samples=12','sc.cycles.samples=8')
code=code.replace('## victory rendered','## cut rendered').replace('Cycles OptiX12 samples','Cycles OptiX8 samples')
exec(compile(code,str(__file__),'exec'),globals())
