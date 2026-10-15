"""PROPOSAL: pure joins of actual raw parent evidence, never a process launcher.

read_ref must return the exact referenced raw bytes under the consumer's own
closure. This predicate repeats their length/hash checks and does no I/O itself.
Native/quality/resource acceptance remains the separately pinned consumer path.
"""
import copy
import hashlib
import json
import math
import re

SOURCE = '69fdbcf9cc4c522486a9c3aca10edcd774117a95'
RECIPE = 'eabb7d3a02edf7630438cddc0c4c88d4760c1a1c8e5d744f17efd8a31230f19e'
SOURCE8 = {
    'block_codec.py': '895009f4af7698e00c1b283ed222c5f821a8f6a905ba8bf1901a73d2ad424a50',
    'block_select.py': 'a5e10d369e4dba04e3a91acb3b4ed737f8c6744e42ea9df6707bf1fdeed4f568',
    'corpus_engine.py': '92f4f28c94bddb25de728847bb56f222884b1f2dbabf6e5cb00ee71ae8105c43',
    'corpus_producer.py': '7493baea943b8ac8eac18dbc62822a7d53a616255065c234e8c855055b849c07',
    'corpus_repair.py': 'b96e49d20efded9a3beaffec643f8c3db8427d62d0841d40a103a310c7af8cfe',
    'corpus_resource.py': '4c94b4614e1f5dede38b23ad633a89c6d26b5957328d5319294adbdc4e260764',
    'pipeline.py': 'c1b223ba1a96ef3e7250795987875200d0dc26fc34a85507718e7d18ff89cb71',
    'quality.py': '325b16559ba9a57d33f0f078b1391afbe42e03c28a5742ee888d3def029fa492'}
FRESH_SOURCE_COMMIT = '5eb143c79c7dc86dc61fe1a6829447ecdd30d315'  # HOLD: genuine conditional512 commit is not yet admitted.
FRESH_SOURCE8 = {**SOURCE8,
    'corpus_engine.py': '5be6db6e91ef679154e10289dcb0b2ef6c34feda4ccf32cb21822e170827cccb',
    'corpus_producer.py': '324bbe2b9b174154950078ea5177f3453a422200ca1ca6ca28cd6312c8897313',
    'corpus_resource.py': '53573c3ccb1a38110ac5ee5cea43e94b057eca9fb2b8986489c5fe6139a95443'}
FRESH_KEYS = frozenset(('sourceCommit', 'recipe', 'sourceExport', 'sourceBindings', 'sourceFiles'))
CONVERSION_PATH = 'runtime/troop-dds-20261012/conversion/'
COUNTS = {'mapped_paths': 983, 'source_sha_groups': 817, 'failed_source_jobs': 338, 'affected_alias_paths': 407}
ROLES = frozenset(('ownedControllerGo', 'subjectResult', 'corpusReceipt', 'parentMemoryFooter', 'launcherCleanup',
    'supervisorResult', 'supervisorFinalAdmission', 'supervisorCleanup',
    'observerCompletion', 'observerFinalAdmission', 'observerCleanup', 'observerExitObservation'))


def require(value, message):
    if not value:
        raise ValueError('Continuation parent: ' + message)


def finite(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def memory(row, commit, working):
    require(type(row) is dict and all(type(row.get(key)) is int and row[key] > 0 for key in
            ('observedOsPeakCommitBytes', 'observedOsPeakWorkingSetBytes'))
            and row['observedOsPeakCommitBytes'] <= commit
            and row['observedOsPeakWorkingSetBytes'] <= working, 'actual required OS peak is unknown or exceeds unchanged cap')


def parse(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'duplicate evidence JSON key')
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=unique,
        parse_constant=lambda value: require(False, 'nonfinite evidence JSON'))


def reference(row):
    require(type(row) is dict and set(row) == {'path', 'sha256', 'bytes'}
            and type(row['path']) is str and 0 < len(row['path']) <= 32767
            and re.fullmatch('[0-9a-f]{64}', row['sha256'])
            and type(row['bytes']) is int and 0 < row['bytes'] <= 32 * 1024 ** 2,
            'exact bounded raw evidence reference required')
    return row


