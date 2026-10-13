"""Two focused actual adapter controls; only manufactured records/volume doubles."""
import sys
sys.dont_write_bytecode = True
if sys.flags.optimize != 0:
    raise SystemExit('Portable test assertions require optimization disabled (optimize=0)')
import argparse
import hashlib
import importlib.util
import json
import os
import stat
from pathlib import Path
from unittest.mock import patch


def pin(path):
    with Path(path).open('rb') as stream:
        return {'bytes': Path(path).stat().st_size, 'sha256': hashlib.file_digest(stream, 'sha256').hexdigest()}


BASELINE_SHA256 = '72d998480f5e90b0b6e35fbd34a922496c57f8c65abf48cd23ff54c3da962fb4'
PREVIOUS_PINS = {'corpus_resource.py': 'bdb4fa14a82a20a0526704e59f5acd6fc84bc5c1baf291e7dbf2fb10a8705860',
                 'corpus_producer.py': 'eb442c4645bcf6d13a084b130b1d9621e4555785ea0f1743cebebf242ee2ec46',
                 'corpus_engine.py': '1b51174d60e976b0597ce06a4b0915aecafb4d7e1101939be24935e31b1c57ad'}


def cli_require(value, reason):
    if not value:
        raise ValueError('Portable test input refusal: ' + reason)


def cli_path(path):
    path = Path(path)
    cli_require(path.drive.lower() == 'c:' and '..' not in path.parts, 'owned absolute C path required')
    path = Path(os.path.abspath(path))
    for part in (*reversed(path.parents), path):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        cli_require(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400,
                    'reparse/symlink ancestry refused')
    return path


def cli_pin(path):
    with path.open('rb') as stream:
        return {'bytes': path.stat().st_size, 'sha256': hashlib.file_digest(stream, 'sha256').hexdigest()}


