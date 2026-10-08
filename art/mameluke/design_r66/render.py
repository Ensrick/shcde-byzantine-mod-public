"""Render the complete checked native action without repeating its audit."""
from pathlib import Path
import sys,json,hashlib
H=Path(__file__).resolve().parent
report=json.loads((H/'checks.json').read_text(encoding='utf-8'))
assert not report['failed_samples'] and len(report['checks'])==201
assert report['recipe_sha256']==hashlib.sha256((H/'melee.py').read_bytes()).hexdigest()
sys.path.insert(0,str(H));import melee as m
m.render('review')
(H/'render_receipt.json').write_text(json.dumps(dict(recipe_sha256=report['recipe_sha256'],
    native_views=m.ns['OPT'].get('views','right+front_right+arm').split('+'),frames_per_view=50,period_seconds=2.5,
    original_source_inputs_verified=True,author_review='pending',installed=False),indent=2),encoding='utf-8')
print('## R66 complete native render finished',flush=True)
