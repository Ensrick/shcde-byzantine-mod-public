"""Proposed fresh continuation support. No production or active-run writes.

The reviewed controller must load these pinned bytes under its existing owned
job, deadline, memory and input-lock envelope. No process or game APIs are used.
The proposal CLI cannot execute this coordinator.
"""
import copy
import hashlib
import json
import stat
import sys
import time
from pathlib import Path
from types import ModuleType
from closed_prefix import (require, read, digest, relative, ref, path_key,
    validate_structure, historical_source_closure, prefix_phase_span,
    checkpoint_rows, import_bound, recompute_page_gate, SOURCE_COMMIT,
    SOURCE8, RECIPE_SHA, COUNTS, NATIVE_GUARD_SHA, NATIVE_REPLAY_GUARD_SHA, FRESH_NATIVE_REPLAY_GUARD_SHA, TRANSACTION_SHA,
    FULL_CAPS_SHA, FRESH_FULL_CAPS_SHA, validate_captured_orchestration, is_dual, validate_dual_authorities, page_authority)
from prefix_ledger import batch_resource_prefix_ledger
from native_reuse import replay_page, continuation_resource_ledger, page_batch_limit
from continuation_ledger import ledger_type
from evidence_capsule import capsule, native_trace_view
from complete_gates import complete_gates
from immutable_inputs import ReadOnlyHistory

SHARED_EXTRA = {'logicalBytes': 32 * 1024 ** 2, 'fileSlots': 3, 'directorySlots': 2}
FINAL_EXTRA = {'logicalBytes': 64 * 1024 ** 2, 'fileSlots': 3, 'directorySlots': 0}


def plus(a, b):
    return {name: a[name] + b[name] for name in ('logicalBytes', 'fileSlots', 'directorySlots')}


