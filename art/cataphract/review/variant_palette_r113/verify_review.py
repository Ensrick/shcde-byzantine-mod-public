"""Read back frozen inputs, completed review pixels and exact-source trace evidence."""
from pathlib import Path
from collections import Counter
import json, hashlib
from PIL import Image

H = Path(__file__).resolve().parent
R = H.parents[3]
W = H / '_work'
read = lambda p: json.loads(p.read_text(encoding='utf8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
case = read(H / 'case.json')
checks = read(H / 'palette_checks.json')
assert len(case['shields']) == 23
assert len(checks['checks']) == 35 and len(checks['outputs']) == 9
assert checks['colors_per_shield'] == 8 and checks['armor_styles_finishes'] == 4
inputs = {**case['inputs'], case['actor']['scene']: case['actor']['scene_sha256']}
inputs.update({s['library']: s['sha256'] for s in case['shields']})
for path, digest in inputs.items():
    assert sha(R / path) == digest, ('Frozen source changed', path)

armor = read(H / 'armor_render_receipt.json')
assert armor['geometry_UVs_original_fists_rig_and_source_shaders_unchanged']
lamellar = read(H.parent / 'border_lance_r66/author_approval.json')
assert sha(Path(lamellar['candidate_scene'])) == lamellar['candidate_sha256']
assert armor['lamellar_horse_material_source_sha256'] == lamellar['candidate_sha256']

for row in read(H / 'shield_render_receipt.json')['rows']:
    for view in row['views']:
        assert sha(R / view['path']) == view['sha256']
for row in armor['rows']:
    assert sha(R / row['path']) == row['sha256']
assert all(x['raw_alpha_maximum_error'] == 0 for x in checks['checks'])
assert all(x['opaque_team_pixels'] > 100 and x['opaque_fixed_pixels'] > 100 and
           x['all_eight_alpha_and_unmasked_pixels_exact'] for x in checks['checks'])
for row in checks['outputs']:
    assert sha(R / row['path']) == row['sha256']
    with Image.open(R / row['path']) as im:
        im.verify()

harness = W / 'variant_harness'
source_copies = {}
for local, original in [('CataphractVariantState.cs', 'runtime/shared/CataphractVariantState.cs'),
                        ('HorseCoatState.cs', 'runtime/shared/HorseCoatState.cs'),
                        ('OriginalChecks.cs', 'runtime/shared/checks/Program.cs')]:
    digest = sha(harness / local)
    assert digest == case['inputs'][original] == sha(R / original)
    source_copies[original] = digest
assert (harness / 'Program.cs').read_text(encoding='utf8').startswith(
    (harness / 'OriginalChecks.cs').read_text(encoding='utf8'))
test_log = (W / 'variant_checks.log').read_text(encoding='utf8')
assert 'HORSE COAT AND CATAPHRACT VARIANT CHECKS PASSED' in test_log
build_log = (W / 'variant_build.log').read_text(encoding='utf8')
assert '0 Warning(s)' in build_log and '0 Error(s)' in build_log

trace = read(H / 'recruitment_trace.json')
assert [x['recruit'] for x in trace] == list(range(1, 57))
coats = Counter(x['coat'] for x in trace)
weapons = Counter(x['weapon'] for x in trace)
finishes = Counter(x['finish'] for x in trace)
assert coats == {'Bay': 14, 'Black': 14, 'IronGrey': 14, 'Chestnut': 14}
assert weapons == {'Mace': 28, 'Lance': 28} and finishes == {'Steel': 48, 'Gold': 8}
gold_combos = Counter((x['coat'], x['weapon']) for x in trace if x['finish'] == 'Gold')
all_combos = Counter((x['coat'], x['weapon']) for x in trace)
assert len(gold_combos) == 8 and set(gold_combos.values()) == {1}
assert len(all_combos) == 8 and set(all_combos.values()) == {7}
for size, field, count in [(2, 'weapon', 2), (4, 'coat', 4)]:
    assert all(len({x[field] for x in trace[i:i + size]}) == count
               for i in range(0, 56, size))
assert all(sum(x['finish'] == 'Gold' for x in trace[i:i + 7]) == 1
           for i in range(0, 56, 7))

result = {
    'date': '2026-10-14', 'status': 'STATIC REVIEW VERIFIED; AUTHOR VERDICT PENDING',
    'source_inputs_read_back': inputs,
    'lamellar_horse_material_native': {'path': lamellar['candidate_scene'],
                                      'sha256': lamellar['candidate_sha256']},
    'shield_appearances': 23, 'team_colors': 8, 'armor_styles': 2, 'armor_finishes': 2,
    'native_beauty_mask_pairs': 35, 'native_raw_alpha_maximum_error': 0,
    'all_composed_png_alpha_and_opaque_unmasked_pixels_exact': True,
    'sheets_read_back': checks['outputs'],
    'production_source_harness': {
        'source_hashes': source_copies,
        'original_checks_preserved': True, 'warnings': 0, 'errors': 0,
        'build_log_sha256': sha(W / 'variant_build.log'),
        'check_log_sha256': sha(W / 'variant_checks.log'),
        'trace_sha256': sha(H / 'recruitment_trace.json'), 'seed': 1701,
        'coat_counts': dict(coats), 'weapon_counts': dict(weapons),
        'finish_counts': dict(finishes),
        'each_coat_weapon_has_six_steel_one_gold': True,
        'scope': 'Exact pure state class, not live identity/controller/save hooks or atlas routing.'},
    'limitations': [
        'Static frame0 review, not whole-action/loadout contact or physics checks.',
        'Current16 mounted styles and retained7 triangles have different readiness.',
        'Shield/style axes and six-coat integration remain absent from audited state class.',
        'Fixed gold phase per56 differs from freshly shuffled weighted bag per7.',
        'No production sprite/atlas/render recipe, runtime or installation changes.',
        'Existing sprite lighting helpers/config were read, not saved as part of this render receipt; '
        'exact reproduction requires their original repository versions as well as pinned native inputs.',
        'Invalid A/B discovery property records are retained but excluded from verification.' ]}
(H / 'verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf8')

# Actual images opened via view_image in this task, separately from numerical checks.
observed = [{'path': x['path'], 'sha256': x['sha256']} for x in checks['outputs']]
for kind in ['lamellar', 'scale']:
    path = W / 'colors/armor' / kind / 'steel/opposite/Red.png'
    observed.append({'path': path.relative_to(R).as_posix(), 'sha256': sha(path)})
self_review = {
    'reviewer': 'Codex; self-review, not independent review', 'date': '2026-10-14',
    'status': 'SELF-REVIEWED; AUTHOR VERDICT PENDING',
    'opened_and_visually_inspected': observed,
    'observations': [
        'All23 shield rows and eight palette columns visible, with clean fixed white/gold motifs.',
        'Gold motifs have lower contrast on Yellow; no unrequested recoloring applied.',
        'Wear and textured surfaces retained; round shape remains physically smaller than kites.',
        'Both armor styles are visibly distinct and rider/horse barding styles match.',
        'Helmet, cuff connection and original held mace remain on the current actor.',
        'Opposite-side native views checked the rear barding, saddle gap and cloak silhouette.',
        'Regular and gilded comparison uses the same pose/cameras/light; team cloth remains deep colored.' ],
    'not_certified': 'Author approval, all-action variants/facings, production export and in-game behavior.'}
(H / 'self_review.json').write_text(json.dumps(self_review, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
print('R113 verified:23x8 shields,4x8 armor finishes,35 native pairs,9 sheets; frozen inputs unchanged; exact-source56 trace quotas pass.')
