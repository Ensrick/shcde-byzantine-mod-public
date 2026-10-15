"""Proposed fresh coordinator, derived explicitly from source69 run().

No production/source69 file is changed. The old run stays RED. The new receipt
uses its own schema. Existing root-owned limits/captured-source loader are still
mandatory; the CLI below has no execution path.
"""
import json
from pathlib import Path
if __name__ == '__main__':
    # Source-only CLI deliberately exits before importing any proposal/helper.
    print(json.dumps({'schema': 'troop_dds_continuation_preparation/1',
        'executionApproved': False, 'sourceOnly': True, 'outputCreated': False,
        'nativeOrDecoderExecuted': False,
        'controllerIntegration': 'LAUNCH_HOLD_CONTINUATION_AWARE_CALLER_REVIEW_REQUIRED',
        'sourceAcceptance': 'PARTIAL_PENDING_ROOT_REVIEW'}))
    raise SystemExit(0)

from coordinator_support import preparation, new_ledger, stage_control, import_job, final_native_dispatch, terminal_dispatch

def _fresh_run(args, manifest, producer, guard, pins, captured_modules, job_context):
    # Existing /1 retains source69. Typed /2 calls the genuine admitted fresh
    # producer/resource; historical proof bodies retain their old source view.
    # Native/math/quality and limits are unchanged in both separately typed routes.
    lexical, sha, read_json = producer.lexical, producer.sha, producer.read_json
    require, write_json = producer.require, producer.write_json
    admit_phase, settle_phase = producer.admit_phase, producer.settle_phase
    disk_gate, stage_file, inside, check = producer.disk_gate, producer.stage_file, producer.inside, producer.check
    resource_phase_bounds = producer.resource_phase_bounds
    final_supplemental_gate = producer.final_supplemental_gate
    state = preparation(args, manifest, producer, guard, pins, captured_modules, job_context)
    state['args'] = args
    if not args.execute:
        print(json.dumps({'schema': 'troop_dds_corpus_repair_preflight/1', 'passed': True,
                          'counts': state['plan']['counts'], 'diskPlan': state['disk_plan'],
                          'outputCreated': False, 'pixelDecoding': False}))
        return 0
    output = state['output']
    output.mkdir(parents=True, exist_ok=False)
    fitter = state['fitter']
    state['resource_ledger'] = None
    receipts, red = [], []
    try:
        if state['resource_mode']:
            resource = state['resource_module']
            state['resource_ledger'] = new_ledger(state, output)
            fitter.resource_ledger, fitter.resource_module = state['resource_ledger'], resource
            fitter.resource_state = state
        admit_phase(state, 'shared_tree')
        write_json(output / 'DISK_PLAN.json', state['disk_plan'])
        write_json(output / 'INPUT_BINDINGS_BEFORE.json', state['before'],
                   state['recipe']['diskPolicy']['controlReserveBytes'] // 4 if state['resource_mode'] else None)
        tree = output / 'art'
        tree.mkdir()
        state['by_path'] = {row['source']: row for row in state['mapping']['files']}
        stage_control(state, output)
        #There is exactly one private tree; the explicit resource mode always copies it.
        converted = set(state['by_path'])
        for relative, fingerprint in state['records'].items():
            if relative in converted:
                continue
            path = lexical(tree / relative)
            path.parent.mkdir(parents=True, exist_ok=True)
            stage_file(inside(state['baseline'], relative), path, fingerprint, state['recipe']['treeMode'])
        for row in state['mapping']['files']:
            path = lexical(tree / row['target'])
            path.parent.mkdir(parents=True, exist_ok=True)
            stage_file(inside(state['root'] / state['recipe']['candidateInput'], row['target']), path,
                       row['newSHA256'], state['recipe']['treeMode'])
        settle_phase(state)
        for job in state['plan']['jobs']:
            disk_gate(output, state['recipe']['diskPolicy'], state['recipe']['diskPolicy']['temporaryBytes'])
            if job['source_sha256'] not in state['historical_proofs']:
                require(producer.repair_job is job_context['ordinary_repair'],
                        'already single-wrapped ordinary repair identity changed')
            receipt = (import_job(job, state, output, tree, fitter)
                       if job['source_sha256'] in state['historical_proofs']
                       else producer.repair_job(job, state, output, tree, fitter))
            if receipt is not None:
                state['all_proofs'][job['source_sha256']] = receipt
            if receipt is None:
                red.append(job['source_sha256'])
            else:
                receipts.append(receipt['candidate']['sha256'])
            # Snapshot remains incomplete until the entire finalizer passes; checkpoint is fresh each time.
            admit_phase(state, 'checkpoint')
            write_json(output / ('mapping-checkpoint-' + str(len(receipts) + len(red)).zfill(4) + '.json'),
                       {**state['mapping'], 'complete': False, 'corpusRepairRedSources': red},
                       resource_phase_bounds('checkpoint', state)['logicalBytes'] if state['resource_mode'] else None)
            settle_phase(state)
        require(not red, 'Corpus has RED source cohorts; complete mapping refused')
        admit_phase(state, 'finalizer')
        groups = {}
        for row in state['mapping']['files']:
            prior = groups.setdefault(row['oldSHA256'], row['newSHA256'])
            require(prior == row['newSHA256'], 'Shared original-source DDS identity diverged')
        # Metadata will be regenerated: first unlink only private links to metadata inode inputs.
        audit = read_json(state['named']['registryAudit'])
        metadata = {r['path']: r['sha256'] for key in ('manifests', 'hashInventories') for r in audit[key]}
        metadata.update({r['path']: r['sha256'] for r in audit['heraldryRegistries'] if Path(r['path']).name != 'standing-frames.tsv'})
        require(len(metadata) == 168, 'Metadata finalization scope differs')
        for relative in metadata:
            target = lexical(tree / relative)
            check(target, metadata[relative])
            target.unlink()
        frames = {}
        for relative in state['records']:
            if relative.endswith('/frames.tsv'):
                bank = relative.rsplit('/', 1)[0]
                pages = {int(Path(r['source']).stem.removeprefix('page')): (r['logicalWidth'], r['logicalHeight'])
                         for r in state['mapping']['files'] if r['source'].rsplit('/', 1)[0] == bank and r['role'] == 'colour'}
                if pages:
                    frames[bank] = state['pipeline'].validate_frames(state['baseline'] / relative, pages)
        scope = {'metadata': metadata, 'censusSha256': sha(state['named']['assetCensus']),
                 'auditSha256': sha(state['named']['registryAudit']), 'baselineIndexSha256': sha(state['named']['baselineIndex'])}
        result = state['pipeline'].finish(state['baseline'], output, None, 'gpu', 32, state['records'],
                                           state['recipe']['encoder'], state['mapping']['files'], scope,
                                           {'corpusRepairRecipeSHA256': args.recipe_sha256}, len(groups), frames)
        require(result['complete'] is True, 'Final mapping not complete')
        supplemental = final_supplemental_gate(state, output, tree)
        fitter.boundary(complete=True)
        for path, expected in state['before'].items():
            check(path, expected)
        require(state['selector'].dependency_inventory() == state['dependencies'], 'Decoder/dependency drift')
        write_json(output / 'INPUT_BINDINGS_AFTER.json', {path: sha(path) for path in state['before']},
                   state['recipe']['diskPolicy']['controlReserveBytes'] // 4 if state['resource_mode'] else None)
        final_native_dispatch(state, output, tree)
        settle_phase(state)
        ledger_binding = state['resource_ledger'].finish(True) if state['resource_mode'] else None
        corpus_receipt = {'schema': ('troop_dds_corpus_repair_receipt/3' if state.get('batch_mode') else
                                   'troop_dds_corpus_repair_receipt/2' if state['resource_mode']
                                     else 'troop_dds_corpus_repair_receipt/1'),
                   'passed': True, 'mappingSHA256': sha(output / 'mapping.json'), 'sourceCommit': args.source_commit,
                   'recipeSHA256': args.recipe_sha256, 'counts': state['plan']['counts'],
                   'sharedSourceIdentityGroups': len(groups), 'allInputBindingsUnchanged': True,
                   'supplementalReceiptSHA256': sha(output / 'SUPPLEMENTAL_RECEIPT.json'),
                   'inputBindingsBeforeSHA256': sha(output / 'INPUT_BINDINGS_BEFORE.json'),
                   'inputBindingsAfterSHA256': sha(output / 'INPUT_BINDINGS_AFTER.json'),
                   'liveAcceptance': 'PENDING'}
        if ledger_binding is not None:
            corpus_receipt.update(resourceMode=state['recipe']['resourceMode'], resourceLedger=ledger_binding)
        corpus_receipt = terminal_dispatch(state, output, tree, corpus_receipt)
        write_json(output / 'CORPUS_RECEIPT.json', corpus_receipt, 1024 ** 2 if state['resource_mode'] else None)
        return 0
    except Exception as error:
        # Preserve an intermediate mapping as explicitly unapproved evidence on any later gate/closure failure.
        mapping_path, unapproved = lexical(output / 'mapping.json'), lexical(output / 'UNAPPROVED_MAPPING.json')
        if mapping_path.is_file():
            require(not unapproved.exists() and mapping_path.is_relative_to(output) and unapproved.is_relative_to(output),
                    'Unexpected failed-mapping retention hazard')
            mapping_path.rename(unapproved)
        ledger_binding, ledger_error = None, None
        if state['resource_mode'] and state['resource_ledger'] is None:
            ledger_error = 'Ledger construction did not complete; partial evidence retained'
        elif state['resource_mode'] and not state['resource_ledger'].closed:
            try:
                ledger_binding = state['resource_ledger'].finish(False)
            except Exception as close_error:
                ledger_error = 'Resource ledger closure raised; original work exception retained'
        write_json(output / 'CORPUS_RED.json', {'schema': 'troop_dds_continuation_red/1',
                   'orchestrationManifestSHA256': state['continuation_manifest_sha'], 'passed': False,
                   'error': 'Continuation work raised; original exception retained', 'sourceCommit': args.source_commit, 'recipeSHA256': args.recipe_sha256,
                   'completedJobs': len(receipts), 'redSources': red, 'completeMappingApproved': False,
                   **({'resourceMode': state['recipe']['resourceMode'], 'resourceLedger': ledger_binding,
                       'resourceLedgerCloseError': ledger_error,
                       'resourceCleanupErrors': state.get('resource_cleanup_errors', [])} if state['resource_mode'] else {})},
                   1024 ** 2 if state['resource_mode'] else None)
        raise


def _cleanup_note(target, prefix, error):
    try:
        BaseException.add_note(target, prefix + repr(error))
    except BaseException:
        pass  # Diagnostics must never replace the actual primary failure.


def coordinate(args, manifest, producer, guard, pins, captured_modules, job_context):
    primary = None
    try:
        return _fresh_run(args, manifest, producer, guard, pins, captured_modules, job_context)
    except BaseException as error:
        primary = error
        raise
    finally:
        closing_error = None
        try:
            result = pins.close()
            if not isinstance(result, dict) or result.get('passed') is not True:
                closing_error = RuntimeError('Continuation input closure failed; success return is refused')
        except BaseException as error:
            closing_error = error
            result = {'schema': 'troop_dds_continuation_input_cleanup_red/1',
                      'passed': False, 'error': 'Input closure raised; original exception object retained'}
        if closing_error is not None:
            # Diagnostics must neither restore return0 nor replace the primary
            # conversion exception. Every failure remains visible to the caller.
            try:
                output = Path(manifest['freshOutput'])
                if output.is_dir():
                    producer.write_json(output / 'CONTINUATION_INPUT_RED.json', result, 16 * 1024 ** 2)
            except BaseException as diagnostic_error:
                _cleanup_note(closing_error, 'Closure RED diagnostic also failed: ', diagnostic_error)
            if primary is None:
                raise closing_error
            _cleanup_note(primary, 'Continuation input cleanup also failed: ', closing_error)
            try:
                for note in getattr(closing_error, '__notes__', ()):
                    BaseException.add_note(primary, note)
            except BaseException:
                pass


