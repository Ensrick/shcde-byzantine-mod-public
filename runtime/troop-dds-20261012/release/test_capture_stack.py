"""Bounded metadata-context/FS controls; never captures live files or builds."""
import argparse
import ast
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest import mock
sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
spec = importlib.util.spec_from_file_location('tested_capture_stack', HERE / 'capture_stack.py')
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)


def main(args):
    out = Path(args.out).absolute()
    c.no_reparse(out)
    assert not out.exists() and out.is_relative_to(REPO / '_work')
    out.mkdir(parents=True)
    original = REPO / '_work/bc7-dds-20261012/baseline'
    authorization = REPO / '_work/bc7-dds-20261012/reviewed-landscape-stack-delta.json'
    source_paths = [HERE / 'capture_stack.py', HERE / 'test_capture_stack.py', HERE.parent / 'transform/Program.cs', HERE.parent / 'transform/release.py', authorization,
                    original / 'index.json', original / 'protected-inventory.json', original / 'executable-stack.json', original / 'art-inventory.json']
    before = {str(p): c.sha(p) for p in source_paths}
    tests = []
    def passed(name, call):
        call(); tests.append({'name': name, 'passed': True})
    def refused(name, call):
        try:
            call()
        except (RuntimeError, KeyError, OSError, ValueError):
            tests.append({'name': name, 'passed': True, 'refused': True})
        else:
            raise AssertionError('Accepted negative control: ' + name)
    old_index, old_protected, old_stack, art = c.original_context(original)
    auth, receipt = c.authorization_context(REPO, authorization, c.AUTHORIZATION_SHA)
    identity = c.owned_identity(REPO, old_index, art)
    current_protected = old_protected.copy(); current_stack = old_stack.copy()
    for row in auth['allowedChanges']:
        current_protected[row['target']] = row['afterSHA256']
        if row['target'] in current_stack:
            current_stack[row['target']] = row['afterSHA256']
    def delta(protected=current_protected, stack=current_stack, allowed=auth['allowedChanges']):
        return c.validate_delta(old_protected, old_stack, art, protected, stack, allowed)
    drift = delta()
    assert (drift['allowedInstalledTargets'], drift['actualChangedFiles'], drift['unchangedAuthorizedTargets']) == (19, 18, 1)
    passed('reviewed18-deltas-plus-PROVENANCE-noop', delta)
    for name, mutate in (
        ('unlisted-protected-hash', lambda d: d.update({'BepInEx/config/LandscapeAnimals.cfg': '0' * 64})),
        ('added-protected-path', lambda d: d.update({'BepInEx/plugins/LandscapeAnimals/unlisted.json': '0' * 64})),
        ('removed-protected-path', lambda d: d.pop(next(iter(d)))),
        ('troop-PNG-drift', lambda d: d.update({next(iter(identity['sourcePNGHashes'])): '0' * 64})),
        ('metadata-drift', lambda d: d.update({next(iter(identity['sourceMetadataHashes'])): '0' * 64})),
        ('target-DLL-drift', lambda d: d.update({next(iter(c.TARGET_HASHES)): '0' * 64})),
        ('authorized-current-hash-drift', lambda d: d.update({auth['allowedChanges'][0]['target']: '0' * 64})),
        ('case-collision', lambda d: d.update({next(iter(d)).upper(): next(iter(d.values()))})),
        ('escaping-path', lambda d: d.update({'../outside.dll': '0' * 64}))):
        altered = current_protected.copy(); mutate(altered)
        refused(name, lambda altered=altered: delta(altered))
    for name, mutate in (
        ('added-native-path', lambda d: d.update({'unlisted.dll': '0' * 64})),
        ('removed-native-path', lambda d: d.pop(next(iter(d)))),
        ('unlisted-native-hash', lambda d: d.update({'UnityPlayer.dll': '0' * 64})),
        ('SE-dependency-hash', lambda d: d.update({'BepInEx/plugins/000shcdese/SHCDESE.dll': '0' * 64}))):
        altered = current_stack.copy(); mutate(altered)
        refused(name, lambda altered=altered: delta(stack=altered))
    refused('omit-reviewed-delta-row', lambda: delta(allowed=auth['allowedChanges'][1:]))
    refused('wrong-authorization-pin', lambda: c.authorization_context(REPO, authorization, '0' * 64))
    refused('current-SHA-without-root', lambda: c.validate_context(original, None, '0' * 64))
    refused('current-root-without-SHA', lambda: c.validate_context(original, out))

    fixture = out / 'metadata-fixture'; fixture.mkdir()
    c.write(fixture / 'protected-inventory.json', current_protected)
    c.write(fixture / 'executable-stack.json', current_stack)
    c.write(fixture / 'drift.json', drift)
    c.write(fixture / 'original-owned-identity.json', identity)
    (fixture / 'reviewed-unowned-stack-delta.json').write_bytes(authorization.read_bytes())
    (fixture / 'source-receipt.json').write_bytes(receipt.read_bytes())
    (fixture / 'journal.jsonl').write_text('{"fixtureOnly":true}\n')
    value = {'schema': c.SCHEMA, 'complete': True, 'game': old_index['game'], 'originalArtBaselineIndexSHA256': c.ORIGINAL_SHA,
        'artCopyFiles': 0, 'sourceAndInventoriesStable': True, 'sourceBindingsBefore': {'fixtureOnly': True}, 'sourceBindingsAfter': {'fixtureOnly': True},
        'executableFiles': len(current_stack), 'protectedFiles': len(current_protected),
        'records': [{'source': p, 'copy': 'stack/' + p, 'sha256': h, 'sourceSha256Before': h, 'sourceSha256After': h,
                     'sourceStatBefore': {'bytes': 1, 'mtimeNs': 1}, 'sourceStatAfter': {'bytes': 1, 'mtimeNs': 1},
                     'stableDuringCopy': True, 'copyMatchesSource': True, 'bytes': 1} for p, h in current_stack.items()]}
    for name, field in (('protected-inventory.json', 'protectedInventorySHA256'), ('executable-stack.json', 'executableStackSHA256'),
                        ('drift.json', 'driftSHA256'), ('original-owned-identity.json', 'originalOwnedIdentitySHA256'),
                        ('reviewed-unowned-stack-delta.json', 'reviewedAuthorizationSHA256'), ('source-receipt.json', 'sourceReceiptSHA256'), ('journal.jsonl', 'journalSHA256')):
        value[field] = c.sha(fixture / name)
    def seal(v=value, state='COMPLETE'):
        c.write(fixture / 'index.json', v)
        digest = c.sha(fixture / 'index.json')
        c.write(fixture / 'capture-state.json', {'schema': 'troop_dds_stack_capture_state/1', 'state': state, 'indexSHA256': digest})
        return digest
    actual_sha, actual_paths = c.sha, c.paths
    def fixture_hash(path):
        path = Path(path)
        if path.is_relative_to(fixture / 'stack'):
            return current_stack[path.relative_to(fixture / 'stack').as_posix()]
        return actual_sha(path)
    def fixture_paths(root):
        return set(current_stack) if root == fixture / 'stack' else actual_paths(root)
    # Only copied-native filesystem/hash boundaries are controlled. The production
    # metadata validator, historical pins, authorization, paths and hashes run intact.
    with mock.patch.object(c, 'sha', fixture_hash), mock.patch.object(c, 'paths', fixture_paths):
        passed('dual-context-metadata-with-controlled-native-boundary', lambda: c.validate_context(original, fixture, seal()))
        for name, field, replacement in (
            ('current-schema', 'schema', 'unexpected/1'), ('current-incomplete', 'complete', False),
            ('current-original-pin', 'originalArtBaselineIndexSHA256', '0' * 64), ('current-game', 'game', 'unexpected'),
            ('current-art-copy', 'artCopyFiles', 1), ('current-source-instability', 'sourceAndInventoriesStable', False),
            ('current-inventory-pin', 'executableStackSHA256', '0' * 64), ('current-journal-pin', 'journalSHA256', '0' * 64),
            ('current-identity-pin', 'originalOwnedIdentitySHA256', '0' * 64), ('current-dependency-count', 'executableFiles', 1)):
            altered = copy.deepcopy(value); altered[field] = replacement
            refused(name, lambda altered=altered: c.validate_context(original, fixture, seal(altered)))
        refused('current-partial-state', lambda: c.validate_context(original, fixture, seal(state='INCOMPLETE')))
        refused('wrong-current-index-SHA', lambda: c.validate_context(original, fixture, '0' * 64))
    refused('real-filesystem-rejects-missing-native-copies', lambda: c.validate_context(original, fixture, seal()))

    source = out / 'tiny-source.bin'; source.write_bytes(b'unchanged original source')
    target = out / 'tiny-copy.bin'
    passed('streamed-stable-copy', lambda: c.stable_copy(source, target, c.sha(source)))
    refused('copy-overwrite', lambda: c.stable_copy(source, target, c.sha(source)))
    refused('copy-wrong-source-pin', lambda: c.stable_copy(source, out / 'refused-copy.bin', '0' * 64))
    first = c.fingerprint(source)
    changed = dict(first, mtimeNs=first['mtimeNs'] + 1)
    with mock.patch.object(c, 'fingerprint', side_effect=[first, changed]):
        refused('copy-source-stat-churn', lambda: c.stable_copy(source, out / 'churn-copy.bin', first['sha256']))
    refused('escaping-relative', lambda: c.within(out, '../escape'))
    refused('rooted-relative', lambda: c.within(out, 'C:/escape'))
    real_dir = out / 'junction-target'; real_dir.mkdir()
    junction = out / 'junction-control'
    result = subprocess.run(['cmd', '/c', 'mklink', '/J', str(junction), str(real_dir)], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    refused('real-junction-raw-ancestry', lambda: c.canonical(junction / 'child'))
    real_dir.rename(out / 'junction-target-preserved')
    refused('real-dangling-junction-ancestry', lambda: c.no_reparse(junction / 'missing'))
    ast.parse((HERE / 'capture_stack.py').read_text()); ast.parse((HERE.parent / 'transform/release.py').read_text())
    after = {str(p): c.sha(p) for p in source_paths}
    assert before == after
    report = {'schema': 'troop_dds_stack_context_controls/1', 'passed': True, 'tests': tests, 'count': len(tests),
              'sourceBefore': before, 'sourceAfter': after, 'sourceUnchanged': True,
              'boundary': 'Controlled copied-native paths/hashes for the positive metadata context only; all filesystem refusal controls real. No live capture, native DLL load, build, install or game action.',
              'fixtureBytes': sum(p.stat().st_size for p in out.rglob('*') if p.is_file() and not p.is_symlink()), 'gameWrites': False}
    c.write(out / 'report.json', report)
    print(json.dumps({'passed': True, 'count': len(tests), 'reportSHA256': c.sha(out / 'report.json')}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', required=True)
    main(parser.parse_args())
