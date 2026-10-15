"""Current self-review using the pinned read-only native input verifier."""
import argparse
import hashlib
import json
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--mode', choices=('authority', 'reference', 'verify'), required=True)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--scope-name', default='input_scope')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    recipe = json.loads(args.stage.with_name('prepare.json').read_text())
    reference = args.reference or args.root / 'input_reference30/input30.blend'
    proof = json.loads(reference.with_name('reference30.json').read_text())
    template_sha = 'ea98aa7fef4ea9ff979c545a2b8f4566691782b1294e349f5014b873e2c0e13f'
    assert proof['template_sha256'] == recipe.get('q_template_sha256', recipe['parent_candidate_sha256']) == template_sha
    assert proof.get('dense_candidate_sha256', proof['warmup_source_stage_sha256']) == recipe['candidate_sha256']
    if 'input_pattern_fit' in recipe:
        assert proof['input_pattern_fit'] == recipe['input_pattern_fit']
        if 'input_sewing_release' not in recipe:
            assert recipe['input_pattern_fit']['source_stage_sha256'] == recipe['parent_candidate_sha256']
    else:
        assert recipe['parent_candidate_sha256'] == template_sha
    if 'input_sewing_release' in recipe:
        sewing = recipe['input_sewing_release']
        assert proof['input_sewing_release'] == sewing
        assert sewing['source_stage_sha256'] == recipe['parent_candidate_sha256']
        assert sewing['previous_hard'] == 123 and sewing['retained_hard'] == 112
        assert sewing['both_front_fastening_patches_unchanged'] and sewing['input_geometry_unchanged']
    assert args.scope_name in ('input_scope', 'input_scope_k', 'input_scope_l')
    assert hashlib.sha256(reference.read_bytes()).hexdigest() == proof['candidate_sha256']
    helper = Path('D:/SHCDE_Art_Review/hospitaller-run-cloth-r26-20261013/reviewer/dense_input_scope_t2_v1.py')
    assert hashlib.sha256(helper.read_bytes()).hexdigest() == '73b20a19a7af6526667afcd1bbd2243094598a360cef242a9000fa00eab01e86'
    code = helper.read_text()
    replacements = {
        '"""Independent read-only dense native INPUT verification; never evaluate Cloth."""':
            '"""R27 root self-review of dense native inputs; never evaluate Cloth."""',
        "ROOT=Path('D:/SHCDE_Art_Review/hospitaller-run-cloth-r26-20261013')": 'ROOT=Path(' + repr(str(args.root)) + ')',
        "OUT=ROOT/'reviewer/dense_input_scope_t2_v1'": 'OUT=ROOT/' + repr(args.scope_name),
        "Q=ROOT/'response_q/cloak_0_carrier.blend'": 'Q=Path(' + repr(str(reference)) + ')',
        "QSHA='" + template_sha + "'": 'QSHA=' + repr(proof['candidate_sha256']),
        "R23=Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-mantle-head-r23-20261011/run_a/inspection_frozen.blend')":
            'R23=Path(' + repr(proof['attack']) + ')',
        "R23SHA='7838321c98551a4ece7057c37de07abe23226a48cbb1fa9ad73b81df875df5e8'": 'R23SHA=' + repr(proof['attack_sha256']),
        "ORIGINAL='Foot R23 | sprint head raised only'": 'ORIGINAL=' + repr(proof['original_action']),
        "    assert source_hash=='d58a80b4d7387f200dc80d004ff7ce2063a1115b948b6099274c9f8393ba2e2a'":
            '    assert source_hash==' + repr(recipe['candidate_sha256']),
        "    assert parent_recipe['parent_candidate_sha256']==QSHA":
            "    assert parent_recipe['parent_candidate_sha256']==" + repr(recipe['parent_candidate_sha256']),
        "OUT/'authority/receipt.json'": "ROOT/'input_scope/authority/receipt.json'",
        "OUT/'authority/references.npz'": "ROOT/'input_scope/authority/references.npz'",
        'source_q_sha256=QSHA,source_r23_sha256=R23SHA,helper_sha256=sha(__file__),mode=mode,':
            "source_q_sha256=QSHA,source_r27_sha256=R23SHA,helper_sha256=sha(__file__),mode=mode,current_review='Codex root self-review, not independent',",
        'PASS captured actual original R23 quarter-phase authority; not dense candidate approval':
            'PASS captured actual original R27 quarter-phase authority; not dense candidate approval',
        'PASS source input reference and R23 authority': 'PASS source input reference and R27 authority',
        'authority against actual R23 quarters': 'authority against actual R27 quarters',
    }
    for before, after in replacements.items():
        assert code.count(before) == 1, before
        code = code.replace(before, after)
    # Old variable names are retained internally; both old Q actions and the
    # actual I attack remain covered by the full original-assets comparison.
    applied = args.root / args.scope_name / 'applied_input_verifier.py'
    applied.parent.mkdir(parents=True, exist_ok=True)
    if applied.exists():
        assert applied.read_text(encoding='utf-8') == code
    else:
        applied.write_text(code, encoding='utf-8')
    sys.argv = [str(helper), '--', '--mode', args.mode, '--candidate', str(args.stage)]
    namespace = dict(__file__=str(applied), __name__='r27_readonly_input_self_review')
    exec(compile(code, str(applied), 'exec'), namespace)
    assert namespace['report']['status'].startswith('PASS'), namespace['report']['status']


if __name__ == '__main__':
    main()