def load(row, read_ref):
    reference(row)
    raw = read_ref(row)
    require(type(raw) is bytes and len(raw) == row['bytes']
            and hashlib.sha256(raw).hexdigest() == row['sha256'], 'actual raw evidence identity differs')
    return parse(raw)


def closed_audit(audit, scope):
    """Join real acquisitions to their successful actual syscall events."""
    require(audit['schema'] == 'continuation_actual_handle_evidence/1'
            and audit['scope'] == scope
            and audit['passed'] is True and audit['closureComplete'] is True
            and audit['recordingFailed'] is False and audit['errors'] == [], 'actual handle evidence remains RED')
    acquired, closed = audit['acquiredEvents'], audit['closeEvents']
    require(type(acquired) is list and type(closed) is list
            and all(type(audit[key]) is int for key in ('acquiredCount', 'closedCount', 'closeAttemptCount'))
            and audit['acquiredCount'] > 0
            and audit['acquiredCount'] == len(acquired) == audit['closedCount'] == len(closed)
            == audit['closeAttemptCount'] == len(audit['rawCloseHandleResults'])
            and audit['rawCloseHandleResults'] == [event['rawResult'] for event in closed]
            and all(type(value) is int and value == 1 for value in audit['rawCloseHandleResults']),
            'complete actual acquired/closed handle count and raw BOOL vector required')
    ids = [event['id'] for event in acquired]
    require(all(type(value) is int and value > 0 for value in ids)
            and len(set(ids)) == len(ids) and {event['acquisitionId'] for event in closed} == set(ids)
            and len({event['acquisitionId'] for event in closed}) == len(closed), 'handle acquisition/close coverage differs')
    by_id = {event['id']: event for event in acquired}
    for event in closed:
        require(type(event['acquisitionId']) is int, 'typed acquisition id required for actual close')
        before = by_id[event['acquisitionId']]
        require(event['rawResult'] == 1 and type(event['rawResult']) is int
                and event['syscallAttempted'] is True and before['closeAttempted'] is True
                and event['syscallError'] is None and event['handle'] == before['handle']
                and type(before['handle']) is int and before['handle'] > 0
                and type(event['handle']) is int
                and type(before['role']) is str and before['role']
                and type(event['lastError']) is int and event['lastError'] >= 0
                and event['lastErrorApplies'] is False
                and event['role'] == before['role'] and event['path'] == before['path'],
                'actual close event does not join its own acquisition')
        if before['path'] is not None:
            identity = before['beforeIdentity']
            require(type(before['path']) is str and before['path']
                    and type(identity) is list and len(identity) == 7
                    and all(type(value) is int and value >= 0 for value in identity)
                    and identity[5] >= 1 and not identity[6] & 0x400
                    and type(event['afterIdentity']) is list
                    and all(type(value) is int for value in event['afterIdentity'])
                    and identity == event['afterIdentity'],
                    'concrete ordinary input before/end identity required; compression/sparse/hardlinks are allowed')
    return by_id, {event['acquisitionId']: event for event in closed}


def stable_hashes(row, audit):
    before_hashes, after_hashes = row['inputHashesBefore'], row['inputHashesAfter']
    require(type(before_hashes) is dict and before_hashes and before_hashes == after_hashes
            and all(re.fullmatch('[0-9a-f]{64}', value) for value in before_hashes.values()),
            'actual before/end source and tool hashes differ')
    observed = audit['initialHashes']
    locked_paths = {event['path'] for event in audit['acquiredEvents'] if event['path'] is not None}
    require(type(observed) is dict and set(observed) == set(before_hashes)
            and set(before_hashes).issubset(locked_paths)
            and all(item['actualSHA256'] == item['expectedSHA256'] == before_hashes[path]
                    for path, item in observed.items()), 'hash maps must join existing actual checked probes')
    return before_hashes


