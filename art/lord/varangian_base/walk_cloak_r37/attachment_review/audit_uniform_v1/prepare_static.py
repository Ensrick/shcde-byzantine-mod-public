"""New uniform-branch static driver, not a revision of prior R37/R36 files."""
import ast
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent
PRIOR = OWN.parent / 'audit_original_static.py'
EXPECTED = 'f6a9df6b503647ca71ee67c7dadb15c55aa4af5e23f6471c6a9464614bd92764'
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(PRIOR) == EXPECTED, 'Prepared prior static driver changed'
text = PRIOR.read_text()
assert text.count('REPO = OWN.parents[4]') == 1
text = text.replace('REPO = OWN.parents[4]', 'REPO = OWN.parents[5]')
assert text.count("for branch in ('damped_v1', 'air_drag_v1')") == 1
text = text.replace("for branch in ('damped_v1', 'air_drag_v1')", "for branch in ('uniform_v1',)")
ast.parse(text)
target = OWN / 'audit_original_static.py'
with target.open('x', encoding='utf-8', newline='\n') as output:
    output.write(text)
receipt = {'status': 'NEW UNIFORM STATIC DRIVER PREPARED ONLY; NO BLENDER JOB',
           'prior_driver_sha256': EXPECTED, 'driver_sha256': sha(target),
           'source_recaptures': 0, 'native_runs': 0, 'saves': 0,
           'source_authority': 'Frozen original R34 full captured schemas, unchanged source identities',
           'candidate_selection': 'Explicit uniform_v1 path only with actual candidate/build hashes',
           'limits': 'Preparation is not native/static verification or author acceptance.'}
with (OWN / 'STATIC_PREPARATION.json').open('x', encoding='utf-8', newline='\n') as output:
    output.write(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt, indent=2))
