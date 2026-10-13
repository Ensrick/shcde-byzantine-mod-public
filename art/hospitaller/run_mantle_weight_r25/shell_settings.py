"""Actual native-recipe comparison permitting only receipted contact shells."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from native_recipe import snapshot, dump, sha
from static_isolation import SOURCE_SHA

before = Path(sys.argv[sys.argv.index('--before') + 1])
after = Path(sys.argv[sys.argv.index('--after') + 1])
out = Path(sys.argv[sys.argv.index('--out') + 1])
assert sha(before) == SOURCE_SHA
receipt = json.loads(after.with_name('contact_shell.json').read_text())
assert sha(after) == receipt['candidate_sha256']
original, candidate = snapshot(before), snapshot(after)
changes = [dict(object='Cloth', field='distance_min', before=original['collision'].pop('distance_min'),
                after=candidate['collision'].pop('distance_min'))]
assert abs(changes[0]['after'] - .003) < 1e-7
assert set(original['colliders']) == set(receipt['obstacles_before'])
for name in original['colliders']:
    left = original['colliders'][name]['collision'].pop('thickness_outer')
    right = candidate['colliders'][name]['collision'].pop('thickness_outer')
    assert abs(left - receipt['obstacles_before'][name]) < 1e-7
    assert abs(right - .003) < 1e-7
    changes.append(dict(object=name, field='thickness_outer', before=left, after=right))
report = dict(before_sha256=SOURCE_SHA, after_sha256=sha(after), changes=changes,
    exact_other_recipe_equal=original == candidate,
    differing_categories=[key for key in original if original[key] != candidate[key]],
    coverage='Native-stage actual RNA, raw cloth/chart/UV/material/groups, collider meshes, cache range, effector/gravity. Final original body/gear motion is separately audited.',
    author_accepted=False)
dump(out, report)
assert report['exact_other_recipe_equal'], report['differing_categories']
print('R25 SHELL-ONLY RECIPE VERIFIED', len(changes), flush=True)