def bounds(producer, guard, state, proofs, *, continuation=False):
    result, scopes = {}, {}
    for phase in ('shared_tree', 'checkpoint', 'finalizer'):
        phase_state = dict(state, mapping=producer.read_json(state['named']['mapping'])) if phase == 'shared_tree' else state
        value = producer.resource_phase_bounds(phase, phase_state)
        if continuation and phase in ('shared_tree', 'finalizer'):
            value = plus(value, SHARED_EXTRA if phase == 'shared_tree' else FINAL_EXTRA)
        result[phase, None, None] = value
    for job in state['plan']['jobs']:
        key = job['source_sha256']; width, height = job['physical_dimensions']
        result['job_setup_official', key, None] = producer.resource_phase_bounds('job_setup_official', state, job)
        publication = proofs.get(key, {}).get('publicationSelection')
        result['page_publish', key, None] = producer.resource_phase_bounds('page_publish', state, job, publication=publication)
        count = min(state['recipe']['maximumBlocksPerStage'], width * height // 16)
        contexts = max(1, len(job['paired_original_colour_sha256'])) if job['role'] == 'mask' else 1
        for stage in range(4):
            result['frame_gate', key, stage] = producer.resource_phase_bounds('frame_gate', state, job, stage)
            if stage == 3:
                continue
            for phase in ('fit_stage_open', 'fit_stage_close'):
                result[phase, key, stage] = producer.resource_phase_bounds(phase, state, job, stage)
            scopes[key, stage] = {'role': job['role'], 'maximumRequests': count * contexts,
                'maximumBatches': ((count + 255) // 256) * contexts, 'budget': guard.BUDGETS[stage]}
    return result, scopes


def binding(state):
    resource = state['resource_module']
    return {'sourceCommit': state['recipe']['sourceCommit'], 'recipeSHA256': state['args'].recipe_sha256,
            'sourceBindingsSHA256': resource.binding_hash(state['recipe']['sourceBindings']),
            'fitterBindingSHA256': resource.binding_hash(state['fitter'].identity)}


def historical_state(state, manifest, pins):
    """Exact old recipe/source/BEFORE view; no old input row is rewritten."""
    old = dict(state)
    old['recipe'] = pins.read(manifest['recipe'])
    old['recipe_path'] = Path(manifest['recipe']['path'])
    old['source_paths'] = {name: Path(row['path']) for name, row in manifest['historicalSourceFiles'].items()}
    old['sources'] = Path(manifest['producer']['path']).parent
    old['before'] = pins.read(manifest['oldBefore'])
    old['args'] = copy.copy(state['args'])
    old['args'].source_commit, old['args'].recipe_sha256 = SOURCE_COMMIT, RECIPE_SHA
    old['args'].recipe, old['args'].source_dir = old['recipe_path'], old['sources']
    return old


def authority_view(state, imported):
    return state['historical_state'] if imported else state


def preparation(args, manifest, producer, guard, pins, captured_modules, job_context):
    validate_structure(manifest)
    require(pins.guard is guard and guard.t._codec_closure is pins.active and not pins.closed,
            'same privately owned immutable transaction required')
    # The actual reviewed controller owns limits and loading; this separately
    # typed GO binds the new orchestration instead of relabeling source69 run().
    require(args.execute is True and manifest.get('executionApproved') is True,
            'proposal is false-only until exact root source/control review')
    # Manifest/GO self pins are supplied by the captured outer caller after
    # creation; embedding either one's own raw SHA in itself would be circular.
    require(pins.read(pins.reference(manifest['manifestPath'])) == manifest, 'actual manifest bytes/object join')
    admission = pins.read(pins.reference(manifest['continuationGoPath']))
    require(admission.get('schema') == ('troop_dds_continuation_root_go/2' if is_dual(manifest) else 'troop_dds_continuation_root_go/1')
            and admission.get('executionApproved') is True
            and admission.get('manifestSHA256') == pins.fingerprint(manifest['manifestPath'])
            and admission.get('sourceReviewPassed') is True and admission.get('structuralControlsPassed') is True
            and admission.get('unchangedNativeAndQualityControlsAccepted') is True,
            'genuine separately reviewed continuation admission required')
    require(admission.get('continuationAwareCallerReviewPassed') is True,
            'LAUNCH HOLD: continuation-aware captured caller/index/aggregation review is missing')
    dual = is_dual(manifest)
    fresh = validate_dual_authorities(manifest, admission, pins) if dual else None
    execution_commit = fresh['sourceCommit'] if dual else SOURCE_COMMIT
    recipe_ref = fresh['recipe'] if dual else manifest['recipe']
    source_bindings = fresh['sourceBindings'] if dual else SOURCE8
    producer_ref = fresh['sourceFiles']['corpus_producer.py'] if dual else manifest['producer']
    replay_guard_ref = manifest['nativeReplayGuard'] if dual else manifest['nativeGuard']
    replay_guard_sha = FRESH_NATIVE_REPLAY_GUARD_SHA if dual else NATIVE_GUARD_SHA
    require(args.source_commit == execution_commit and args.recipe_sha256 == recipe_ref['sha256']
            and path_key(args.out) == path_key(manifest['freshOutput'])
            and path_key(args.recipe) == path_key(recipe_ref['path'])
            and path_key(producer.__file__) == path_key(producer_ref['path'])
            and path_key(guard.__file__) == path_key(replay_guard_ref['path']), 'exact new caller/base identities')
    require(pins.fingerprint(producer.__file__) == source_bindings['corpus_producer.py']
            and manifest['nativeGuard']['sha256'] == NATIVE_GUARD_SHA
            and replay_guard_ref['sha256'] == replay_guard_sha
            and pins.fingerprint(guard.__file__) == replay_guard_sha, 'fixed captured module file pins')
    require(path_key(guard.t.__file__) == path_key(manifest['transaction']['path'])
            and manifest['transaction']['sha256'] == TRANSACTION_SHA
            and pins.fingerprint(guard.t.__file__) == TRANSACTION_SHA, 'fixed private transaction source')
    for module, sha in ((producer, source_bindings['corpus_producer.py']),
                        (guard, replay_guard_sha), (guard.t, TRANSACTION_SHA)):
        require(getattr(module, '__capturedSourceSHA256', None) == sha,
                'outer caller must compile the actual pinned captured source bytes')
    require(admission['limits'] == manifest['limits'] and admission['baseSourceCommit'] == SOURCE_COMMIT
            and admission['baseRecipeSHA256'] == RECIPE_SHA, 'unchanged owned controller limits/base authority')
    captured_identity = validate_captured_orchestration(manifest, admission, pins, captured_modules)
    state = producer.preflight(args)
    expected_context = {'caps', 'policy', 'outer_origin', 'clock', 'ordinary_repair'}
    if dual:
        expected_context.add('historical_producer')
    require(type(job_context) is dict and set(job_context) == expected_context,
        'explicit continuation-aware caller job-context interface required')
    caps = job_context['caps']
    caps_sha = FRESH_FULL_CAPS_SHA if dual else FULL_CAPS_SHA
    require(isinstance(caps, ModuleType) and caps.__name__ == 'full_caps'
            and sys.modules.get('full_caps') is caps
            and path_key(caps.__file__) == path_key(manifest['jobAllowanceSource']['path'])
            and pins.fingerprint(caps.__file__) == caps_sha
            and getattr(caps, '__capturedSourceSHA256', None) == caps_sha
            and caps.JobAllowance.__module__ == 'full_caps'
            and caps.JobAllowance.__init__.__globals__ is caps.__dict__
            and caps.validate_operator.__globals__ is caps.__dict__,
            'unchanged captured current JobAllowance authority required')
    policy = caps.validate_operator(job_context['policy'])
    require(policy == state['recipe']['fullExecution'] and policy['jobWorkSeconds'] == 4200
            and policy['executionApproved'] is True and caps.finite(job_context['outer_origin'])
            and job_context['clock'] is time.monotonic and job_context['clock'] is caps.time.monotonic,
            'same approved 4200-second current-job/subject policy and actual clock required')
    require(callable(job_context['ordinary_repair']) and job_context['ordinary_repair'] is producer.repair_job,
            'continuation-aware caller must supply the already single-wrapped ordinary repair')
    state.update(args=args, continuation_manifest=manifest,
                 continuation_manifest_sha=pins.fingerprint(manifest['manifestPath']), pins=pins,
                 continuation_guard=guard, continuation_producer=producer,
                 captured_orchestration_identity=captured_identity, import_job_context=job_context,
                 import_time_closures={})
    require(state['recipe']['sourceBindings'] == source_bindings and state['plan']['counts'] == COUNTS
            and state.get('batch_mode') is True and state['recipe']['treeMode'] == 'copy', 'exact frozen batch conversion')
    if dual:
        old_producer = job_context['historical_producer']
        require(isinstance(old_producer, ModuleType)
                and path_key(old_producer.__file__) == path_key(manifest['producer']['path'])
                and getattr(old_producer, '__capturedSourceSHA256', None) == SOURCE8['corpus_producer.py']
                and old_producer.resource_phase_bounds.__globals__ is old_producer.__dict__
                and {name: path_key(path) for name, path in state['source_paths'].items()}
                    == {name: path_key(row['path']) for name, row in fresh['sourceFiles'].items()},
                'captured actual historical/fresh producer source boundary differs')
        old_state = historical_state(state, manifest, pins)
    else:
        old_producer, old_state = producer, state
    state.update(fresh_authority=fresh, historical_state=old_state, historical_producer=old_producer,
        maximum_batch_records=page_batch_limit(guard, state['recipe'], page_authority(manifest, False)))
    state['historical_source_closure'] = historical_source_closure(manifest, old_state, pins)
    jobs = state['plan']['jobs'][:manifest['prefixJobs']]
    declared = manifest['pageProofs']
    require([row['sourceSHA256'] for row in declared] == [job['source_sha256'] for job in jobs],
            'exact contiguous original-order prefix proof list')
    proofs = {}
    for row, job in zip(declared, jobs):
        expected = Path(manifest['historicalOutput']) / 'jobs' / job['source_sha256'] / 'receipt.json'
        require(path_key(row['proof']['path']) == path_key(expected), 'historical proof path')
        proof = pins.read(row['proof'])
        require(proof.get('passed') is True and proof.get('nativePayloadProof') is True
                and proof['sourceCommit'] == SOURCE_COMMIT and proof['recipeSHA256'] == RECIPE_SHA
                and proof['sourceBindings'] == SOURCE8 and proof['aliases'] == job['aliases'], 'historical page authority')
        grid_path = expected.parent / relative(proof['nativeChoiceGrid']['source'])
        require(pins.fingerprint(grid_path) == proof['nativeChoiceGrid']['sha256'], 'protected historical native grid')
        require(guard.publication_selection_seal(pins.bytes(grid_path), proof['selectedOptions'], job)
                == proof['publicationSelection'], 'actual historical publication seal')
        proofs[job['source_sha256']] = proof
    old_bounds, scopes = bounds(old_producer, guard, old_state, proofs)
    resource = batch_resource_prefix_ledger(guard, Path(manifest['ledger']['path']), old_state['recipe'],
        binding(old_state), old_bounds, scopes, cutoffBytes=manifest['cutoffBytes'], cutoffSHA256=manifest['cutoffSHA256'])
    require(resource['sha256'] == manifest['ledger']['sha256'] and resource['bytes'] == manifest['ledger']['bytes'],
            'whole historical ledger binding')
    checkpoint = pins.read(manifest['checkpoint'])
    require(Path(manifest['checkpoint']['path']).name == 'mapping-checkpoint-' + str(len(jobs)).zfill(4) + '.json',
            'prefix checkpoint ordinal')
    check_rows = checkpoint_rows(state['mapping'], checkpoint, jobs, proofs)
    prefix_phase_span(resource, jobs, proofs)
    expected_old_art = {row['target']: row['newSHA256'] for row in checkpoint['files']}
    converted = {row['source'] for row in checkpoint['files']}
    expected_old_art.update({path: sha for path, sha in state['records'].items() if path not in converted})
    require({name[4:] for name in resource['files'] if name.startswith('art/')} == set(expected_old_art)
            and all(resource['files']['art/' + path]['sha256'] == sha for path, sha in expected_old_art.items()),
            'historical settled checkpoint tree/alias inventory differs')
    descriptor = resource['files'].get(Path(manifest['checkpoint']['path']).name)
    require(descriptor is not None and descriptor['sha256'] == manifest['checkpoint']['sha256']
            and descriptor['bytes'] == manifest['checkpoint']['bytes'], 'checkpoint is not in settled cutoff inventory')
    for row, job in zip(declared, jobs):
        path = 'jobs/' + job['source_sha256'] + '/receipt.json'
        descriptor = resource['files'].get(path)
        require(descriptor is not None and descriptor['sha256'] == row['proof']['sha256']
                and descriptor['bytes'] == row['proof']['bytes'], 'proof is not immutable settled resource member')
        page = proofs[job['source_sha256']]
        candidate_path = 'jobs/' + job['source_sha256'] + '/' + relative(page['candidate']['source'])
        candidate = resource['files'].get(candidate_path)
        width, height = job['physical_dimensions']
        require(candidate is not None and candidate['sha256'] == page['candidate']['sha256']
                and candidate['bytes'] == 148 + width * height,
                'historical candidate lacks exact settled native byte identity')
        for after in check_rows.values():
            if after['oldSHA256'] == job['source_sha256']:
                require(after['corpusRepair']['proofSHA256'] == row['proof']['sha256'], 'checkpoint proof raw hash')
    # A closed prefix may contain many immutable archive/cache files. Their exact
    # bytes must be present and read-locked now; the incomplete tail is excluded.
    retained = {}
    for name, descriptor in resource['files'].items():
        if name == 'RESOURCE_LEDGER.jsonl' or name.startswith('art/'):
            continue
        require(descriptor.get('sha256') is not None and 'mutableStage' not in descriptor, 'mutable historical member')
        path = Path(manifest['historicalOutput']) / relative(name)
        info = path.stat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                and not getattr(info, 'st_file_attributes', 0) & 0xE00, 'historical retained ordinary single-link type')
        require(pins.fingerprint(path) == descriptor['sha256']
                and pins.length(path) == descriptor['bytes'], 'historical member not protected/exact')
        retained[name] = {'path': str(path), 'sha256': descriptor['sha256'], 'bytes': descriptor['bytes']}
    retained['RESOURCE_LEDGER.jsonl'] = manifest['ledger']  # Original bytes, including RED tail, preserved honestly.
    state.update(imported_jobs=jobs, historical_proofs=proofs, historical_resource=resource,
                 historical_checkpoint=checkpoint, historical_rows=check_rows, historical_retained=retained,
                 import_certificates={}, all_proofs=dict(proofs), input_closure=None)
    if 'readOnlyHistoryInput' in manifest:
        state['readonly_history'] = ReadOnlyHistory(pins, manifest, retained)
    state['new_bounds'], state['new_scopes'] = bounds(producer, guard, state, proofs, continuation=True)
    # Admission of the enlarged *new orchestration* control allowance still uses
    # exactly the existing quota, allocation and free/finalizer reserve values.
    policy = state['recipe']['diskPolicy']; raw = state['new_bounds']['shared_tree', None, None]
    upper = state['resource_module'].upper_bound(raw['logicalBytes'], raw['fileSlots'], raw['directorySlots'],
        state['allocation_unit'], policy['directoryEntryReserveBytes'])
    reserved = policy['controlReserveBytes'] + policy['finalizerReserveBytes']
    final_raw = state['new_bounds']['finalizer', None, None]
    final_upper = state['resource_module'].upper_bound(final_raw['logicalBytes'], final_raw['fileSlots'],
        final_raw['directorySlots'], state['allocation_unit'], policy['directoryEntryReserveBytes'])
    require(final_upper['allocatedBytes'] <= policy['finalizerReserveBytes'],
            'unchanged finalizer reserve cannot cover enlarged continuation finalizer')
    require(upper['allocatedBytes'] + reserved <= policy['maximumAdditionalBytes']
            and state['allocation_api'].free(state['output_root']) >= upper['allocatedBytes'] + reserved + policy['reserveBytes'],
            'fresh continuation shared-tree allocation admission refused')
    return state


def stage_control(state, output):
    producer = state['continuation_producer']; manifest = state['continuation_manifest']
    require(state['pins'].length(manifest['manifestPath']) <= 16 * 1024 ** 2, 'manifest retained byte ceiling')
    producer.stage_file(Path(manifest['manifestPath']), output / 'CONTINUATION_MANIFEST.json',
                        state['continuation_manifest_sha'], 'copy')
    producer.write_json(output / 'HISTORICAL_SOURCE_CLOSURE.json', state['historical_source_closure'], 8 * 1024 ** 2)


def new_ledger(state, output):
    Base = ledger_type(state['resource_module'], state['continuation_manifest_sha'])
    class AllocatedContinuationLedger(Base):
        def admit(self, phase, logical, files, directories=0, job=None, stage=None, batch=None):
            if phase in ('shared_tree', 'finalizer'):
                extra = SHARED_EXTRA if phase == 'shared_tree' else FINAL_EXTRA
                logical += extra['logicalBytes']; files += extra['fileSlots']; directories += extra['directorySlots']
            return super().admit(phase, logical, files, directories, job, stage, batch)
    ledger = AllocatedContinuationLedger(output, state['recipe']['diskPolicy'], binding(state), state['allocation_api'])
    ledger.maximum_batch_records = state['maximum_batch_records']
    return ledger


def current_import_work(caps, policy, outer_origin, clock, work, retain):
    """Reuse unchanged JobAllowance once for current import work, with no fits.

    This is post-return admission, just like the existing full job hook; the
    existing root-owned deadline remains the process termination boundary.
    ``work`` includes history copies, verification/quality and ledger settlement.
    ``retain`` stores bounded in-memory diagnostic metadata, never a native PASS.
    """
    require(policy['jobWorkSeconds'] == 4200, 'current import job cap must remain4200')
    start = clock()
    allowance = caps.JobAllowance(policy, outer_origin, start, clock)
    row = {'passed': False, 'jobWorkSecondsLimit': 4200, 'fittingExecuted': False,
           'historicalFitSecondsCharged': False, 'basis': 'current import start through actual settlement',
           'jobStartedMonotonic': start}
    primary = None
    try:
        row['initialAdmission'] = allowance.finish_job()
        value = work(allowance)
        # Mandatory final observation AFTER the import body has settled its
        # actual resource lease. Failure cannot reach the next checkpoint.
        final = allowance.finish_job()
        require(not allowance.records and allowance.spent == 0
                and final['stages'] == [] and final['aggregateFitSeconds'] == 0,
                'imports must not claim or charge historical/current fitting')
        row.update(passed=True, finalAdmission=final)
        return value
    except BaseException as error:
        primary = error
        row['primaryError'] = 'Import work or elapsed admission raised; original exception retained'
        raise
    finally:
        if primary is not None:
            try:
                row['failedWorkFinalAdmission'] = allowance.finish_job()
            except BaseException as error:
                row['finalAdmissionError'] = 'Final elapsed admission raised; original primary exception retained'
                try:
                    BaseException.add_note(primary, 'Import final elapsed admission also failed: ' + row['finalAdmissionError'])
                except BaseException:
                    pass  # Preserve the original work failure even if annotation fails.
        try:
            retain(row)
        except BaseException as error:
            if primary is None:
                raise
            try:
                BaseException.add_note(primary, 'Import allowance metadata retention also failed; original primary exception retained')
            except BaseException:
                pass


def require_retained_copy_closure(row):
    require(type(row) is dict and row['schema'] == 'retained_copy_fresh_held_allocation/2'
            and row['passed'] is True and row['allHandlesClosed'] is True
            and row['postSealPassed'] is True and row['errors'] == []
            and type(row['plannedFiles']) is int and row['plannedFiles'] > 0
            and row['retainedFiles'] == row['plannedFiles']
            and type(row['heldFileAcquisitions']) is int and row['heldFileAcquisitions'] >= row['retainedFiles']
            and type(row['heldDirectoryAcquisitions']) is int and row['heldDirectoryAcquisitions'] > 0
            and type(row['rawCloseHandleResults']) is list
            and len(row['rawCloseHandleResults']) == row['heldFileAcquisitions'] + row['heldDirectoryAcquisitions']
            and all(type(value) is int and value == 1 for value in row['rawCloseHandleResults']),
            'Actual retained-copy acquisition/closure and original final seal required')


def import_job(job, state, output, tree, fitter):
    # Start the common current-job allowance BEFORE any history-copy work or
    # import-bound/capsule construction. Ordinary repair is not wrapped here.
    context = state['import_job_context']
    return current_import_work(context['caps'], context['policy'], context['outer_origin'], context['clock'],
        lambda allowance: _import_job_body(job, state, output, tree, fitter, allowance),
        lambda row: state['import_time_closures'].__setitem__(job['source_sha256'],
            dict(row, **({'retainedCopyAnchor': state['retained_copy_anchor_receipts'][job['source_sha256']]}
                if job['source_sha256'] in state.get('retained_copy_anchor_receipts', {}) else {}))))


def _import_job_body(job, state, output, tree, fitter, allowance):
    producer, guard = state['continuation_producer'], state['continuation_guard']
    manifest = state['continuation_manifest']; key = job['source_sha256']; proof = state['historical_proofs'][key]
    readonly = state.get('readonly_history')
    history = readonly.root if readonly is not None else output / 'history' / manifest['historyId']
    if readonly is not None:
        readonly.check()
    # Copy retained immutable evidence once, charged to the first import_page.
    copies = state['historical_retained'] if not state['import_certificates'] else {}
    bound = import_bound(state, job, copies, producer)
    state['new_bounds']['import_page', key, None] = bound
    state['resource_ledger'].admit('import_page', bound['logicalBytes'], bound['fileSlots'], bound['directorySlots'], job=key)
    if copies and readonly is None:
        anchor = state['resource_ledger'].retained_copy_anchor(copies, history)
        primary = None
        try:
            with anchor:
                for name, row in copies.items():
                    destination = history / relative(name)
                    anchor.prepare_next(destination)
                    producer.stage_file(Path(row['path']), destination, row['sha256'], 'copy')
                    anchor.retain_closed(destination, row['sha256'])
                    state['resource_ledger'].check()
                    allowance.finish_job()
        except BaseException as error:
            primary = error
            raise
        finally:
            try:
                state.setdefault('retained_copy_anchor_receipts', {})[key] = anchor.receipt()
            except BaseException:
                if primary is None:
                    raise
                # Diagnostic retention must not replace the original copy/guard failure.
        require_retained_copy_closure(state['retained_copy_anchor_receipts'][key])
    folder = output / 'imports' / key
    folder.mkdir(parents=True, exist_ok=False)
    historical = history if readonly is not None else Path(manifest['historicalOutput'])
    old_state = state['historical_state']
    selected_authority = page_authority(manifest, True)
    paths, inputs, package = capsule(guard, old_state, historical, state['historical_resource'], proof,
        art_inventory=Path(manifest['artInventory']['path']), before_path=Path(manifest['oldBefore']['path']),
        command_output=Path(manifest['historicalOutput']) if readonly is not None else None, source_authority=selected_authority)
    candidate = historical / 'jobs' / key / proof['candidate']['source']
    item = next(row for row in state['historical_checkpoint']['files'] if row['oldSHA256'] == key)
    replay = replay_page(guard, paths, inputs, package, proof, candidate, item, state['settings'],
        producer.read_json(state['named']['mapping']), state['historical_checkpoint'], old_state['before'],
        native_trace_view(state['historical_resource']), source_authority=selected_authority)
    if not state['import_certificates']:
        evidence = guard.Evidence(paths, inputs, package)
        guard.verify_all_batch_traces(evidence, old_state['recipe'], native_trace_view(state['historical_resource']))
        evidence.close()
    allowance.finish_job()
    gate = recompute_page_gate(producer, state, job, proof, candidate,
        historical / 'jobs' / key / proof['nativeChoiceGrid']['source'], tree, folder / 'frames.jsonl')
    allowance.finish_job()
    raw_proof = 'jobs/' + key + '/receipt.json'
    for alias in job['aliases']:
        row = state['by_path'][alias['context']['source']]
        prior_sha = row['newSHA256']; published = copy.deepcopy(state['historical_rows'][row['source']])
        destination = tree / row['target']
        producer.replace_private_link(tree, history / 'jobs' / key / proof['candidate']['source'], destination,
                                      prior_sha, 'copy')
        row.clear(); row.update(published)
        row['corpusRepair']['proof'] = 'history/' + manifest['historyId'] + '/' + raw_proof
        row['quality'] = state['pipeline'].validate_page(state['baseline'] / row['source'], destination, row['role'])
    before_certificate = allowance.finish_job()
    certificate = {'schema': 'troop_dds_imported_closed_page/2' if is_dual(manifest) else 'troop_dds_imported_closed_page/1', 'passed': True,
        'historicalWholeRunAccepted': False, 'fittingExecutedInContinuation': False,
        'sourceSHA256': key, 'sourceCommit': SOURCE_COMMIT, 'recipeSHA256': RECIPE_SHA,
        'historicalProofSHA256': producer.sha(history / raw_proof), 'candidateSHA256': proof['candidate']['sha256'],
        'historicalLedgerSHA256': manifest['ledger']['sha256'], 'cutoffBytes': manifest['cutoffBytes'],
        'cutoffSHA256': manifest['cutoffSHA256'], 'nativeReplay': replay, 'freshActualQualityGate': gate,
        'freshFrameReportSHA256': producer.sha(folder / 'frames.jsonl'),
        'historicalSourceClosureSHA256': producer.sha(output / 'HISTORICAL_SOURCE_CLOSURE.json'),
        'importLeaseId': state['resource_ledger'].active['leaseId'],
        'currentJobAllowanceBeforeCertificate': before_certificate,
        'currentJobWorkSecondsLimit': 4200, 'elapsedAcceptance': 'PENDING_POST_SETTLEMENT',
        'orchestrationManifestSHA256': state['continuation_manifest_sha']}
    if is_dual(manifest):
        certificate.update(freshAuthority=manifest['freshAuthority'],
            executingSourceCommit=state['recipe']['sourceCommit'], executingRecipeSHA256=state['args'].recipe_sha256,
            baseSourceCommit=SOURCE_COMMIT, baseRecipeSHA256=RECIPE_SHA)
    if readonly is not None:
        certificate.update(readOnlyHistoryInput=readonly.spec_ref, readOnlyHistoryTupleDigest=readonly.tuple_digest,
            readOnlyHistoryState='HELD_PENDING_FINAL_CLOSE', historicalEvidenceOwnedByFreshOutput=False)
    if copies and readonly is None:
        certificate['retainedCopyAnchor'] = state['retained_copy_anchor_receipts'][key]
        require_retained_copy_closure(certificate['retainedCopyAnchor'])
    producer.write_json(folder / 'receipt.json', certificate, 4 * 1024 ** 2)
    allowance.finish_job()
    state['resource_ledger'].settle()
    state['import_certificates'][key] = certificate
    return proof


def validation_snapshot(state, output):
    """Read exact new ledger prefix at the last settled all-job checkpoint."""
    producer, guard = state['continuation_producer'], state['continuation_guard']
    for job in state['plan']['jobs']:
        key = job['source_sha256']; proof = state['all_proofs'][key]
        root = ((state['readonly_history'].root if state.get('readonly_history') is not None
                 else output / 'history' / state['continuation_manifest']['historyId'])
                if key in state['import_certificates'] else output)
        grid = root / 'jobs' / key / relative(proof['nativeChoiceGrid']['source'])
        require(guard.t.codec_stamp(grid, proof['nativeChoiceGrid']['sha256'])[0] == proof['nativeChoiceGrid']['sha256']
                and guard.publication_selection_seal(grid.read_bytes(), proof['selectedOptions'], job)
                    == proof['publicationSelection'], 'actual whole-run publication selection seal')
    state['new_bounds'], scopes = bounds(producer, guard, state, state['all_proofs'], continuation=True)
    for key, certificate in state['import_certificates'].items():
        copies = state['historical_retained'] if key == state['imported_jobs'][0]['source_sha256'] else {}
        job = next(job for job in state['imported_jobs'] if job['source_sha256'] == key)
        state['new_bounds']['import_page', key, None] = import_bound(state, job, copies, producer)
    path = output / 'RESOURCE_LEDGER.jsonl'
    cutoff_bytes = 0; prefix = hashlib.sha256(); cutoff = None
    with path.open('rb') as stream:
        for raw in stream:
            prefix.update(raw); cutoff_bytes += len(raw)
            row = json.loads(raw)
            if row.get('event') == 'settle' and row.get('phase') == 'checkpoint':
                cutoff = {'bytes': cutoff_bytes, 'sha256': prefix.hexdigest()}
    require(cutoff is not None, 'no settled continuation checkpoint')
    resource = continuation_resource_ledger(guard, path, state['recipe'], binding(state),
        state['new_bounds'], scopes, manifest_sha256=state['continuation_manifest_sha'], cutoff=cutoff,
        source_authority=page_authority(state['continuation_manifest'], False))
    prefix_phase_span(resource, state['plan']['jobs'], state['all_proofs'], imports=state['import_certificates'],
        current_recipe=state['recipe'], current_source_authority=page_authority(state['continuation_manifest'], False))
    return resource


def final_native_dispatch(state, output, tree):
    producer, guard = state['continuation_producer'], state['continuation_guard']
    manifest = state['continuation_manifest']
    require(len(state['all_proofs']) == 338 and len(state['import_certificates']) == manifest['prefixJobs'],
            'all338 imported/executed proof coverage')
    require(set(state['import_time_closures']) == set(state['import_certificates'])
            and all(row['passed'] is True for row in state['import_time_closures'].values()),
            'every import requires actual post-settlement current-job elapsed admission')
    closures = {key: row['retainedCopyAnchor'] for key, row in state['import_time_closures'].items()
                if 'retainedCopyAnchor' in row}
    first_key = state['plan']['jobs'][0]['source_sha256']
    readonly = state.get('readonly_history')
    if readonly is None:
        require(set(closures) == {first_key} == set(state.get('retained_copy_anchor_receipts', {}))
                and closures[first_key] == state['retained_copy_anchor_receipts'][first_key]
                == state['import_certificates'][first_key]['retainedCopyAnchor'],
                'Exactly one actual first-import retained-copy closure must remain durably joined')
        require_retained_copy_closure(closures[first_key])
    else:
        require(not closures and not state.get('retained_copy_anchor_receipts')
            and all(row.get('readOnlyHistoryInput') == readonly.spec_ref
                and row.get('readOnlyHistoryTupleDigest') == readonly.tuple_digest
                and row.get('readOnlyHistoryState') == 'HELD_PENDING_FINAL_CLOSE'
                for row in state['import_certificates'].values()),
            'Exact external INPUT lifetime must replace, never impersonate, an owned copy receipt')
        readonly._inventory()
    fresh = validation_snapshot(state, output)
    initial = producer.read_json(state['named']['mapping']); final = producer.read_json(output / 'mapping.json')
    require(final['complete'] is True and len(final['files']) == 983 and len(final['metadata']) == 168,
            'complete native/metadata finalizer scope')
    results = {}
    for job in state['plan']['jobs']:
        key = job['source_sha256']; proof = state['all_proofs'][key]
        imported = key in state['import_certificates']
        origin = (readonly.root if readonly is not None else output / 'history' / manifest['historyId']) if imported else output
        resource = state['historical_resource'] if imported else fresh
        selected_state, selected_authority = authority_view(state, imported), page_authority(manifest, imported)
        paths, inputs, package = capsule(guard, selected_state, origin, resource, proof,
            art_inventory=Path(manifest['artInventory']['path']),
            before_path=origin / 'INPUT_BINDINGS_BEFORE.json',
            command_output=Path(manifest['historicalOutput']) if imported else output, source_authority=selected_authority)
        item = next(row for row in final['files'] if row['oldSHA256'] == key)
        results[key] = replay_page(guard, paths, inputs, package, proof, tree / item['target'], item,
            state['settings'], initial, final, selected_state['before'], native_trace_view(resource),
            source_authority=selected_authority)
        if not imported and not state.get('new_trace_gate_complete'):
            evidence = guard.Evidence(paths, inputs, package)
            evidence.maximum_batch_records = page_batch_limit(guard, state['recipe'], selected_authority)
            guard.verify_all_batch_traces(evidence, state['recipe'], native_trace_view(fresh))
            evidence.close(); state['new_trace_gate_complete'] = True
    # The source69 complete mapping/frame/raw-alpha checks are replayed against
    # actual final reports. The cutoff resource has no invented finalizer rows;
    # these additional immutable outputs are charged to the active finalizer.
    supplemental = producer.read_json(output / 'SUPPLEMENTAL_RECEIPT.json')
    final_outputs = {}
    for name in [*supplemental['frameReports'], 'final-mask-raw-alpha.jsonl']:
        path = output / relative(name)
        final_outputs[name] = path
    last = state['plan']['jobs'][-1]['source_sha256']
    imported = last in state['import_certificates']
    origin = (readonly.root if readonly is not None else output / 'history' / manifest['historyId']) if imported else output
    resource = state['historical_resource'] if imported else fresh
    selected_state, selected_authority = authority_view(state, imported), page_authority(manifest, imported)
    paths, inputs, package = capsule(guard, selected_state, origin, resource, state['all_proofs'][last],
        art_inventory=Path(manifest['artInventory']['path']), before_path=origin / 'INPUT_BINDINGS_BEFORE.json',
        command_output=Path(manifest['historicalOutput']) if imported else output, extra_outputs=final_outputs, source_authority=selected_authority)
    evidence = guard.Evidence(paths, inputs, package)
    complete_gates(guard, evidence, initial, final, state['all_proofs'][last], state['recipe'],
                   {'counts': COUNTS, 'sharedSourceIdentityGroups': 817}, supplemental)
    evidence.close()
    producer.write_json(output / 'CONTINUATION_NATIVE_VALIDATION.json',
        {'schema': 'troop_dds_continuation_native_validation/2' if is_dual(manifest) else 'troop_dds_continuation_native_validation/1', 'passed': True,
         **({'freshAuthority': manifest['freshAuthority'], 'executingSourceCommit': state['recipe']['sourceCommit'],
             'executingRecipeSHA256': state['args'].recipe_sha256} if is_dual(manifest) else {}),
         'historicalWholeRunAccepted': False, 'counts': COUNTS, 'metadataFinalizers': 168,
         'baseSourceCommit': SOURCE_COMMIT, 'baseRecipeSHA256': RECIPE_SHA,
         'orchestrationManifestSHA256': state['continuation_manifest_sha'], 'pages': results,
         'importJobAllowanceClosures': state['import_time_closures'],
         'capturedOrchestrationIdentity': state['captured_orchestration_identity'],
         **({'unchangedFinalizerAndSupplementalExecuted': True} if is_dual(manifest)
            else {'source69FinalizerAndSupplementalExecuted': True})}, 32 * 1024 ** 2)
    # Input/source/retained-payload locks are closed only after all native checks.
    # The original root controller continues to own its independent locks/limits.
    state['input_closure'] = state['pins'].close()
    require(state['input_closure']['passed'] is True
            and all(value == 1 for value in state['input_closure']['closeHandleResults']), 'fresh input handle closure')
    producer.write_json(output / 'CONTINUATION_INPUT_CLOSURE.json', state['input_closure'], 16 * 1024 ** 2)


def terminal_dispatch(state, output, tree, corpus):
    producer, guard = state['continuation_producer'], state['continuation_guard']
    resource = continuation_resource_ledger(guard, output / 'RESOURCE_LEDGER.jsonl', state['recipe'], binding(state),
        state['new_bounds'], state['new_scopes'], manifest_sha256=state['continuation_manifest_sha'],
        source_authority=page_authority(state['continuation_manifest'], False))
    admitted = [value['admit'] for value in resource['leases'].values()]
    prefix_phase_span(resource, state['plan']['jobs'], state['all_proofs'],
                      imports=state['import_certificates'], finalizer=True,
                      current_recipe=state['recipe'], current_source_authority=page_authority(state['continuation_manifest'], False))
    expected_jobs = [job['source_sha256'] for job in state['plan']['jobs']]
    actual_jobs = [row['job'] for row in admitted if row['phase'] in ('import_page', 'job_setup_official')]
    require(actual_jobs == expected_jobs and len([row for row in admitted if row['phase'] == 'checkpoint']) == 338
            and len([row for row in admitted if row['phase'] == 'finalizer']) == 1
            and admitted[-1]['phase'] == 'finalizer', 'new serial complete338 import/execution/finalizer span')
    final = producer.read_json(output / 'mapping.json')
    require(final['complete'] is True and len(final['files']) == 983 and len(final['metadata']) == 168,
            'fresh complete mapping scope')
    audit = producer.read_json(state['named']['registryAudit'])
    metadata = {row['path']: row['sha256'] for key in ('manifests', 'hashInventories') for row in audit[key]}
    metadata.update({row['path']: row['sha256'] for row in audit['heraldryRegistries']
                     if Path(row['path']).name != 'standing-frames.tsv'})
    require(len(metadata) == 168 and {row['source']: row['oldSHA256'] for row in final['metadata']} == metadata
            and all(row['target'] == row['source'] for row in final['metadata']), 'exact original168 metadata finalization')
    groups = {}
    for row in final['files']:
        require(groups.setdefault(row['oldSHA256'], row['newSHA256']) == row['newSHA256'], 'final shared original identity')
    require(len(groups) == 817 and len({row['oldSHA256'] for row in final['files'] if 'corpusRepair' in row}) == 338
            and sum('corpusRepair' in row for row in final['files']) == 407, 'full983/817/338/407 scope')
    expected_art = {row['target']: row['newSHA256'] for row in final['files']}
    converted = {row['source'] for row in final['files']}
    expected_art.update({path: sha for path, sha in state['records'].items() if path not in converted})
    expected_art.update({row['target']: row['newSHA256'] for row in final['metadata']})
    require({name[4:] for name in resource['files'] if name.startswith('art/')} == set(expected_art), 'terminal shared tree set')
    for name, descriptor in resource['files'].items():
        if name == 'RESOURCE_LEDGER.jsonl':
            continue
        require(descriptor['sha256'] is not None and 'mutableStage' not in descriptor, 'terminal mutable member')
        path = output / relative(name)
        info = path.stat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                and not getattr(info, 'st_file_attributes', 0) & 0xE00, 'terminal ordinary single-link output type')
        actual = guard.t.codec_stamp(path, descriptor['sha256'], descriptor['bytes'])
        if name.startswith('art/'):
            require(actual[0] == expected_art[name[4:]], 'terminal native tree bytes')
    require(corpus['counts'] == COUNTS and corpus['allInputBindingsUnchanged'] is True
            and producer.read_json(output / 'INPUT_BINDINGS_BEFORE.json') == producer.read_json(output / 'INPUT_BINDINGS_AFTER.json'),
            'fresh source/tool input closure')
    if is_dual(state['continuation_manifest']):
        corpus.update(freshAuthority=state['fresh_authority'], baseSourceCommit=SOURCE_COMMIT, baseRecipeSHA256=RECIPE_SHA)
    if state.get('readonly_history') is not None:
        corpus.update(readOnlyHistoryInput=state['readonly_history'].spec_ref,
            historicalEvidenceOwnedByFreshOutput=False, portableHistoryPackagingAcceptance='PENDING')
    corpus.update(schema='troop_dds_corpus_continuation_receipt/2' if is_dual(state['continuation_manifest']) else 'troop_dds_corpus_continuation_receipt/1',
        resourceMode='allocated_continuation_stored_traces', historicalWholeRunAccepted=False,
        ordinaryV3Acceptance=False, baseConversionSourceCommit=SOURCE_COMMIT,
        orchestrationManifestSHA256=state['continuation_manifest_sha'],
        orchestrationSources=state['continuation_manifest']['orchestrationSources'],
        importedJobs=len(state['import_certificates']), newlyExecutedJobs=338-len(state['import_certificates']),
        nativeValidationSHA256=producer.sha(output / 'CONTINUATION_NATIVE_VALIDATION.json'),
        sourceClosureSHA256=producer.sha(output / 'CONTINUATION_INPUT_CLOSURE.json'),
        historicalSourceClosureSHA256=producer.sha(output / 'HISTORICAL_SOURCE_CLOSURE.json'),
        releaseAdapterAcceptance='PENDING', installationAcceptance='PENDING')
    return corpus
