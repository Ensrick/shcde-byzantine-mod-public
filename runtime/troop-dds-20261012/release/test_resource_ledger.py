"""Actual producer ledger + strict consumer controls; synthetic allocation only."""
import sys
sys.dont_write_bytecode = True
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import types
from unittest.mock import patch
import corpus_native_guard as g
import transaction as t


def main(args):
    out = t.canonical_absolute(args.out)
    if out.exists(): raise RuntimeError('Fresh control output required')
    out.mkdir(parents=True)
    pins = {str(path): t.sha(path) for path in map(Path, (args.resource_source, args.previous_guard,
            __file__, g.__file__, t.__file__))}
    spec = importlib.util.spec_from_file_location('frozen_actual_ledger', args.resource_source)
    resource = importlib.util.module_from_spec(spec); spec.loader.exec_module(resource)
    class Volume:
        def unit(self, unused): return 1024 ** 2
        def free(self, unused): return 64 * 1024 ** 3
        def allocated(self, path): return ((path.stat().st_size + 1024 ** 2 - 1) // 1024 ** 2) * 1024 ** 2
    policy = {'reserveBytes': 1024 ** 3, 'temporaryBytes': 128 * 1024 ** 2,
        'maximumAdditionalBytes': 32 * 1024 ** 3, 'finalizerReserveBytes': 1024 ** 3,
        'directoryEntryReserveBytes': 1024 ** 2, 'cacheMaximumBytes': 65536, 'controlReserveBytes': 512 * 1024 ** 2}
    recipe = {'diskPolicy': policy}
    bindings = {'sourceCommit': '1' * 40, 'recipeSHA256': '2' * 64,
        'sourceBindingsSHA256': '3' * 64, 'fitterBindingSHA256': '4' * 64}
    owned = out / 'owned'; owned.mkdir()
    ledger = resource.Ledger(owned, policy, bindings, Volume())
    bound = {'logicalBytes': 32 * 1024 ** 2, 'fileSlots': 8, 'directorySlots': 3}
    job = 'a' * 64
    keys = [('job_setup_official', job, None), ('fit', job, 0), ('finalizer', None, None)]
    ledger.admit(*('job_setup_official', bound['logicalBytes'], bound['fileSlots'], bound['directorySlots']), job=job)
    cache = owned / 'jobs' / job / 'owned-options.sqlite'; cache.parent.mkdir(parents=True)
    ledger.checkpoint(); ledger.settle()
    ledger.admit('fit', bound['logicalBytes'], bound['fileSlots'], bound['directorySlots'], job=job, stage=0)
    ledger.open_mutable_cache(cache)
    cache.write_bytes(b'controlled mutable bytes, not a SQLite execution')
    ledger.checkpoint()
    cache.write_bytes(cache.read_bytes() + b'grow once')
    ledger.checkpoint(); ledger.close_mutable_cache(); ledger.settle()
    ledger.admit('finalizer', bound['logicalBytes'], bound['fileSlots'], bound['directorySlots'])
    (owned / 'final-report.json').write_text('{"controlled":true}\n')
    ledger.settle(); descriptor = ledger.finish(True)
    expected = {key: bound for key in keys}
    actual = g.resource_ledger(ledger.path, recipe, bindings, expected)
    assert actual['settledLeases'] == 3 and actual['sha256'] == descriptor['sha256']
    assert actual['files']['jobs/' + job + '/owned-options.sqlite']['sha256'] == t.sha(cache)
    checks = [{'name': 'actual-producer-incremental-mutable-close-settle-final-footer-GREEN', 'passed': True}]
    rows = list(g.byte_lines(ledger.path.read_bytes()))
    counter = 0
    def negative(name, mutate, changed_recipe=None, changed_bounds=None):
        nonlocal counter
        counter += 1; changed = copy.deepcopy(rows); mutate(changed)
        path = out / ('negative-' + str(counter) + '.jsonl')
        path.write_bytes(b''.join(resource.json_bytes(row) for row in changed))
        try: g.resource_ledger(path, changed_recipe or recipe, bindings, changed_bounds or expected)
        except (RuntimeError, ValueError, KeyError, TypeError, IndexError):
            checks.append({'name': name, 'passed': True, 'expectedRefusal': True})
        else: raise AssertionError('Accepted negative ' + name)
    def first(event): return next(i for i, row in enumerate(rows) if row['event'] == event)
    admit, observe, settle, opened, closed = map(first, ('admit', 'observe', 'settle', 'mutable_open', 'mutable_close'))
    fit_admit = next(i for i, row in enumerate(rows) if row['event'] == 'admit' and row['phase'] == 'fit')
    mutations = (
        ('missing-footer', lambda r: r.pop()),
        ('extra-after-footer', lambda r: r.append(copy.deepcopy(r[-1]))),
        ('duplicate-sequence', lambda r: r[admit].update(sequence=0)),
        ('wrong-source-binding', lambda r: r[0]['bindings'].update(sourceCommit='5' * 40)),
        ('wrong-policy-digest', lambda r: r[0].update(policySHA256='0' * 64)),
        ('wrong-owner-lease', lambda r: r[admit].update(leaseId='0' * 32 + ':1')),
        ('unknown-phase', lambda r: r[admit].update(phase='unallocated')),
        ('wrong-job', lambda r: r[admit].update(job='b' * 64)),
        ('boolean-stage', lambda r: r[admit].update(stage=False)),
        ('boolean-zero-fit-stage', lambda r: r[fit_admit].update(stage=False)),
        ('undercomputed-raw-upper', lambda r: r[admit]['upperBound'].update(logicalBytes=1)),
        ('undercomputed-cluster-upper', lambda r: r[admit]['upperBound'].update(filePaddingBytes=0)),
        ('undercomputed-entry-upper', lambda r: r[admit]['upperBound'].update(entryReserveBytes=0)),
        ('lost-finalizer-reserve', lambda r: r[admit].update(reservedBytes=0)),
        ('understated-observed-allocation', lambda r: r[admit]['observed'].update(allocatedBytes=0)),
        ('understated-observed-file-count', lambda r: r[admit]['observed'].update(fileCount=0)),
        ('missing-root-directory', lambda r: r[admit]['observed']['inventory']['addedDirectories'].remove('.')),
        ('inventory-traversal', lambda r: r[admit]['observed']['inventory']['changedFiles'].update({'../unexpected': {'bytes': 1, 'allocatedBytes': 1, 'sha256': '0' * 64}})),
        ('inventory-wrong-chain', lambda r: r[observe]['observed']['inventory'].update(previousInventorySHA256='0' * 64)),
        ('inventory-wrong-digest', lambda r: r[admit]['observed']['inventory'].update(inventorySHA256='0' * 64)),
        ('ledger-self-prefix-length', lambda r: r[admit]['observed']['inventory']['changedFiles']['RESOURCE_LEDGER.jsonl'].update(bytes=1)),
        ('ledger-self-prefix-hash', lambda r: r[admit]['observed']['inventory']['changedFiles']['RESOURCE_LEDGER.jsonl'].update(sha256='0' * 64)),
        ('settled-upper-substitution', lambda r: r[settle]['upperBound'].update(logicalBytes=1)),
        ('settlement-RED', lambda r: r[settle].update(passed=False)),
        ('peak-understates-observations', lambda r: r[settle]['peak'].update(allocatedBytes=0)),
        ('peak-reserved-free-depleted', lambda r: r[settle]['peak'].update(freeBytes=policy['reserveBytes'])),
        ('mutable-wrong-job', lambda r: r[opened].update(job='b' * 64)),
        ('mutable-wrong-ceiling', lambda r: r[opened]['files']['jobs/' + job + '/owned-options.sqlite'].update(maximumBytes=1)),
        ('mutable-close-missing-file-ownership', lambda r: r[closed]['files'].pop()),
        ('mutable-close-still-active', lambda r: r[closed].update(event='observe')),
        ('complete-unsettled-count', lambda r: r[-1].update(settledLeases=2)),
        ('complete-active-lease', lambda r: r[-1].update(activeLease='active')),
        ('complete-RED', lambda r: r[-1].update(passed=False)),
    )
    for name, mutate in mutations: negative(name, mutate)
    # No scalar-only snapshot can be treated as ledger proof.
    negative('missing-observed-membership', lambda r: r[admit]['observed'].pop('inventory'))
    lower = dict(recipe, diskPolicy=dict(policy, maximumAdditionalBytes=1024 ** 2))
    negative('independent-quota-refusal', lambda r: None, changed_recipe=lower)
    changed_bounds = dict(expected); changed_bounds[keys[0]] = dict(bound, fileSlots=1)
    negative('independent-stage-slot-refusal', lambda r: None, changed_bounds=changed_bounds)
    # Old raw consumer still rejects the explicit new disk plan contract.
    old = types.ModuleType('previous_exact_guard'); old.t = t
    exec(compile(Path(args.previous_guard).read_bytes(), args.previous_guard, 'exec'), old.__dict__)
    try: old.output_budget({'outputRoot': g.EXTERNAL, 'treeMode': 'copy'}, {'schema': 'troop_dds_corpus_disk_plan/2'})
    except (RuntimeError, KeyError): checks.append({'name': 'old-resource-plan-contract-RED', 'passed': True})
    else: raise AssertionError('Old guard accepted explicit new mode')

    # Actual immutable Windows read-sharing path: initial/final full bytes once,
    # repeat role uses inspect lexical ancestry and full file identities.
    lockfile = out / 'locked-proof.bin'; lockfile.write_bytes(b'exact retained immutable bytes')
    fingerprint = t.sha(lockfile); reads = []
    original_sha = t.sha
    def counted(path): reads.append(str(path)); return original_sha(path)
    with patch.object(t, 'sha', counted):
        with t.codec_immutable_closure():
            for _ in range(8): assert t.codec_stamp(lockfile, fingerprint, lockfile.stat().st_size)[0] == fingerprint
            try: lockfile.write_bytes(b'new bytes')
            except OSError: checks.append({'name': 'held-read-sharing-refuses-byte-write', 'passed': True})
            else: raise AssertionError('Held input was writable')
            for name, sha_value, length in (('changed-role-SHA', '0' * 64, lockfile.stat().st_size),
                    ('changed-role-length', fingerprint, 1)):
                try: t.codec_stamp(lockfile, sha_value, length)
                except RuntimeError: checks.append({'name': name, 'passed': True})
                else: raise AssertionError('Binding substitution accepted')
    assert reads == [str(lockfile), str(lockfile)]
    checks.append({'name': 'eight-uses-only-initial-final-full-byte-reads', 'passed': True})
    assert t._codec_closure is None
    with t.codec_immutable_closure():
        t.codec_stamp(lockfile, fingerprint)
        actual_identity = t.codec_file_identity(lockfile)
        with patch.object(t, 'codec_file_identity', return_value=actual_identity[:3] + (actual_identity[3] + 1,) + actual_identity[4:]):
            try: t.codec_stamp(lockfile, fingerprint)
            except RuntimeError: checks.append({'name': 'reused-path-file-ID-substitution-refused', 'passed': True})
            else: raise AssertionError('Changed file ID accepted')
        actual_lstat = Path.lstat
        def reparse(path, *a, **kw):
            value = actual_lstat(path, *a, **kw)
            return types.SimpleNamespace(st_mode=value.st_mode, st_file_attributes=0x400) if path == lockfile else value
        with patch.object(Path, 'lstat', reparse):
            try: t.codec_stamp(lockfile, fingerprint)
            except RuntimeError: checks.append({'name': 'reused-path-reparse-ancestry-refused', 'passed': True})
            else: raise AssertionError('Reparse reused path accepted')
    try:
        with t.codec_immutable_closure():
            t.codec_stamp(lockfile, fingerprint)
            raise ValueError('controlled parser refusal')
    except ValueError: pass
    lockfile.write_bytes(b'permitted only after failure closure releases handle')
    checks.append({'name': 'failure-final-byte-closure-and-handle-release', 'passed': True})
    oversized = {'sha256': '0' * 64, 'bytes': 1024 ** 3}
    renamed_package = {'generic': {'outputs': {'fit-batches/batch-0/traces.zip': 'renamedArchive'}},
        'namedInputs': {'renamedArchive': dict(oversized, source='evidence/codec/renamed.bin')}}
    hashed = []
    with patch.object(t, 'sha', lambda path: hashed.append(str(path)) or '0' * 64):
        try: g.Evidence({'renamedArchive': lockfile}, renamed_package['namedInputs'], renamed_package)
        except RuntimeError: checks.append({'name': 'actual-Evidence-entry-renamed-oversize-zero-hash-refusal', 'passed': True})
        else: raise AssertionError('Oversized renamed archive reached Evidence stamping')
        try: t.codec_ref(out, dict(oversized, source='traces.zip'))
        except RuntimeError: checks.append({'name': 'actual-codec-ref-oversize-zero-hash-refusal', 'passed': True})
        else: raise AssertionError('Oversized archive reached codec hash')
    assert hashed == []
    common_names = ('recipe', 'initialMapping', 'finalMapping', 'artInventory', 'cohorts', 'diskPlan',
                    'corpusReceipt', 'before', 'after', 'supplemental', 'resourceLedger')
    generic = {key: key for key in common_names}
    generic.update(sources={'corpus_resource.py': 'resourceSource'}, recipeInputs={'baselineIndex': 'baselineIndex'}, outputs={'artifact.bin': 'artifact'})
    roles = {name: {'basis': 'proof-evidence', 'source': 'evidence/codec/' + name,
             'sha256': '1' * 64, 'bytes': 1} for name in (*common_names, 'resourceSource', 'baselineIndex', 'artifact')}
    context = types.SimpleNamespace(generic=generic, inputs=roles, paths={name: out / name for name in roles}, bundle_root=out / 'bundle')
    actual_key = g.common_resource_key(context)
    for name, mutation in (
        ('common-role-SHA-key-substitution', lambda e: e.inputs['artifact'].update(sha256='2' * 64)),
        ('common-role-length-key-substitution', lambda e: e.inputs['artifact'].update(bytes=2)),
        ('common-role-basis-key-substitution', lambda e: e.inputs['artifact'].update(basis='baseline-art')),
        ('common-output-membership-key-substitution', lambda e: e.generic['outputs'].clear()),
        ('common-backing-path-key-substitution', lambda e: e.paths.update(artifact=out / 'unexpected')),
        ('common-bundle-root-key-substitution', lambda e: setattr(e, 'bundle_root', out / 'other-bundle'))):
        changed = copy.deepcopy(context); mutation(changed)
        assert g.common_resource_key(changed) != actual_key
        checks.append({'name': name, 'passed': True, 'boundary': 'actual immutable-common-key function; no fabricated whole-corpus approval'})
    assert pins == {name: t.sha(Path(name)) for name in pins}
    t.write(out / 'receipt.json', {'schema': 'troop_dds_resource_ledger_consumer_controls/1', 'passed': True,
        'count': len(checks), 'checks': checks, 'sourceInputs': pins, 'sourceInputsBeforeAfterStable': True,
        'actualProducerLedgerSHA256': descriptor['sha256'], 'actualFitterExecuted': False,
        'actualWindowsReadSharing': True, 'volumeAllocationAndFreeSpace': 'controlled',
        'fullPageOrCorpusApproved': False, 'realGameWrites': False})
    print(json.dumps({'passed': True, 'count': len(checks), 'sha256': t.sha(out / 'receipt.json')}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', required=True)
    parser.add_argument('--resource-source', required=True); parser.add_argument('--previous-guard', required=True)
    main(parser.parse_args())
