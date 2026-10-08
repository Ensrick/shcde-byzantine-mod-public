"""Full native rendering after the independent single-cut checks pass."""
from pathlib import Path
import sys,json,hashlib
H=Path(__file__).resolve().parent
report=json.loads((H/'checks.json').read_text(encoding='utf-8'))
assert not report['failed_samples'] and report['max_premature_rise_m']<.15 and report['down_travel_m']>.75
assert report['recipe_sha256']==hashlib.sha256((H/'melee.py').read_bytes()).hexdigest()
sys.path.insert(0,str(H));import melee
melee.render('review')
(H/'render_receipt.json').write_text(json.dumps(dict(recipe_sha256=report['recipe_sha256'],native_views=['right','front_right'],frames=36,period_seconds=1.8,author_review='pending',installed=False),indent=2),encoding='utf-8')
