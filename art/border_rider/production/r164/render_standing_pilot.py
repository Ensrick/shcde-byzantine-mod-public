"""One-facing complete far-right standing shot; cannot become a full release."""
import sys,json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent;source=O/'render.py';code=source.read_text()
code=code.replace("('proof' if 'proof' in args else 'batched_benchmark' if benchmark else 'raw')","'standing_pilot'")
code=code.replace("# Capture precisely the original shadow/bounds once.","facings=[3]\n# Capture precisely the original shadow/bounds once.")
code=code.replace("complete=not benchmark and 'proof' not in args","complete=False")
sys.argv=['blender','--','standing_aim_3'];exec(compile(code,str(source),'exec'),{'__file__':str(source)})
p=O/'_work/standing_pilot/standing_aim_3/frames.json';d=json.loads(p.read_bytes());d.update(scope='Complete far-right standing shot, horse facing3 only; not a complete bank',wrapper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),injected_recipe_sha256=hashlib.sha256(code.encode()).hexdigest());p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf8')
