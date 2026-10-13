"""Stored-byte controls only: no fitter, codec, game or corpus acceptance."""
import sys
sys.dont_write_bytecode = True
import argparse
import copy
import hashlib
import io
import json
from pathlib import Path
import struct
import shutil
import warnings
import zipfile
import types
import importlib.util
from unittest.mock import patch
import corpus_native_guard as g
import transaction as t

def main(args):
    out = t.canonical_absolute(args.out)
    if out.exists():
        raise RuntimeError('fresh control output required')
    out.mkdir(parents=True)
    sources = (Path(__file__), Path(g.__file__), Path(t.__file__), Path(args.previous_guard), Path(args.resource_source))
    before = {str(path): t.sha(path) for path in sources}
    actual_root = t.canonical_absolute(args.actual_batch)
    names = ('input.jsonl', 'output.jsonl', 'receipt.json', 'worker.log')
    actual_before = {name: g.stamp(actual_root / name) for name in names}
    raw = {name: (actual_root / name).read_bytes() for name in names}
    old = types.ModuleType('exact_previous_raw_consumer'); old.t = t
    old.__file__ = str(Path(args.previous_guard))
    exec(compile(Path(args.previous_guard).read_bytes(), old.__file__, 'exec'), old.__dict__)
    input_rows, output_rows = list(g.byte_lines(raw['input.jsonl'])), list(g.byte_lines(raw['output.jsonl']))
    original_receipt = g.parse_bytes(raw['receipt.json'])
    binding = original_receipt['binding']
    prefix = 'fit-batches/' + actual_root.name
    logical = {name: prefix + '/' + name for name in names}
    command_input = original_receipt['command'][9].replace('\\', '/')
    actual_output_root = command_input[:-len(logical['input.jsonl'])].rstrip('/')
    if not actual_output_root.startswith(g.EXTERNAL + '/conversion/corpus-repairs/'):
        raise RuntimeError('actual original worker output ownership differs')
    recipe = {'schema': 'troop_dds_corpus_repair_recipe/3', 'resourceMode': g.BATCH_RESOURCE_MODE,
              'sourceCommit': '1' * 40, 'sourceBindings': {'declared-control-source': '2' * 64}, 'outputRoot': g.EXTERNAL}
    recipe_path = out / 'recipe.json'; recipe_path.write_text(json.dumps(recipe))
    raw_rows = {name: {'source': logical[name], 'sha256': hashlib.sha256(raw[name]).hexdigest(), 'bytes': len(raw[name])} for name in names}
    spec = importlib.util.spec_from_file_location('actual_frozen_resource_producer', args.resource_source)
    resource = importlib.util.module_from_spec(spec); spec.loader.exec_module(resource)
    class VolumeDouble:
        def unit(self, unused): return 1024 ** 2
        def free(self, unused): return 64 * 1024 ** 3
        def allocated(self, path): return ((path.stat().st_size + 1024 ** 2 - 1) // 1024 ** 2) * 1024 ** 2
    policy = {'reserveBytes': 1024 ** 3, 'temporaryBytes': 128 * 1024 ** 2,
        'maximumAdditionalBytes': 32 * 1024 ** 3, 'finalizerReserveBytes': 1024 ** 3,
        'directoryEntryReserveBytes': 1024 ** 2, 'cacheMaximumBytes': 65536, 'controlReserveBytes': 512 * 1024 ** 2}
    recipe['diskPolicy'] = policy; recipe_path.write_text(json.dumps(recipe))
    bindings = {'sourceCommit': recipe['sourceCommit'], 'recipeSHA256': t.sha(recipe_path),
        'sourceBindingsSHA256': g.resource_digest(recipe['sourceBindings']), 'fitterBindingSHA256': g.resource_digest(binding)}
    owned = out / 'owned-output'; owned.mkdir()
    ledger = resource.BatchLedger(owned, policy, bindings, VolumeDouble())
    job = 'a' * 64; stage = g.BUDGETS.index({key: input_rows[0][key] for key in ('configurations', 'starts', 'iterations')})
    setup = {'logicalBytes': 32 * 1024 ** 2, 'fileSlots': 4, 'directorySlots': 4}
    ledger.admit('job_setup_official', setup['logicalBytes'], 4, 4, job=job)
    cache = owned / ('jobs/' + job + '/owned-options.sqlite'); cache.parent.mkdir(parents=True)
    ledger.settle()
    actual_caps, actual_stage = g.batch_protocol_identity(input_rows[0], input_rows[1:])
    assert actual_stage == stage
    batch_info = dict(actual_caps, index=0)
    scope_bounds = g.batch_upper(policy, 1024 ** 2)
    raw_scope = {key: scope_bounds[key] for key in ('logicalBytes', 'fileSlots', 'directorySlots')}
    ledger.begin_fit_scope(job, stage, actual_caps['role'], actual_caps['recordCount'], 1, g.BUDGETS[stage])
    ledger.admit('fit_stage_open', scope_bounds['logicalBytes'], 5, 1, job=job, stage=stage)
    ledger.open_mutable_cache(cache); ledger.guard_cache_write()
    cache.write_bytes(b'controlled cache bytes, not SQLite'); ledger.settle()
    upper = g.batch_upper(policy, 1024 ** 2, batch_info)
    lease_id = ledger.admit('fit_batch', upper['logicalBytes'], 10, 2, job=job, stage=stage, batch=batch_info)
    batch = owned / prefix; batch.mkdir(parents=True)
    for name, data in raw.items(): (batch / name).write_bytes(data)
    sealed = resource.seal_batch(owned, batch, ledger, {name: len(data) for name, data in raw.items()}, raw_rows)
    ledger.guard_cache_write(); cache.write_bytes(cache.read_bytes() + b' post-return-put'); ledger.settle()
    ledger.admit('fit_stage_close', scope_bounds['logicalBytes'], 5, 1, job=job, stage=stage)
    ledger.guard_cache_write(); ledger.close_mutable_cache(); ledger.settle(); ledger.end_fit_scope(); ledger.finish(True)
    closed = g.batch_resource_ledger(ledger.path, recipe, bindings,
        {('job_setup_official', job, None): setup, ('fit_stage_open', job, stage): raw_scope, ('fit_stage_close', job, stage): raw_scope},
        {(job, stage): {'role': actual_caps['role'], 'maximumRequests': actual_caps['recordCount'], 'maximumBatches': 1, 'budget': g.BUDGETS[stage]}})
    actual_manifest, recovered = resource.read_container(batch / 'traces.zip', sealed['input']['storage'], ledger.bindings, sum(map(len, raw.values())))
    assert recovered == raw
    manifest = {'schema': 'troop_dds_stored_fit_trace_manifest/1', 'complete': True, 'leaseId': lease_id, 'ownerNonce': ledger.bindings['ownerNonce'],
                'sourceCommit': recipe['sourceCommit'], 'recipeSHA256': t.sha(recipe_path),
                'sourceBindingsSHA256': g.resource_digest(recipe['sourceBindings']), 'fitterBindingSHA256': g.resource_digest(binding), 'members': raw_rows}
    request, result = input_rows[1], output_rows[1]
    candidate = result['candidates'][0]; payload = bytes.fromhex(candidate['payloadHex'])
    option = {'fitRequestSHA256': request['id'], 'sourceNativePixelSHA256': result['sourceRGBA_SHA256'],
              'originalAlphaBlockSHA256': [] if request['role'] == 'colour' else [result['pairedAlpha_SHA256']],
              'budget': {key: input_rows[0][key] for key in ('configurations', 'starts', 'iterations')},
              'configuration': [candidate[key] for key in ('mode', 'rotation', 'indexSelector')]}
    checks = []
    def passed(name, action):
        action(); checks.append({'name': name, 'passed': True})
    def refused(name, action):
        try:
            action()
        except (RuntimeError, ValueError, KeyError, TypeError, IndexError, zipfile.BadZipFile, struct.error):
            checks.append({'name': name, 'passed': True, 'expectedRefusal': True})
        else:
            raise AssertionError('accepted negative: ' + name)
    counter = 0
    def capsule(changed_manifest=None, changed_raw=None, extra=None, duplicate=False, compressed=False,
                omitted=None, symlink=False, advanced_version=False, device=False, trailer=False):
        nonlocal counter
        counter += 1
        material = raw if changed_raw is None else changed_raw
        seal = copy.deepcopy(manifest if changed_manifest is None else changed_manifest)
        manifest_raw = resource.json_bytes(seal)
        path = out / ('capsule-' + str(counter) + '.zip')
        unchanged = changed_manifest is None and changed_raw is None and not any((extra, duplicate, compressed, omitted, symlink, advanced_version, device, trailer))
        if unchanged:
            shutil.copyfile(batch / 'traces.zip', path)
        else:
            with warnings.catch_warnings():
                warnings.simplefilter('ignore', UserWarning)
                with zipfile.ZipFile(path, 'x') as archive:
                    for name, data in {**material, 'manifest.json': manifest_raw}.items():
                        if name == omitted:
                            continue
                        entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)); entry.create_system = 3
                        entry.external_attr = (0o120600 if symlink and name == 'input.jsonl' else 0o100600) << 16
                        if device and name == 'input.jsonl': entry.external_attr = 0o020600 << 16
                        if advanced_version: entry.extract_version = entry.create_version = 45
                        entry.compress_type = zipfile.ZIP_DEFLATED if compressed else zipfile.ZIP_STORED
                        archive.writestr(entry, data)
                    if extra:
                        archive.writestr(extra, b'extra')
                    if duplicate:
                        archive.writestr('input.jsonl', material['input.jsonl'])
        if trailer:
            with path.open('ab') as stream: stream.write(b'unbound ignored trailer')
        storage = {'schema': 'troop_dds_stored_fit_trace/1', 'source': prefix + '/traces.zip', 'sha256': t.sha(path),
                   'bytes': path.stat().st_size, 'manifestSHA256': hashlib.sha256(manifest_raw).hexdigest()}
        trace = {'pathBase': 'corpus_output', 'recordId': request['id']}
        for kind in ('input', 'output', 'receipt'):
            name = kind + ('.json' if kind == 'receipt' else '.jsonl')
            trace[kind] = {**raw_rows[name], 'storage': {**storage, 'member': name}}
        package = {'generic': {'recipe': 'recipe', 'outputs': {prefix + '/traces.zip': 'archive'}, 'jobPrefix': 'jobs/' + job,
                   'outputRelativeRoot': actual_output_root[len(g.EXTERNAL) + 1:]}}
        inputs = {'recipe': {'sha256': t.sha(recipe_path)}, 'archive': {'sha256': t.sha(path), 'bytes': path.stat().st_size}}
        evidence = g.Evidence({'recipe': recipe_path, 'archive': path}, inputs, package)
        evidence.resource_cache = closed
        return evidence, {**option, 'fitInputTrace': trace}
    evidence, prepared = capsule()
    refused('actual-retained-raw-consumer-RED-on-explicit-container', lambda: old.check_batch(evidence, prepared, payload, binding))
    seen = []
    original_open = Path.open
    def read_capture(path, *arguments, **keywords):
        seen.append(str(path)); return original_open(path, *arguments, **keywords)
    with patch.object(Path, 'open', read_capture):
        actual = g.check_batch(evidence, prepared, payload, binding)
    assert actual == bytes.fromhex(candidate['decodedNativeRGBAHex'])
    assert set(seen) == {str(recipe_path), str(evidence.paths['archive'])}
    checks.append({'name': 'actual-retained-worker-raw-byte-container-GREEN-no-historical-path-follow', 'passed': True,
                   'records': len(input_rows) - 1, 'unchangedSelectedPayloadSHA256': hashlib.sha256(payload).hexdigest()})
    checks.append({'name': 'actual-producer-lease-seal-settle-footer-consumer-replay', 'passed': True,
                   'ledgerSHA256': closed['sha256'], 'actualProducerManifestEqualsControlledCopy': actual_manifest == manifest})
    all_evidence, _ = capsule()
    g.verify_all_batch_traces(all_evidence, dict(recipe, fitter=binding), closed)
    checks.append({'name': 'actual-common-closure-all-retained-batch-validator-GREEN', 'passed': True,
                   'boundary': 'actual validator over controlled single-scope ledger and real retained raw bytes, not full corpus'})
    for name, changes in (
        ('extra-member', {'extra': 'unexpected.json'}), ('traversing-member', {'extra': '../input.jsonl'}),
        ('duplicate-member', {'duplicate': True}), ('compressed-member', {'compressed': True}),
        ('missing-log', {'omitted': 'worker.log'}), ('symlink-member', {'symlink': True}),
        ('nonregular-device-member', {'device': True}), ('advanced-ZIP64-version-member', {'advanced_version': True}),
        ('archive-trailer', {'trailer': True})):
        ev, changed = capsule(**changes)
        refused(name, lambda ev=ev, changed=changed: g.check_batch(ev, changed, payload, binding))
    for name, change in (
        ('incomplete-seal', lambda m: m.update(complete=False)),
        ('wrong-source-commit', lambda m: m.update(sourceCommit='3' * 40)),
        ('wrong-recipe', lambda m: m.update(recipeSHA256='0' * 64)),
        ('wrong-source-bindings', lambda m: m.update(sourceBindingsSHA256='0' * 64)),
        ('wrong-runtime-build-binding', lambda m: m.update(fitterBindingSHA256='0' * 64)),
        ('wrong-raw-member-SHA', lambda m: m['members']['input.jsonl'].update(sha256='0' * 64)),
        ('wrong-raw-member-length', lambda m: m['members']['input.jsonl'].update(bytes=1)),
        ('wrong-logical-member-path', lambda m: m['members']['input.jsonl'].update(source='other/input.jsonl'))):
        changed_manifest = copy.deepcopy(manifest); change(changed_manifest)
        ev, changed = capsule(changed_manifest=changed_manifest)
        refused(name, lambda ev=ev, changed=changed: g.check_batch(ev, changed, payload, binding))
    for name, change in (
        ('missing-verified-ledger', lambda ev: setattr(ev, 'resource_cache', None)),
        ('unsettled-fit-lease', lambda ev: ev.resource_cache['leases'][lease_id].update(settle=None)),
        ('wrong-fit-job-lease', lambda ev: ev.resource_cache['leases'][lease_id]['admit'].update(job='b' * 64)),
        ('wrong-fit-stage-lease', lambda ev: ev.resource_cache['leases'][lease_id]['admit'].update(stage=2)),
        ('wrong-fit-owner-lease', lambda ev: ev.resource_cache['header']['bindings'].update(ownerNonce='b' * 32)),
        ('uncharged-trace-archive', lambda ev: ev.resource_cache['files'].pop(prefix + '/traces.zip')),
        ('ledger-trace-SHA-substitution', lambda ev: ev.resource_cache['files'][prefix + '/traces.zip'].update(sha256='0' * 64)),
        ('ledger-trace-length-substitution', lambda ev: ev.resource_cache['files'][prefix + '/traces.zip'].update(bytes=1)),
        ('missing-raw-archive-coexistence', lambda ev: ev.resource_cache['leases'][lease_id]['storedTraceSeals'].clear()),
        ('coexisting-raw-SHA-substitution', lambda ev: ev.resource_cache['leases'][lease_id]['storedTraceSeals'][prefix + '/traces.zip']['members']['input.jsonl'].update(sha256='0' * 64))):
        ev, changed = capsule(); ev.resource_cache = copy.deepcopy(closed); change(ev)
        refused(name, lambda ev=ev, changed=changed: g.check_batch(ev, changed, payload, binding))
    for name, change in (
        ('archive-hash-substitution', lambda p: p['fitInputTrace']['input']['storage'].update(sha256='0' * 64)),
        ('manifest-hash-substitution', lambda p: [p['fitInputTrace'][k]['storage'].update(manifestSHA256='0' * 64) for k in ('input', 'output', 'receipt')]),
        ('mixed-raw-storage', lambda p: p['fitInputTrace']['output'].pop('storage')),
        ('wrong-selected-native-payload', lambda p: p.update(configuration=[9, 0, 0]))):
        ev, changed = capsule(); change(changed)
        refused(name, lambda ev=ev, changed=changed: g.check_batch(ev, changed, payload, binding))
    # Re-seal hashes consistently around a missing worker completion footer.
    no_footer = dict(raw); no_footer['output.jsonl'] = b''.join(raw['output.jsonl'].splitlines(keepends=True)[:-1])
    altered_receipt = copy.deepcopy(original_receipt); altered_receipt['outputSHA256'] = hashlib.sha256(no_footer['output.jsonl']).hexdigest()
    no_footer['receipt.json'] = (json.dumps(altered_receipt) + '\n').encode()
    log = g.parse_bytes(raw['worker.log']); log['outputSHA256'] = altered_receipt['outputSHA256']
    no_footer['worker.log'] = (json.dumps(log) + '\n').encode()
    bad_manifest = copy.deepcopy(manifest)
    for name, data in no_footer.items():
        bad_manifest['members'][name].update(sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))
    ev, changed = capsule(changed_manifest=bad_manifest, changed_raw=no_footer)
    for kind in ('input', 'output', 'receipt'):
        leaf = kind + ('.json' if kind == 'receipt' else '.jsonl')
        changed['fitInputTrace'][kind].update(bad_manifest['members'][leaf])
    # This one worker-grammar negative deliberately re-pins the manufactured
    # cache envelope so refusal reaches the missing actual completion footer.
    ev.resource_cache = copy.deepcopy(closed)
    new_identity = {key: changed['fitInputTrace']['input']['storage'][key] for key in ('sha256', 'bytes')}
    ev.resource_cache['files'][prefix + '/traces.zip'].update(new_identity)
    ev.resource_cache['leases'][lease_id]['storedTraceSeals'][prefix + '/traces.zip'] = {'archive': new_identity, 'members': bad_manifest['members']}
    refused('re-pinned-missing-worker-completion-footer', lambda: g.check_batch(ev, changed, payload, binding))
    for name, mutation in (
        ('batch-ordered-request-digest-substituted', lambda c: c['leases'][lease_id]['admit']['batch'].update(requestIdsSHA256='0' * 64)),
        ('batch-input-cap-substituted', lambda c: c['leases'][lease_id]['admit']['batch'].update(inputMaximumBytes=actual_caps['inputMaximumBytes'] + 1)),
        ('batch-output-cap-substituted', lambda c: c['leases'][lease_id]['admit']['batch'].update(outputMaximumBytes=actual_caps['outputMaximumBytes'] + 1)),
        ('batch-record-count-substituted', lambda c: c['leases'][lease_id]['admit']['batch'].update(recordCount=actual_caps['recordCount'] + 1)),
        ('batch-role-substituted', lambda c: c['leases'][lease_id]['admit']['batch'].update(role='mask' if actual_caps['role'] == 'colour' else 'colour')),
        ('batch-source-scope-unended', lambda c: next(iter(c['scopes'].values())).update(ended=False)),
        ('batch-source-cache-unclosed', lambda c: next(iter(c['scopes'].values())).update(closed=False)),
        ('batch-source-budget-substituted', lambda c: next(iter(c['scopes'].values())).update(budget=g.BUDGETS[(stage + 1) % 3])),
    ):
        ev, changed = capsule(); ev.resource_cache = copy.deepcopy(closed); mutation(ev.resource_cache)
        refused(name, lambda ev=ev, changed=changed: g.check_batch(ev, changed, payload, binding))
    assert before == {str(path): t.sha(path) for path in sources}
    assert actual_before == {name: g.stamp(actual_root / name) for name in names}
    report = {'schema': 'troop_dds_stored_trace_consumer_controls/1', 'passed': True, 'count': len(checks), 'checks': checks,
              'sourceInputsBeforeAfterStable': True, 'sourceInputs': before, 'actualHistoricalRawInputs': actual_before,
              'realFitterExecuted': False, 'nativeCodecExecuted': False, 'realGameWrites': False, 'actualCorpusOrPageAccepted': False,
              'boundary': 'Actual retained historical worker input/output/receipt/log bytes losslessly copied into fresh capsules through actual source-pinned producer Ledger/seal_batch plus strict consumer replay; volume free/allocation and recipe/job context are controlled. Unchanged raw worker/native membership only; no fitter/full page/corpus acceptance.'}
    t.write(out / 'receipt.json', report)
    print(json.dumps({'passed': True, 'count': len(checks), 'receipt': str(out / 'receipt.json'), 'sha256': t.sha(out / 'receipt.json')}))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', required=True)
    parser.add_argument('--actual-batch', required=True); parser.add_argument('--previous-guard', required=True)
    parser.add_argument('--resource-source', required=True)
    main(parser.parse_args())
