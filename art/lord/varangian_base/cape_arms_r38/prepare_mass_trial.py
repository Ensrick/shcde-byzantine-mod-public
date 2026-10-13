"""Derive a mass-only native experiment; never overwrite frozen V2 evidence."""
from pathlib import Path
import hashlib
import json

own = Path(__file__).resolve().parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
source = own / 'build_pattern_native_v2.py'
assert sha(source) == '0d2f93aa5fd34cc1e11b4df3c2ff0f0c56e6b37c6d69a9da133ecc17b1a0fc0c'
old = 'cs.quality=16; cs.mass=2.6825/n; cs.air_damping=1554/n'
new = "assert 1 < freeze['mass_scale'] <= 32\n    cs.quality=16; cs.mass=freeze['mass_scale']*2.6825/n; cs.air_damping=1554/n"
text = source.read_text()
assert text.count(old) == 1
text = text.replace(old, new)
old = "'vertices':n,'pins':pins.tolist(),'warmup':warmup"
new = "'vertices':n,'mass_scale':freeze['mass_scale'],'mass_units_note':'Solver parameter only; not a calibrated wool mass.','pins':pins.tolist(),'warmup':warmup"
assert text.count(old) == 1
text = text.replace(old, new)
target = own / 'build_pattern_mass_trial.py'
assert not target.exists()
target.write_text(text)
record = {'base_recipe': str(source), 'base_sha256': sha(source),
          'new_recipe': str(target), 'new_sha256': sha(target),
          'scope': 'Only native vertex mass is scaled; actor, pattern, rest, binding, clocks, wind, damping, connectivity and save checks unchanged.',
          'synthetic_motion_or_closure': False}
(own / 'MASS_TRIAL_DERIVATION.json').write_text(json.dumps(record, indent=2))
print(json.dumps(record))
