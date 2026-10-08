"""Render the checked native R64 action without repeating the expensive checks."""
from pathlib import Path
import sys,json,hashlib,textwrap
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
import melee
report=json.loads((H/'checks.json').read_text(encoding='utf-8'))
assert len(report['checks'])==72 and len(report['unchanged_source_samples'])==59
assert all(not r['native_arm_guard_failures'] and not r['sabre_surface_intersections'] for r in report['checks'])
code=(H/'melee.py').read_text(encoding='utf-8')
marker="    cfg=json.loads((x['R']/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf-8'))"
assert code.count(marker)==1
tail=code[code.index(marker):code.index("\nif __name__=='__main__'")]
scope=dict(melee.__dict__);scope['mode']='review'
exec(compile(textwrap.dedent(tail),str(H/'melee.py'),'exec'),scope)
receipt=dict(recipe_sha256=hashlib.sha256((H/'melee.py').read_bytes()).hexdigest(),
    checked_report_sha256=hashlib.sha256((H/'checks.json').read_bytes()).hexdigest(),
    frames=36,fps=20,period_seconds=1.8,views=['right','front_right'],
    native_render=True,author_review='pending',installed=False)
(H/'render_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
