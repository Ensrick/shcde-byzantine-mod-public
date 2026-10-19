"""Actual checker main/selection with tiny files; external Git/build/ABI calls are recorded doubles.

No SDK, managed assembly, native library, installer, network or game process is invoked.
--baseline-red succeeds only when actual main reproduces the old duplicate target selection;
it records that the intended target-membership predicate is false, not a real ABI verdict.
"""
import argparse, contextlib, hashlib, importlib.util, io, json, sys, tempfile
from pathlib import Path
from types import SimpleNamespace


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--checker', type=Path, default=Path(__file__).with_name('check_candidate_se.py'))
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--only', choices=['upgrade'])
    ap.add_argument('--baseline-red', action='store_true')
    a = ap.parse_args()
    checker = a.checker.resolve()
    before = digest(checker)
    spec = importlib.util.spec_from_file_location('candidate_se_under_test', checker)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    cases = ['upgrade'] if a.only or a.baseline_red else [
        'upgrade', 'no_bundle', 'true_addition', 'receipt_route', 'receipt_plus_addition',
        'metadata_not_target', 'sdk_addition', 'duplicate_target', 'duplicate_case_alias',
        'receipt_new_file_overlap', 'wrong_source_hash', 'wrong_preimage', 'missing_preimage',
        'named_missing_preimage', 'missing_source', 'unsafe_source_parent', 'unsafe_source_absolute',
        'unsafe_target_parent', 'unsafe_target_absolute', 'target_outside_plugins',
        'excluded_installed_dll', 'malformed_rows', 'abi_failure', 'sdk_contract_failure',
    ]
    results = []
    failure = None
    temporary = None
    temporary_verified = False
    a.out.parent.mkdir(parents=True, exist_ok=True)
    if a.out.exists():
        raise SystemExit('Use a fresh result path')
    try:
        temporary = tempfile.TemporaryDirectory(prefix='candidate-se-selection-', dir=a.out.parent, delete=False)
        assert Path(temporary.name).resolve().parent == a.out.parent.resolve(), 'Temporary cleanup target must be a direct child of the owned output root'
        temporary_verified = True
        with temporary as tmp:
            for case in cases:
                root = Path(tmp) / case
                game = root / 'game'
                plugins = game / 'BepInEx/plugins'
                bundle = root / 'bundle'
                candidate = root / 'candidate'
                bundle.mkdir(parents=True)
                candidate.mkdir()
                (candidate / 'SHCDESE.dll').write_bytes(b'not a PE: candidate identity boundary only')
                installed = plugins / 'A/A.dll'
                installed.parent.mkdir(parents=True)
                installed.write_bytes(b'old A, not executable')
                other = plugins / 'Other/Other.dll'
                other.parent.mkdir()
                other.write_bytes(b'protected other, not executable')
                source = bundle / 'A.dll'
                source.write_bytes(b'new A, not executable')
                row = dict(source='A.dll', target='BepInEx/plugins/A/A.dll',
                           sha256=digest(source), replaces=digest(installed))
                rows = [row]
                expected = [source, other]
                refusal = None
                if case == 'no_bundle':
                    expected = [installed, other]
                elif case in ('true_addition', 'sdk_addition', 'sdk_contract_failure'):
                    new = 'ByzantineSdk' if case != 'true_addition' else 'B'
                    source = bundle / (new + '.dll')
                    source.write_bytes(b'new addition, not executable')
                    rows = [dict(source=source.name, target=f'BepInEx/plugins/{new}/{new}.dll', sha256=digest(source))]
                    expected = [installed, other, source]
                elif case in ('receipt_route', 'receipt_plus_addition', 'receipt_new_file_overlap'):
                    receipt = dict(input=dict(path=str(installed), sha256=digest(installed)),
                                   output=dict(sha256=digest(source)))
                    (bundle / 'A.receipt.json').write_text(json.dumps(receipt))
                    if case == 'receipt_route':
                        rows = []
                    elif case == 'receipt_plus_addition':
                        b = bundle / 'B.dll'; b.write_bytes(b'new B, not executable')
                        rows = [dict(source='B.dll', target='BepInEx/plugins/B/B.dll', sha256=digest(b))]
                        expected = [source, other, b]
                    else:
                        refusal = 'duplicate dependent bundle target'
                elif case == 'metadata_not_target':
                    source = bundle / 'info.json'; source.write_bytes(b'{"Version":"2"}\n')
                    old = plugins / 'A/info.json'; old.write_bytes(b'{"Version":"1"}\n')
                    rows = [dict(source='info.json', target='BepInEx/plugins/A/info.json', sha256=digest(source), replaces=digest(old))]
                    expected = [installed, other]
                elif case in ('duplicate_target', 'duplicate_case_alias'):
                    rows.append(dict(row))
                    if case == 'duplicate_case_alias':
                        rows[-1]['target'] = 'BepInEx/plugins/a/a.dll'
                    refusal = 'duplicate dependent bundle target'
                elif case == 'wrong_source_hash':
                    row['sha256'] = '0' * 64; refusal = 'source/hash mismatch'
                elif case == 'wrong_preimage':
                    row['replaces'] = '0' * 64; refusal = 'installed preimage mismatch'
                elif case == 'missing_preimage':
                    row.pop('replaces'); refusal = 'installed preimage mismatch'
                elif case == 'named_missing_preimage':
                    row['target'] = 'BepInEx/plugins/Missing/A.dll'; refusal = 'named preimage is missing'
                elif case == 'missing_source':
                    row['source'] = 'absent.dll'; refusal = 'source/hash mismatch'
                elif case == 'unsafe_source_parent':
                    row['source'] = '../A.dll'; refusal = 'unsafe dependent bundle source'
                elif case == 'unsafe_source_absolute':
                    row['source'] = str(source.resolve()); refusal = 'unsafe dependent bundle source'
                elif case == 'unsafe_target_parent':
                    row['target'] = '../outside.dll'; refusal = 'unsafe dependent bundle target'
                elif case == 'unsafe_target_absolute':
                    row['target'] = str(installed.resolve()); refusal = 'unsafe dependent bundle target'
                elif case == 'target_outside_plugins':
                    row['target'] = 'BepInEx/config/A.dll'; refusal = 'outside BepInEx/plugins'
                elif case == 'excluded_installed_dll':
                    old = plugins / '000shcdese/A.dll'; old.parent.mkdir(); old.write_bytes(b'official boundary')
                    row['target'] = 'BepInEx/plugins/000shcdese/A.dll'; row['replaces'] = digest(old)
                    refusal = 'outside the installed plugin scan'
                elif case == 'malformed_rows':
                    rows = {'not': 'a list'}; refusal = 'must be a list'
                (bundle / 'new-files.json').write_text(json.dumps(rows), encoding='utf-8')
                files = {str(p): digest(p) for p in root.rglob('*') if p.is_file()}
                calls, builds = [], []

                def recorded_run(cmd):
                    if cmd[:1] == ['git'] and 'status' in cmd:
                        return SimpleNamespace(returncode=0, stdout='', stderr='')
                    if cmd[:1] == ['git'] and 'log' in cmd:
                        return SimpleNamespace(returncode=0, stdout='controlled-committed-tools', stderr='')
                    assert cmd[:1] == ['dotnet'], ('unexpected external boundary', cmd)
                    calls.append(cmd)
                    bad = case == 'abi_failure' and 'sdk-contracts' not in cmd or case == 'sdk_contract_failure' and 'sdk-contracts' in cmd
                    return SimpleNamespace(returncode=2 if bad else 0,
                                           stdout='FAIL controlled ABI boundary' if bad else 'PASS controlled ABI boundary', stderr='')

                def recorded_build(tool):
                    builds.append(tool)
                    return root / ('controlled-' + tool + '.dll')

                argv = ['checker', '--game', str(game), '--candidate-se', str(candidate), '--json', str(root / 'report.json')]
                if case != 'no_bundle':
                    argv += ['--bundle', str(bundle)]
                old_argv, old_run, old_build = sys.argv, m.run, m.built
                exit_code = None
                try:
                    sys.argv, m.run, m.built = argv, recorded_run, recorded_build
                    with contextlib.redirect_stdout(io.StringIO()):
                        try:
                            m.main()
                        except SystemExit as e:
                            exit_code = e.code
                finally:
                    sys.argv, m.run, m.built = old_argv, old_run, old_build
                unchanged = files == {str(p): digest(p) for p in root.rglob('*') if p.is_file()}
                record = dict(case=case, exitCode=exit_code, externalCalls=calls, recordedBuilds=builds, fixtureBytesUnchanged=unchanged)
                results.append(record)
                assert unchanged, case
                if refusal:
                    assert isinstance(exit_code, str) and refusal in exit_code, record
                    assert not calls and not builds, record
                else:
                    wanted_exit = 2 if case in ('abi_failure', 'sdk_contract_failure') else 0
                    assert exit_code == wanted_exit, record
                    command = calls[0]
                    actual = [Path(command[i + 1]) for i, value in enumerate(command) if value == '--plugin']
                    actual_env = [Path(command[i + 1]) for i, value in enumerate(command) if value == '--env']
                    record['actualTargets'] = [str(p) for p in actual]
                    if a.baseline_red:
                        assert case == 'upgrade' and actual == [installed, other, source] and actual != expected, record
                        record['baselineRedReproduced'] = True
                        record['intendedTargetMembershipPassed'] = False
                        record['passed'] = True
                        continue
                    assert actual == expected, dict(case=case, actualTargets=actual, expectedTargets=expected)
                    assert len(actual) == len(set(actual)), record
                    assert other in actual, record
                    expected_env = [] if case in ('no_bundle', 'metadata_not_target') else [p for p in expected if p.parent == bundle]
                    assert actual_env == expected_env, record
                    assert command[command.index('--se-dir') + 1] == str(candidate.resolve()), record
                    assert command[command.index('--baseline-se-dir') + 1] == str(plugins / '000shcdese'), record
                    assert '--native' in command and '--quiet' in command and '--json' in command, record
                    sdk = case in ('sdk_addition', 'sdk_contract_failure')
                    assert ('AbiTests' in builds) == sdk and len(calls) == (2 if sdk else 1), record
                record['passed'] = True
    except Exception as e:
        failure = type(e).__name__ + ': ' + str(e)
    finally:
        if temporary_verified:
            temporary.cleanup()
        stable = digest(checker) == before
        report = dict(schema='candidate_se_bundle_selection_controls/1', passed=failure is None and stable,
                      baselineRed=a.baseline_red, temporaryCleanupPerformed=temporary_verified,
                      checker=dict(path=str(checker), sha256=before), sourceStable=stable, cases=results,
                      casesCompleted=sum(x.get('passed', False) for x in results), failure=failure,
                      boundary='Actual checker main/target selection, tiny ordinary files and real SHA/path operations. Git queries, tool builds and ABI/SDK child invocation are recording doubles. No managed/native execution, network, installer, locks or real game reads/writes. Only the resolved verified-owned temporary tree is cleaned; an unverified target is never recursively removed.')
        a.out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(passed=report['passed'], casesCompleted=report['casesCompleted'], failure=failure)))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