def closed_popen(popen, audit_rows):
    require(popen['schema'] == 'continuation_popen_handle_close/1' and popen['passed'] is True
            and popen['ownershipTransferred'] is True and popen['pythonHandleDisowned'] is True
            and type(popen['processExitCode']) is int and popen['processExitCode'] == 0
            and type(popen['rawCloseHandleResult']) is int and popen['rawCloseHandleResult'] == 1
            and popen['error'] is None and type(popen['acquisitionId']) is int,
            'actual retained Popen handle transfer/close required')
    acquired, closed = audit_rows
    index = popen['acquisitionId']
    require(index in acquired and index in closed
            and type(popen['detachedHandle']) is int and popen['detachedHandle'] > 0
            and acquired[index]['handle'] == closed[index]['handle'] == popen['detachedHandle']
            and acquired[index]['path'] is None and closed[index]['path'] is None
            and closed[index]['rawResult'] == popen['rawCloseHandleResult']
            and closed[index]['syscallAttempted'] is True,
            'Popen transfer summary must join its own actual acquired/closed handle')


def cleanup(row, role, expected):
    require(row['schema'] == 'private_continuation_owned_cleanup/1' and row['passed'] is True
            and row['role'] == role and row['sourceIdentityMap'] == expected['sourceIdentityMap']
            and row['limits'] == expected['limits'], 'typed actual cleanup source/limit authority differs')
    audit = row['handleAudit']
    audit_rows = closed_audit(audit, role)
    before_hashes = stable_hashes(row, audit)
    timer_ok = row['timerStoppedAndJoined'] is None if role == 'subjectLauncher' else row['timerStoppedAndJoined'] is True
    require(timer_ok and row['deadlineTriggered'] is False
            and finite(row['elapsedThroughCleanupSeconds'])
            and row['elapsedThroughCleanupSeconds'] <= expected['limits']['totalSeconds'],
            'actual cleanup deadline or watchdog settlement failed')
    if role != 'subjectLauncher':
        quiet, popen = row['ownedJobQuiescence'], row['popenHandleClose']
        require(quiet['passed'] is True and type(quiet['observedActiveProcesses']) is int
                and quiet['observedActiveProcesses'] == 0
                and type(quiet['queries']) is int and quiet['queries'] > 0,
                'positive retained-owned-job quiescence required')
        closed_popen(popen, audit_rows)
    return before_hashes


def fresh_authority(expected, read_ref):
    """Validate only independently admitted fresh authority; no I/O or self-choice.

    The consumer must extend its held read_ref inventory by the exact admitted
    sourceExport receipt. Source file bytes are joined later to actual actor
    before/end reads; this pure predicate does not open source files.
    """
    fresh = expected.get('freshAuthority')
    require(type(fresh) is dict and set(fresh) == FRESH_KEYS,
            'exact independently admitted fresh authority required for /2')
    source_commit = fresh['sourceCommit']
    require(type(source_commit) is str and re.fullmatch('[0-9a-f]{40}', source_commit)
            and source_commit == FRESH_SOURCE_COMMIT
            and expected['sourceCommit'] == source_commit,
            'fresh source commit must match the exact genuine committed successor')
    for name in ('recipe', 'sourceExport'):
        reference(fresh[name])
    require(fresh['recipe']['sha256'] == expected['recipeSHA256']
            and fresh['recipe']['sha256'] != RECIPE,
            'fresh recipe must match its independent nonhistorical raw pin')
    bindings, files = fresh['sourceBindings'], fresh['sourceFiles']
    require(type(bindings) is dict and set(bindings) == set(SOURCE8)
            and all(type(pin) is str and re.fullmatch('[0-9a-f]{64}', pin) for pin in bindings.values())
            and bindings == FRESH_SOURCE8
            and type(files) is dict and set(files) == set(SOURCE8),
            'fresh source8 must match exact reviewed engine/producer/resource and unchanged five roles')
    refs = [fresh['recipe'], fresh['sourceExport']]
    for name, row in files.items():
        reference(row)
        require(row['sha256'] == bindings[name]
                and row['path'].replace('\\', '/').endswith('/' + CONVERSION_PATH + name),
                'fresh source file must join its exact conversion role and admitted raw pin')
        refs.append(row)
    require(len({row['path'].replace('\\', '/').casefold() for row in refs}) == len(refs),
            'fresh source/recipe/export reference paths must be distinct')
    exported = load(fresh['sourceExport'], read_ref)
    require(type(exported) is dict and exported.get('schema') == 'troop_dds_committed_source_export/1'
            and exported.get('sourceCommit') == source_commit
            and type(exported.get('sourceBindings')) is dict
            and all(exported['sourceBindings'].get(CONVERSION_PATH + name) == pin
                    for name, pin in bindings.items()),
            'actual raw committed export must bind the fresh commit and all eight source roles')
    return fresh


