"""Preserve the exact A/B effective recipe before revising the moving elbow guide."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=Path('D:/SHCDE_Art_Review/hospitaller-deep-thrust-r35-20261015')
result=dict(scope='Rejected A/B pre-bake guide failures; no saved candidate scene.',
    trials=dict(body_a=dict(pitch=12,roll=15,chamber_flex=110),body_b=dict(pitch=12,roll=0,chamber_flex=110)),files=[])
for path in (HERE/'deep_controls.py',HERE/'build.py',HERE.parent/'body_thrust_r34/build.py'):
    data=path.read_bytes()
    result['files'].append(dict(path=str(path),sha256=hashlib.sha256(data).hexdigest(),text=data.decode('utf-8')))
target=ROOT/'rejected_ab_recipe.json'
assert not target.exists()
target.write_text(json.dumps(result,indent=2)+'\n')
