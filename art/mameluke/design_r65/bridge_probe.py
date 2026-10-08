"""Recheck the actual failed native bridge before spending another full cycle."""
from pathlib import Path
import sys,json,hashlib
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import melee
rows=[]
for i in range(56,77):
    f=i/2;melee.pose(f);r=melee.x['checks'](f);rows.append(r)
    print('## R65 bridge',f,r['native_arm_guard_failures'],r['sabre_surface_intersections'],flush=True)
fail=[r for r in rows if r['native_arm_guard_failures'] or r['sabre_surface_intersections']]
(H/'bridge_probe_checks.json').write_text(json.dumps(dict(recipe_sha256=hashlib.sha256((H/'melee.py').read_bytes()).hexdigest(),checks=rows,failed_samples=fail),indent=2),encoding='utf-8')
assert not fail,fail
melee.x['OPT']['frames']='28+30+32+34+38+52+60+68'
melee.render('probe')