def dual_identity(row, fresh):
    require(row.get('baseSourceCommit') == SOURCE and row.get('baseRecipeSHA256') == RECIPE
            and row.get('freshAuthority') == fresh,
            'typed /2 evidence must retain historical base and exact independently admitted fresh authority')


def validate_parent(certificate, expected, read_ref):
    """Validate actual closed evidence; constructing an instance is not approval."""
    require(type(certificate) is dict and type(expected) is dict,
            'typed certificate and external consumer authority required')
    if ('freshAuthority' in expected or 'freshAuthority' in certificate
            or certificate.get('schema') == 'private_continuation_parent_closure/2'):
        require(certificate.get('schema') == 'private_continuation_parent_closure/2',
                'fresh authority cannot downgrade to the historical /1 parent route')
        fresh = fresh_authority(expected, read_ref)
        dual_identity(certificate, fresh)
        return _validate_parent_for_authority(certificate, expected, read_ref,
            fresh['sourceCommit'], fresh['recipe']['sha256'], '2', fresh)
    return _validate_parent_for_authority(certificate, expected, read_ref, SOURCE, RECIPE, '1', None)


def _validate_parent_for_authority(certificate, expected, read_ref, source_commit, recipe_sha, version, fresh):
    """Shared actual closure predicates; /1 remains bound to literal historical identity."""
    require(expected['sourceCommit'] == source_commit and expected['recipeSHA256'] == recipe_sha
            and expected['counts'] == COUNTS
            and type(expected['importedSourceOrder']) is list
            and type(expected['newlyExecutedSourceOrder']) is list
            and 1 <= len(expected['importedSourceOrder']) <= 338
            and len(expected['importedSourceOrder']) + len(expected['newlyExecutedSourceOrder']) == 338
            and len(set(expected['importedSourceOrder'] + expected['newlyExecutedSourceOrder'])) == 338
            and all(type(value) is str and re.fullmatch('[0-9a-f]{64}', value)
                    for value in expected['importedSourceOrder'] + expected['newlyExecutedSourceOrder']),
            'consumer authority must come from separately pinned base manifest/recipe/plan')
    require(certificate['schema'] == 'private_continuation_parent_closure/' + version
            and certificate['passed'] is True and certificate['sourceCommit'] == source_commit
            and certificate['recipeSHA256'] == recipe_sha
            and certificate['orchestrationManifestSHA256'] == expected['orchestrationManifestSHA256']
            and certificate['limits'] == expected['limits']
            and certificate['historicalWholeRunAccepted'] is False and certificate['ordinaryV3Acceptance'] is False,
            'new typed parent authority required; ordinary /3 is never relabeled')
    refs = certificate['rawEvidence']
    require(type(refs) is dict and set(refs) == ROLES
            and ('rawEvidence' not in expected or refs == expected['rawEvidence'])
            and len({row['path'].replace('\\', '/').casefold() for row in refs.values()}) == len(ROLES),
            'exact twelve distinct held raw evidence roles required')
    docs = {name: load(row, read_ref) for name, row in refs.items()}
    owned_go = docs['ownedControllerGo']
    require(refs['ownedControllerGo']['sha256'] == expected['ownedControllerGoSHA256']
            and owned_go['schema'] == 'private_continuation_owned_controller_go/' + version
            and owned_go['executionApproved'] is True and owned_go['continuationExecutionApproved'] is True
            and owned_go['sourceCommit'] == source_commit and owned_go['limits'] == expected['limits']
            and owned_go['continuationController']['orchestrationManifestSHA256'] == expected['orchestrationManifestSHA256']
            and owned_go['continuationController']['manifest'] == reference(expected['orchestrationManifestRef'])
            and owned_go['continuationController']['admission'] == reference(expected['continuationAdmissionRef'])
            and expected['orchestrationManifestRef']['sha256'] == expected['orchestrationManifestSHA256']
            and owned_go['recipe']['sha256'] == recipe_sha,
            'execution source map must join the separately pinned approved owned-controller GO')
    if fresh is not None:
        dual_identity(owned_go, fresh)
        require(owned_go['continuationController'].get('freshAuthority') == fresh
                and owned_go['recipe'] == fresh['recipe']
                and all(owned_go['pins'].get(row['path']) == row['sha256']
                        for row in [fresh['recipe'], fresh['sourceExport'], *fresh['sourceFiles'].values()]),
                'fresh authority and every raw reference must join the separately pinned owned GO')
    source_map = owned_go['continuationController']['sourceIdentityMap']
    observer_sha = owned_go['observer']['sha256']
    entry_ref = owned_go['continuationController']['durableEntry']
    require(type(source_map) is dict and source_map
            and all(type(path) is str and path and type(pin) is str
                    and re.fullmatch('[0-9a-f]{64}', pin) and owned_go['pins'].get(path) == pin
                    for path, pin in source_map.items())
            and source_map.get(owned_go['observer']['path']) == observer_sha
            and certificate['sourceIdentityMap'] == source_map
            and ('sourceIdentityMap' not in expected or expected['sourceIdentityMap'] == source_map)
            and ('observerSourceSHA256' not in expected or expected['observerSourceSHA256'] == observer_sha),
            'source map and observer identity must derive from the hash-matched external GO')
    if fresh is not None:
        require(all(source_map.get(row['path']) == row['sha256'] for row in fresh['sourceFiles'].values()),
                'all eight admitted fresh source paths must join actual actor source identity closure')
    require(type(entry_ref) is dict and set(entry_ref) == {'path', 'sha256', 'bytes'}
            and type(entry_ref['path']) is str and entry_ref['path']
            and type(entry_ref['sha256']) is str and re.fullmatch('[0-9a-f]{64}', entry_ref['sha256'])
            and type(entry_ref['bytes']) is int and entry_ref['bytes'] > 0
            and source_map.get(entry_ref['path']) == entry_ref['sha256']
            and owned_go['pins'].get(entry_ref['path']) == entry_ref['sha256'],
            'designated durable entry identity must join external GO pins and source map')
    expected = dict(expected, sourceIdentityMap=source_map, observerSourceSHA256=observer_sha,
                    durableEntry=entry_ref)
    subject, corpus, footer = (docs[name] for name in ('subjectResult', 'corpusReceipt', 'parentMemoryFooter'))
    require(subject['schema'] == 'private_continuation_corpus_subject_result/' + version and subject['passed'] is True
            and subject['fullFreshProducerRun'] is False and subject['fullContinuationCoordinatorRun'] is True
            and subject['resumed'] is True and subject['historicalWholeRunAccepted'] is False
            and subject['ordinaryV3Acceptance'] is False and subject['sourceCommit'] == source_commit
            and subject['recipeSHA256'] == recipe_sha
            and subject['orchestrationManifestSHA256'] == expected['orchestrationManifestSHA256'],
            'actual typed subject result differs')
    if fresh is not None:
        dual_identity(subject, fresh)
        dual_identity(corpus, fresh)
        require(corpus.get('baseConversionSourceCommit') == SOURCE,
                'fresh corpus must retain its literal historical conversion origin')
    seams = subject['callSeams']
    require(seams['schema'] == 'private_continuation_corpus_call_seams/1' and seams['passed'] is True
            and seams['importedSourceOrder'] == expected['importedSourceOrder']
            and seams['newlyExecutedSourceOrder'] == expected['newlyExecutedSourceOrder']
            and len(set(seams['importedSourceOrder'] + seams['newlyExecutedSourceOrder'])) == 338
            and seams['completedJobs'] == 338 and seams['failedImports'] == seams['failedNewJobs'] == 0
            and seams['importedJobs'] == len(expected['importedSourceOrder'])
            and seams['newlyExecutedJobs'] == len(expected['newlyExecutedSourceOrder'])
            and seams['rows']['jobRows'] == 338 and seams['rows']['terminalRows'] == 1
            and seams['rows']['errors'] == [] and seams['errors'] == [], 'typed338 import/execution closure differs')
    require(corpus['schema'] == 'troop_dds_corpus_continuation_receipt/' + version and corpus['passed'] is True
            and corpus['sourceCommit'] == source_commit and corpus['recipeSHA256'] == recipe_sha
            and corpus['orchestrationManifestSHA256'] == expected['orchestrationManifestSHA256']
            and corpus['counts'] == expected['counts'] and corpus['sharedSourceIdentityGroups'] == 817
            and corpus['historicalWholeRunAccepted'] is False and corpus['ordinaryV3Acceptance'] is False
            and corpus['importedJobs'] == seams['importedJobs'] and corpus['newlyExecutedJobs'] == seams['newlyExecutedJobs'],
            'raw subject/corpus join differs')
    require(footer['schema'] == 'private_full_corpus_parent_memory_footer/1' and footer['passed'] is True
            and footer['recipeSHA256'] == recipe_sha
            and footer['parentFinalMemoryStatus'] == 'MEASURED_THROUGH_SUBSTANTIVE_TAIL_BEFORE_FOOTER'
            and footer['postSampleFooterAndProcessExitPeak'] == 'UNKNOWN', 'genuine unchanged wrapper memory footer required')
    supervisor, completion = docs['supervisorResult'], docs['observerCompletion']
    require(supervisor['passed'] is True and supervisor['closureComplete'] is True
            and supervisor['subjectObservedExit'] is True and supervisor['finalCounterError'] is None
            and supervisor['finalClosureError'] is None and supervisor['deadlineTriggered'] is False
            and docs['supervisorFinalAdmission']['passed'] is True
            and completion['passed'] is True and completion['observedSupervisorExit'] is True
            and completion['supervisorExitCode'] == 0 and completion['deadlineTriggered'] is False
            and completion['finalCounterErrors'] == [] and completion['membershipErrors'] == {}
            and docs['observerFinalAdmission']['passed'] is True, 'actual supervisor/observer runtime closure remains RED')
    limits = expected['limits']
    memory(footer['wrapperMemoryFinal'], limits['subjectPeakCommitBytes'], limits['subjectPeakWorkingSetBytes'])
    memory(supervisor['subjectKernelPeakAfterExit'], limits['subjectPeakCommitBytes'], limits['subjectPeakWorkingSetBytes'])
    memory(completion['supervisorKernelPeakAfterActualExit'], limits['supervisorPeakCommitBytes'], limits['supervisorPeakWorkingSetBytes'])
    require(type(supervisor['ownedJobCommitPeak']['peakOwnedJobCommitBytes']) is int
            and supervisor['ownedJobCommitPeak']['peakOwnedJobCommitBytes'] > 0
            and supervisor['ownedJobCommitPeak']['peakOwnedJobCommitBytes'] <= limits['ownedJobCommitLimitBytes']
            and type(completion['outerOwnedJobCommitPeak']['peakOwnedJobCommitBytes']) is int
            and completion['outerOwnedJobCommitPeak']['peakOwnedJobCommitBytes'] > 0
            and completion['outerOwnedJobCommitPeak']['peakOwnedJobCommitBytes'] <= limits['ownedJobCommitLimitBytes']
            and finite(docs['supervisorFinalAdmission']['elapsedSeconds'])
            and docs['supervisorFinalAdmission']['elapsedSeconds'] <= limits['totalSeconds']
            and finite(docs['observerFinalAdmission']['elapsedSeconds'])
            and docs['observerFinalAdmission']['elapsedSeconds'] <= limits['totalSeconds'],
            'unchanged owned job memory or actual final deadline admission failed')
    observed = {}
    for name, role in (('launcherCleanup', 'subjectLauncher'), ('supervisorCleanup', 'supervisor'), ('observerCleanup', 'observer')):
        for path, pin in cleanup(docs[name], role, expected).items():
            require(path not in observed or observed[path] == pin, 'overlapping actor hashes differ')
            observed[path] = pin
    exited = docs['observerExitObservation']
    entry_rows = closed_audit(exited['handleAudit'], 'durableEntry')
    entry_hashes = stable_hashes(exited, exited['handleAudit'])
    closed_popen(exited['popenHandleClose'], entry_rows)
    require(exited['schema'] == 'private_continuation_observer_exit/1' and exited['passed'] is True
            and exited['observerObservedExit'] is True
            and type(exited['observerExitCode']) is int and exited['observerExitCode'] == 0
            and exited['retainedOwnedPopenHandle'] is True and type(exited['rawCloseHandleResult']) is int
            and exited['rawCloseHandleResult'] == 1
            and exited['rawCloseHandleResult'] == exited['popenHandleClose']['rawCloseHandleResult']
            and exited['observerSourceSHA256'] == expected['observerSourceSHA256']
            and exited['ownedControllerGoSHA256'] == expected['ownedControllerGoSHA256']
            and exited['error'] is None and exited['cleanupErrors'] == []
            and exited['stdoutClosed'] is True and exited['foreignProcessActions'] is False
            and exited['observerRuntimeLimits'] == expected['limits']
            and exited['durableEntryOwnLaterExitAndMemory'] == 'UNKNOWN_TRUSTED_BOOTSTRAP_OUTSIDE_OBSERVER_ENVELOPE'
            and exited['entrySourcePath'] == expected['durableEntry']['path']
            and exited['entrySourceSHA256'] == expected['durableEntry']['sha256']
            and entry_hashes.get(expected['durableEntry']['path']) == expected['durableEntry']['sha256']
            and finite(exited['elapsedThroughActualExitAndCloseSeconds'])
            and exited['elapsedThroughActualExitAndCloseSeconds'] <= expected['limits']['totalSeconds'],
            'externally observed actual observer zero exit and retained handle close required')
    for path, pin in entry_hashes.items():
        require(path not in observed or observed[path] == pin, 'overlapping entry/actor hashes differ')
        observed[path] = pin
    require(all(observed.get(path) == pin for path, pin in expected['sourceIdentityMap'].items()),
            'all admitted execution source bytes must join actual actor/entry before/end reads')
    result = {'schema': 'private_continuation_parent_validation/' + version, 'passed': True,
        'rawEvidenceRoles': sorted(ROLES), 'sourceCommit': source_commit, 'recipeSHA256': recipe_sha,
        'orchestrationManifestSHA256': expected['orchestrationManifestSHA256'],
        'actualOuterHandleClosureAccepted': True, 'actualOwnedQuiescenceAccepted': True,
        'actualObserverZeroExitAccepted': True, 'historicalWholeRunAccepted': False,
        'durableEntryOwnLaterExitAndMemory': 'UNKNOWN_TRUSTED_BOOTSTRAP_OUTSIDE_OBSERVER_ENVELOPE',
        'ordinaryV3Acceptance': False, 'nativeQualityAndResourceAcceptance': 'SEPARATE_REQUIRED_GATES',
        'releaseInstallationAndLiveAcceptance': 'PENDING'}

    if fresh is not None:
        result.update(baseSourceCommit=SOURCE, baseRecipeSHA256=RECIPE,
                      freshAuthority=copy.deepcopy(fresh))
    return result


