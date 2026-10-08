from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT));import melee as m
r=json.loads((m.H/'checks.json').read_text(encoding='utf-8'));assert not r['failed_samples'] and len(r['checks'])==201
assert r['recipe_sha256']==m.sha(ROOT/'melee.py')
m.render('review')
(m.H/'render_receipt.json').write_text(json.dumps(dict(stroke=m.STROKE,views=m.ns['OPT'].get('views','right+front_right+arm').split('+'),frames_per_view=50,period_seconds=2.5,author_review='pending',installed=False),indent=2),encoding='utf-8')
