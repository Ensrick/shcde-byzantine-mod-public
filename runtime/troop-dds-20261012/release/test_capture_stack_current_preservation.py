"""Finite actual-validator controls over closed metadata; no live capture/build.

Root runs serially. The historical validator and the new preservation branch
receive identical audited maps. Fixtures never read or write the game tree.
"""
import argparse
import copy
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
spec = importlib.util.spec_from_file_location('capture_stack_current_tested', HERE / 'capture_stack.py')
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)


def main(args):
    repo = c.canonical(args.repo)
    out = Path(args.out).absolute()
    c.no_reparse(out)
    assert not out.exists() and out.is_relative_to(repo / '_work')
    authorization = repo / '_work/bc7-dds-20261012/reviewed-installation-stack-current-preservation-20261017-successor-1.json'
    baseline = repo / '_work/bc7-dds-20261012/baseline'
    audit = repo / '_work/bc7-dds-20261012/current-installation-stack-readonly-audit-20261017-1/READONLY_LIVE_INVENTORY.json'
    inputs = [authorization, audit, baseline / 'index.json', baseline / 'protected-inventory.json',
              baseline / 'executable-stack.json', baseline / 'art-inventory.json',
              HERE / 'capture_stack.py', Path(__file__).resolve()]
    before = {str(p): c.sha(p) for p in inputs}
    assert before[str(authorization)] == c.PRESERVATION_AUTHORIZATION_SHA
    out.mkdir(parents=True)
    tests = []

    def passed(name, call):
        call()
        tests.append({'name': name, 'passed': True})

    def refused(name, call):
        try:
            call()
        except (RuntimeError, ValueError, KeyError, OSError):
            tests.append({'name': name, 'passed': True, 'refused': True})
        else:
            raise AssertionError('Accepted negative: ' + name)

    def check(condition):
        assert condition

    auth, receipt = c.authorization_context(repo, authorization, c.PRESERVATION_AUTHORIZATION_SHA)
    policy = c.reviewed_preservation(auth, c.PRESERVATION_AUTHORIZATION_SHA)
    actual = c.read(audit)
    old_protected = c.read(baseline / 'protected-inventory.json')
    old_stack = c.read(baseline / 'executable-stack.json')
    art = {p: r['sha256'] for p, r in c.read(baseline / 'art-inventory.json').items()}
    protected, stack = actual['protected'], actual['stack']

    def validate(protected_value=protected, stack_value=stack, selected_policy=policy):
        return c.validate_current_delta(old_protected, old_stack, art, protected_value, stack_value,
                                        auth['allowedChanges'], preservation=selected_policy)

    # The existing old validator remains strict; this is the same input-state
    # RED/GREEN seam, not a claim that historical schemas accept the new state.
    refused('old_validator_refuses_current_unlisted_state', lambda:
            c.validate_delta(old_protected, old_stack, art, protected, stack, auth['allowedChanges']))
    passed('exact_current_state_passes_new_validator', lambda: check(
        validate()['existingUnownedStatePreservedOnly'] is True))
    passed('historical_source_receipt_unchanged', lambda: check(c.sha(receipt) == c.RECEIPT_SHA))
    passed('all_original_art_and_five_provider_dlls_unchanged', lambda: check(
        len(art) == 1481 and all(protected[p] == h for p, h in art.items()) and
        all(protected[p] == stack[p] == h for p, h in c.TARGET_HASHES.items())))
    bundle = c.official_bundle_rows(auth, policy)
    passed('complete_official_bundle_uses_exact_preserved_config', lambda: check(
        len(bundle) == 258 and next(r for r in bundle if r['target'] == 'BepInEx/config/000shcdese.cfg') ==
        {'target': 'BepInEx/config/000shcdese.cfg',
         'sha256': '22f100a795c2192dea36b4fc37f07fd74b62b2b44887ba753c1ea006c72b63ad', 'bytes': 5701}))
    changed = protected.copy(); changed['BepInEx/plugins/ByzantineIconBearerController/diagnostics/unreviewed.log'] = '0' * 64
    refused('new_log_path_refused', lambda: validate(changed))
    changed = protected.copy(); changed['BepInEx/plugins/ByzantineNaval/ByzantineNaval.log'] = '0' * 64
    refused('later_log_bytes_refused', lambda: validate(changed))
    changed = protected.copy(); changed['BepInEx/config/LandscapeAnimals.cfg'] = '0' * 64
    refused('later_generated_config_refused', lambda: validate(changed))
    changed = protected.copy(); changed['BepInEx/plugins/APIShared_Serp/APIShared.dll'] = '0' * 64
    refused('unowned_provider_future_drift_refused', lambda: validate(changed))
    changed = stack.copy(); changed['unreviewed.exe'] = '0' * 64
    refused('new_native_path_refused', lambda: validate(stack_value=changed))
    changed = stack.copy(); del changed[next(p for p in changed if p.startswith('LandscapeFrameworkBackups/'))]
    refused('missing_exact_backup_refused', lambda: validate(stack_value=changed))
    changed = stack.copy(); changed['BepInEx/plugins/000shcdese/SHCDESE.dll'] = '0' * 64
    refused('official_se_drift_refused', lambda: validate(stack_value=changed))
    changed = protected.copy(); changed[next(iter(art))] = '0' * 64
    refused('original_art_drift_refused', lambda: validate(changed))
    changed = protected.copy(); changed[next(iter(c.TARGET_HASHES))] = '0' * 64
    refused('original_owned_dll_drift_refused', lambda: validate(changed))
    changed_policy = copy.deepcopy(policy); changed_policy['nativeDelta'][0]['category'] = 'anything_future'
    refused('unknown_category_refused', lambda: validate(selected_policy=changed_policy))
    changed_policy = copy.deepcopy(policy); changed_policy['nativeDelta'].append(changed_policy['nativeDelta'][0].copy())
    refused('duplicate_native_row_refused', lambda: validate(selected_policy=changed_policy))
    modified_auth = copy.deepcopy(auth); modified_auth['currentPreservation']['futureChurnAllowed'] = True
    refused('future_churn_grant_refused', lambda:
            c.reviewed_preservation(modified_auth, c.PRESERVATION_AUTHORIZATION_SHA))
    modified_auth = copy.deepcopy(auth); modified_auth['officialUpdate']['sourceReceiptUTF8'] += '\n'
    refused('official_receipt_byte_drift_refused', lambda:
            c.reviewed_preservation(modified_auth, c.PRESERVATION_AUTHORIZATION_SHA))
    tampered = out / 'tampered-authorization.json'
    c.write(tampered, modified_auth)
    refused('arbitrary_authorization_bytes_refused', lambda:
            c.authorization_context(repo, tampered, c.PRESERVATION_AUTHORIZATION_SHA))
    after = {str(p): c.sha(p) for p in inputs}
    assert before == after
    c.write(out / 'receipt.json', {'schema': 'troop_dds_current_preservation_controls/1',
        'passed': True, 'tests': tests, 'count': len(tests), 'before': before, 'after': after,
        'gameReadOrWritten': False, 'captureExecuted': False, 'nativeOrCodecOrCompilerExecuted': False,
        'unownedFeatureAcceptance': False})
    print(json.dumps({'passed': True, 'count': len(tests)}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', default=str(REPO), help='Original read-only fixture/evidence repository')
    parser.add_argument('--out', required=True)
    main(parser.parse_args())