def compose_parent(raw_refs, expected, read_ref):
    """Pure post-closure composition; no I/O, launch, or manufactured instance.

    The root calls this separately after actual actor and observer closure.
    Its read_ref admits the consumer's exact held raw role inventory and, for
    /2 only, the independently admitted raw committed source-export receipt.
    The candidate is returned only after validate_parent accepts all twelve
    actual raw documents and externally admitted manifest/recipe/GO authority.
    """
    require(type(raw_refs) is dict and set(raw_refs) == ROLES
            and raw_refs['ownedControllerGo']['sha256'] == expected['ownedControllerGoSHA256'],
            'composer requires exact twelve held refs and external GO authority')
    owned_go = load(raw_refs['ownedControllerGo'], read_ref)
    version = '2' if 'freshAuthority' in expected else '1'
    candidate = {'schema': 'private_continuation_parent_closure/' + version, 'passed': True,
        'sourceCommit': expected['sourceCommit'], 'recipeSHA256': expected['recipeSHA256'],
        'orchestrationManifestSHA256': expected['orchestrationManifestSHA256'],
        'limits': copy.deepcopy(expected['limits']),
        'sourceIdentityMap': copy.deepcopy(owned_go['continuationController']['sourceIdentityMap']),
        'rawEvidence': copy.deepcopy(raw_refs), 'historicalWholeRunAccepted': False,
        'ordinaryV3Acceptance': False}
    if version == '2':
        candidate.update(baseSourceCommit=SOURCE, baseRecipeSHA256=RECIPE,
                         freshAuthority=copy.deepcopy(expected['freshAuthority']))
    validate_parent(candidate, expected, read_ref)
    return candidate
