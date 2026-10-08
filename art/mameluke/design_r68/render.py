from pathlib import Path
import sys,json,hashlib
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import melee as m
r=json.loads((H/'checks.json').read_text(encoding='utf-8'));assert not r['failed_samples'] and len(r['checks'])==105
assert r['recipe_sha256']==hashlib.sha256((H/'melee.py').read_bytes()).hexdigest()
m.render('review')
(H/'render_receipt.json').write_text(json.dumps(dict(recipe_sha256=r['recipe_sha256'],views=['right','front_right'],frames_per_view=26,duration_seconds=1.3,native_art_edits=False,author_review='pending',installed=False),indent=2),encoding='utf-8')
