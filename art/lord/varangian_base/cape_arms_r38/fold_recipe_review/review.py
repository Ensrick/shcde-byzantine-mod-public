"""Read-only fold-trial derivation and evidence review; never imports Blender."""
from pathlib import Path
import argparse
import ast
import datetime
import difflib
import hashlib
import json
import struct

OWN = Path(__file__).resolve().parent
ART = OWN.parent
ROOT = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38')
OLD = 'cs.bending_stiffness=.006; cs.bending_damping=.02;'
NEW = 'cs.bending_stiffness=.006; cs.bending_damping=.002;'
MASS_SHA = '68f4d472a1602ef68a1c9767c94179f7ecd44ff57f750d5e66e4620e914e90fd'
FOLD_SHA = '6ff963adeccbdd221057876f7689df7e32e8e9877974d55555e260c35cd8167f'
FREEZE_SHA = '9cf3841209426dc788ffff1bc6950eaeb748ca01177b74d2f2758b6891a2bd43'
GUARD_SHA = '2397500e3aa2604e482bf021bc1cefe8b3ac114be3e3fd13be1497d2c34974aa'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def main():
    args = argparse.ArgumentParser()
    args.add_argument('--stage', choices=['during', 'after'], required=True)
    args.add_argument('--output', type=Path, required=True)
    opts = args.parse_args()
    assert opts.output.resolve().parent == OWN
    assert not opts.output.exists(), 'Review receipts are immutable; use a new owned name'
    mass = ART / 'build_pattern_mass_trial.py'
    fold = ART / 'build_pattern_fold_trial.py'
    guard_path = ART / 'mass_recipe_guard.py'
    baseline_path = ART / 'PATTERN_NATIVE_FREEZE_V2.json'
    dispatch = ROOT / 'dispatch_fold002_v1'
    tracked = [mass, fold, guard_path, baseline_path,
               ART / 'run_fold_trial.py', ART / 'FOLD002_V1_FREEZE.json',
               ART / 'FOLD_TRIAL_DERIVATION.json', dispatch / 'FREEZE.json',
               dispatch / 'STARTED.json']
    before = {str(path): sha(path) for path in tracked}
    assert sha(mass) == MASS_SHA and sha(fold) == FOLD_SHA
    assert sha(guard_path) == GUARD_SHA
    assert sha(dispatch / 'FREEZE.json') == FREEZE_SHA
    assert sha(ART / 'FOLD002_V1_FREEZE.json') == FREEZE_SHA
    text_mass = mass.read_text()
    text_fold = fold.read_text()
    assert text_mass.count(OLD) == 1 and text_fold.count(NEW) == 1
    inverse = text_fold.replace(NEW, OLD)
    assert inverse == text_mass, 'Any undeclared native change blocks review'
    assert ast.dump(ast.parse(inverse)) == ast.dump(ast.parse(text_mass))
    assert '4380' not in text_fold and '3256' not in text_fold

    # Execute only the read-only guard constants/functions, excluding __main__.
    # No production builder/runner is imported or executed, and no process starts.
    parsed = ast.parse(guard_path.read_text(), filename=str(guard_path))
    allowed = (ast.Import, ast.ImportFrom, ast.Assign, ast.FunctionDef, ast.Expr)
    assert all(isinstance(n, allowed + (ast.If,)) for n in parsed.body)
    safe = ast.Module(body=[n for n in parsed.body if isinstance(n, allowed)], type_ignores=[])
    env = {'__file__': str(guard_path), '__name__': 'read_only_guard_review'}
    exec(compile(safe, str(guard_path), 'exec'), env)
    deps = env['dependencies'](ART)
    base_text = (ART / 'build_pattern_native_v2.py').read_text()
    env['require_parity'](base_text, text_mass)
    probes = {
        'headwind_removed': text_mass.replace('wind.field.strength=2;', 'wind.field.strength=0;'),
        'damping_changed': text_mass.replace('cs.bending_damping=.02;', 'cs.bending_damping=.1;'),
        'mass_guard_deleted': text_mass.replace("assert 1 < freeze['mass_scale'] <= 32", 'assert True'),
        'gravity_changed': text_mass.replace('s.gravity=(0,0,-9.81);', 's.gravity=(0,0,-1);'),
        'binding_clock_changed': text_mass.replace('(f-warmup)%120', '(f-warmup)%119'),
    }
    refused = []
    for name, bad in probes.items():
        assert bad != text_mass, ('Inert negative fixture', name)
        try:
            env['require_parity'](base_text, bad)
        except ValueError:
            refused.append(name)
        else:
            raise AssertionError(('Damaged native accepted', name))

    base = read(baseline_path)
    freeze = read(dispatch / 'FREEZE.json')
    mass_freeze = read(ART / 'MASS4_V1_FREEZE.json')
    derivation = read(ART / 'FOLD_TRIAL_DERIVATION.json')
    assert derivation['parent_sha256'] == MASS_SHA and derivation['new_sha256'] == FOLD_SHA
    assert derivation['replacement'] == [OLD, NEW]
    assert derivation['new_dependency_count'] == len(freeze['dependencies']) == 16
    assert len(base['dependencies']) == 11
    baseline_proofs = []
    for path, expected in base['dependencies'].items():
        if Path(path).resolve() == (ART / 'build_pattern_native_v2.py').resolve():
            assert sha(path) == expected
            baseline_proofs.append({'path': path, 'sha256': expected, 'role': 'Explicit verified mass-only recipe replacement'})
        else:
            assert freeze['dependencies'].get(path) == expected
            assert sha(path) == expected
            baseline_proofs.append({'path': path, 'sha256': expected, 'role': 'Exact original dependency retained'})
    for path, expected in deps.items():
        assert freeze['dependencies'].get(path) == expected
    current = {path: sha(path) for path in freeze['dependencies']}
    assert current == freeze['dependencies']
    restored = [p for p in base['dependencies'] if 'arm_diagnosis' in p]
    assert len(restored) == 3
    # In-memory SHA mismatches test evidence fail-closed without touching files.
    original_sha = env['sha']
    drift_refused = []
    for broken in restored:
        env['sha'] = lambda p, b=broken: '0' * 64 if Path(p).resolve() == Path(b).resolve() else original_sha(p)
        try:
            env['dependencies'](ART)
        except ValueError as e:
            assert 'Baseline dependency or evidence drift' in str(e)
            drift_refused.append(broken)
        else:
            raise AssertionError(('Evidence drift accepted', broken))
    env['sha'] = original_sha
    for key in ('source', 'source_sha256', 'input', 'input_sha256', 'input_gate',
                'input_gate_sha256', 'warmup', 'final_step', 'colliders', 'mass_scale'):
        assert freeze[key] == mass_freeze[key], ('Parent physical field changed', key)
    assert freeze['mass_scale'] == 4 and freeze['warmup'] == 120 and freeze['final_step'] == 600
    for key in ('source', 'input', 'input_gate'):
        assert sha(freeze[key]) == freeze[key + '_sha256']
    started = read(dispatch / 'STARTED.json')
    assert started['pid'] == 8672 and started['freeze_sha256'] == FREEZE_SHA
    command = started['command']
    assert '--factory-startup' in command and '-b' in command
    assert '--python-exit-code' in command and command[command.index('--python-exit-code') + 1] == '1'
    assert Path(command[command.index('-b') + 1]).resolve() == Path(freeze['source']).resolve()
    assert Path(command[command.index('--python') + 1]).resolve() == fold.resolve()
    assert Path(command[-1]).resolve() == (dispatch / 'FREEZE.json').resolve()
    setup_path = Path(freeze['out']) / 'setup.json'
    setup_result = {'status': 'PENDING_ACTUAL_SETUP; source semantics not a recorded profile'}
    if setup_path.exists():
        setup = read(setup_path)
        parent_setup = read(ROOT / 'pattern_mass4_v1/setup.json')
        differences = {k: [parent_setup.get(k), v] for k, v in setup.items() if parent_setup.get(k) != v}
        assert set(differences) == {'profile', 'freeze_sha256'}
        assert setup['freeze_sha256'] == FREEZE_SHA
        profile_diff = {k: [parent_setup['profile'].get(k), v] for k, v in setup['profile'].items()
                        if parent_setup['profile'].get(k) != v}
        # RNA exposes these solver values as IEEE float32, not Python float64.
        as_f32 = lambda x: struct.unpack('f', struct.pack('f', x))[0]
        assert profile_diff == {'bending_damping': [as_f32(.02), as_f32(.002)]}, profile_diff
        assert setup['mass_scale'] == 4 and len(setup['pins']) == 8 and setup['vertices'] == 1413
        setup_result = {'status': 'PASS_ACTUAL_PROFILE_AND_BINDING_CLOCK', 'profile_diff': profile_diff,
                        'parent_profile': parent_setup['profile'], 'actual_profile': setup['profile'],
                        'other_recorded_fields_exact': True, 'sha256': sha(setup_path)}
    completion = read(dispatch / 'COMPLETED.json') if (dispatch / 'COMPLETED.json').exists() else None
    if opts.stage == 'after':
        assert completion is not None and completion['exit_code'] == 0
        assert setup_result['status'] == 'PASS_ACTUAL_PROFILE_AND_BINDING_CLOCK'
    receipt = {
        'status': 'PASS_NATIVE_FOLD_ONLY_DERIVATION_AND_RESTORED_EVIDENCE_GUARDS',
        'stage': opts.stage, 'collection_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'review_recipe_sha256': sha(__file__), 'before_signatures': before,
        'inverse_single_substitution_text_exact': True, 'inverse_AST_exact': True,
        'native_diff': '\n'.join(difflib.unified_diff(text_mass.splitlines(), text_fold.splitlines(), fromfile='mass4', tofile='fold002')),
        'baseline_dependency_count': 11, 'original_non_recipe_dependencies_retained': 10,
        'all_baseline_proof_roles': baseline_proofs, 'fold_dependency_count': 16,
        'current_fold_dependencies_exact': current, 'negative_recipe_probes_refused': refused,
        'negative_evidence_drift_probes_refused': drift_refused,
        'original_mass_dispatch_omission_remains_historical': True,
        'source_input_gate_and_mass4_parent_fields_exact': True,
        'actual_setup': setup_result, 'job_started': started, 'completion': completion,
        'coverage_limit': 'Source/manifest/recorded setup and fail-closed evidence semantics only; no contact/motion/pixel/author acceptance. No Blender/native/production execution or modification, no process control.'}
    after = {str(path): sha(path) for path in tracked}
    assert before == after
    assert current == {path: sha(path) for path in current}
    receipt['after_signatures'] = after
    opts.output.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': receipt['status'], 'actual_setup': setup_result['status'],
                      'receipt': str(opts.output.resolve()), 'sha256': sha(opts.output),
                      'negative_recipe_probes': len(refused), 'evidence_drift_probes': len(drift_refused)}, indent=2))


if __name__ == '__main__':
    main()