def portable_inputs(args):
    #Validate namespace/identities with stdlib only, before owned or decoder imports.
    source, work = cli_path(args.source_dir), cli_path(args.work_root)
    cli_require(source == cli_path(__file__).parent and source.is_dir(), 'source-dir must equal executed runner parent')
    cli_require(work.name == 'bc7-dds-20261012' and work.parent.name == '_work' and work.is_dir()
                and source.is_relative_to(work), 'captured C work-root/source ownership differs')
    base, previous, output = cli_path(args.baseline), cli_path(args.previous_source), cli_path(args.out)
    namespace = work / 'conversion/resource-batch-controls'
    cli_require(output != namespace and output.is_relative_to(namespace) and not output.exists(),
                'fresh C resource-batch-controls child required')
    cli_require(args.baseline_sha256 == BASELINE_SHA256 and base.is_file()
                and base.is_relative_to(work) and cli_pin(base)['sha256'] == BASELINE_SHA256,
                'exact named external baseline pin required')
    baseline = json.loads(base.read_text())
    cli_require(baseline.get('schema') == 'troop_dds_private_batch_prototype_baseline/1'
                and type(baseline.get('inputs')) is dict and baseline['inputs'], 'baseline schema/input inventory differs')
    before = {str(cli_path(__file__)): cli_pin(cli_path(__file__)), str(base): cli_pin(base)}
    declared = {os.path.normcase(str(cli_path(p))): value for p, value in baseline['inputs'].items()}
    cli_require(len(declared) == len(baseline['inputs']), 'duplicate baseline input path')
    cli_require(previous.is_relative_to(work) and previous.is_dir(), 'named previous-source scope differs')
    for name, expected in PREVIOUS_PINS.items():
        path = previous / name
        cli_require(declared.get(os.path.normcase(str(path))) == expected and path.is_file()
                    and cli_pin(path)['sha256'] == expected, 'exact original reviewed previous-source pin/path differs')
    for raw, expected in baseline['inputs'].items():
        path = cli_path(raw)
        cli_require(path.is_file() and path.is_relative_to(work) and not path.is_relative_to(output)
                    and not output.is_relative_to(path), 'external baseline input namespace/overlap differs')
        value = cli_pin(path)
        cli_require(value['sha256'] == expected, 'external baseline input bytes differ')
        before[str(path)] = value
    for path in source.iterdir():
        if path.is_file():
            path = cli_path(path)
            cli_require(not path.is_relative_to(output) and not output.is_relative_to(path), 'output/source overlap')
            before[str(path)] = cli_pin(path)
    cli_require(not source.is_relative_to(output) and not output.is_relative_to(source)
                and not previous.is_relative_to(output) and not output.is_relative_to(previous), 'output/input overlap')
    args.source_dir, args.work_root, args.baseline, args.previous_source, args.out = source, work, base, previous, output
    return before, baseline


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--previous-source', type=Path, required=True)
    parser.add_argument('--source-dir', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--baseline-sha256', required=True)
    parser.add_argument('--work-root', type=Path, required=True)
    args = parser.parse_args()
    cli_before, baseline = portable_inputs(args)
    source, old = args.source_dir, args.previous_source
    spec = importlib.util.spec_from_file_location('private_legacy_controls_support', source / 'corpus_resource_checks.py')
    support = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(support)
    before = support.before_import(old / 'corpus_resource.py')
    for path, value in cli_before.items():
        cli_require(cli_pin(Path(path)) == value, 'input drift before owned/decoder imports')
        before[path] = value
    sys.path.insert(0, str(source))
    import corpus_producer as producer
    import corpus_resource as resource
    import corpus_producer_checks as prior
    for module in (producer, resource, prior):
        cli_require(cli_path(module.__file__).parent == source, 'imported owned module path differs')
    output = resource.safe(args.out)
    output.mkdir(parents=True)
    cases = []
    for mode in ('original_raw_1', 'reviewed_stage_stored_2'):
        case = output / mode
        case.mkdir()
        fitter = prior.private_replay_fitter(case)
        owned = case / 'owned'
        owned.mkdir()
        fitter.folder = owned / 'fit-batches'
        ledger = None
        if mode == 'reviewed_stage_stored_2':
            ledger = resource.Ledger(owned, support.policy(), support.BINDINGS, support.VolumeDouble())
            fitter.resource_ledger, fitter.resource_module = ledger, resource
            ledger.admit('fit', 32 * 1024 ** 2, 10, 2, 'a' * 64, 0)
        seen = {}
        replay = prior.NoFitThroughputControls()._replay_child(fitter, seen)
        with patch.object(producer.subprocess, 'Popen', side_effect=replay) as child:
            rows = fitter.fit_batch(prior.replay_requests(2, 0, 'mask'))
        assert child.call_count == 1 and len(rows) == 2
        fitter.complete_batch()  #The new engine callback is a no-op on both old modes.
        if ledger is None:
            assert len(list(owned.rglob('input.jsonl'))) == 1
            assert len(list(owned.rglob('output.jsonl'))) == 1
            assert len(list(owned.rglob('receipt.json'))) == 1
            assert len(list(owned.rglob('worker.log'))) == 1
            assert not list(owned.rglob('traces.zip'))
        else:
            assert ledger.active['phase'] == 'fit'
            assert not list(owned.rglob('input.jsonl')) and len(list(owned.rglob('traces.zip'))) == 1
            for row in rows:
                for kind in ('input', 'output', 'receipt'):
                    trace = row['provenance'][kind]
                    manifest, data = resource.read_container(owned / trace['storage']['source'], trace['storage'],
                                                              ledger.bindings, 2 * 64 * 1024 ** 2)
                    assert manifest['schema'] == 'troop_dds_stored_fit_trace_manifest/1'
                    assert hashlib.sha256(data[trace['storage']['member']]).hexdigest() == trace['sha256']
            ledger.settle()
            closed = ledger.finish(True)
            assert set(closed) == {'source', 'sha256', 'bytes', 'settledLeases', 'mode'}
            assert closed['mode'] == 'allocated_stage_stored_traces'
            footer = resource.parse(ledger.path.read_bytes().splitlines()[-1])
            assert footer['schema'] == 'troop_dds_allocated_stage_complete/1'
            assert 'activeStageScopeId' not in footer and 'settledFitBatches' not in footer
        cases.append({'mode': mode, 'passed': True, 'root': str(case), 'workerLaunches': 0,
                      'manufacturedPopenRequests': 1})
    after = {path: pin(path) for path in before}
    report = {'schema': 'troop_dds_private_perbatch_legacy_controls/1', 'passed': before == after,
        'checks': 2, 'cases': cases, 'inputsBefore': before, 'inputsAfter': after,
        'sourceAndDependencyIdentitiesStable': before == after, 'realWorkersInvoked': False,
        'encoderInvoked': False, 'actualAtlasRead': False, 'DWritten': False, 'canonicalEdited': False,
        'boundary': 'Actual copied FastFitter/sealer with manufactured Popen response and explicit VolumeDouble',
        'portableCLI': {'schema': 'troop_dds_explicit_portable_test_cli/1', 'runner': str(cli_path(__file__)),
            'optimize': sys.flags.optimize,
            'sourceDir': str(source), 'baseline': str(args.baseline), 'baselineSHA256': BASELINE_SHA256,
            'previousSource': str(old), 'previousPins': PREVIOUS_PINS, 'workRoot': str(args.work_root),
            'out': str(output), 'argv': sys.argv, 'actualGitExport': False,
            'acceptance': 'normal-layout private source-copy controls'}}
    (output / 'receipt.json').write_bytes(resource.json_bytes(report))
    print(json.dumps({'passed': report['passed'], 'checks': 2, 'sourceAndDependencyIdentitiesStable': before == after}))
    raise SystemExit(0 if report['passed'] else 1)
