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


def validate_parent(certificate, expected, read_ref):
    """Validate actual closed evidence; constructing an instance is not approval."""
    require(expected['sourceCommit'] == SOURCE and expected['recipeSHA256'] == RECIPE
            and expected['counts'] == COUNTS
            and type(expected['importedSourceOrder']) is list
            and type(expected['newlyExecutedSourceOrder']) is list
            and 1 <= len(expected['importedSourceOrder']) <= 338
            and len(expected['importedSourceOrder']) + len(expected['newlyExecutedSourceOrder']) == 338
            and len(set(expected['importedSourceOrder'] + expected['newlyExecutedSourceOrder'])) == 338
            and all(type(value) is str and re.fullmatch('[0-9a-f]{64}', value)
                    for value in expected['importedSourceOrder'] + expected['newlyExecutedSourceOrder']),
            'consumer authority must come from separately pinned base manifest/recipe/plan')
    require(certificate['schema'] == 'private_continuation_parent_closure/1'
            and certificate['passed'] is True and certificate['sourceCommit'] == SOURCE
            and certificate['recipeSHA256'] == RECIPE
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
            and owned_go['schema'] == 'private_continuation_owned_controller_go/1'
            and owned_go['executionApproved'] is True and owned_go['continuationExecutionApproved'] is True
            and owned_go['sourceCommit'] == SOURCE and owned_go['limits'] == expected['limits']
            and owned_go['continuationController']['orchestrationManifestSHA256'] == expected['orchestrationManifestSHA256']
            and owned_go['continuationController']['manifest'] == reference(expected['orchestrationManifestRef'])
            and owned_go['continuationController']['admission'] == reference(expected['continuationAdmissionRef'])
            and expected['orchestrationManifestRef']['sha256'] == expected['orchestrationManifestSHA256']
            and owned_go['recipe']['sha256'] == RECIPE,
            'execution source map must join the separately pinned approved owned-controller GO')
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
    require(subject['schema'] == 'private_continuation_corpus_subject_result/1' and subject['passed'] is True
            and subject['fullFreshProducerRun'] is False and subject['fullContinuationCoordinatorRun'] is True
            and subject['resumed'] is True and subject['historicalWholeRunAccepted'] is False
            and subject['ordinaryV3Acceptance'] is False and subject['sourceCommit'] == SOURCE
            and subject['recipeSHA256'] == RECIPE
            and subject['orchestrationManifestSHA256'] == expected['orchestrationManifestSHA256'],
            'actual typed subject result differs')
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
    require(corpus['schema'] == 'troop_dds_corpus_continuation_receipt/1' and corpus['passed'] is True
            and corpus['sourceCommit'] == SOURCE and corpus['recipeSHA256'] == RECIPE
            and corpus['orchestrationManifestSHA256'] == expected['orchestrationManifestSHA256']
            and corpus['counts'] == expected['counts'] and corpus['sharedSourceIdentityGroups'] == 817
            and corpus['historicalWholeRunAccepted'] is False and corpus['ordinaryV3Acceptance'] is False
            and corpus['importedJobs'] == seams['importedJobs'] and corpus['newlyExecutedJobs'] == seams['newlyExecutedJobs'],
            'raw subject/corpus join differs')
    require(footer['schema'] == 'private_full_corpus_parent_memory_footer/1' and footer['passed'] is True
            and footer['recipeSHA256'] == RECIPE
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
    return {'schema': 'private_continuation_parent_validation/1', 'passed': True,
        'rawEvidenceRoles': sorted(ROLES), 'sourceCommit': SOURCE, 'recipeSHA256': RECIPE,
        'orchestrationManifestSHA256': expected['orchestrationManifestSHA256'],
        'actualOuterHandleClosureAccepted': True, 'actualOwnedQuiescenceAccepted': True,
        'actualObserverZeroExitAccepted': True, 'historicalWholeRunAccepted': False,
        'durableEntryOwnLaterExitAndMemory': 'UNKNOWN_TRUSTED_BOOTSTRAP_OUTSIDE_OBSERVER_ENVELOPE',
        'ordinaryV3Acceptance': False, 'nativeQualityAndResourceAcceptance': 'SEPARATE_REQUIRED_GATES',
        'releaseInstallationAndLiveAcceptance': 'PENDING'}


def compose_parent(raw_refs, expected, read_ref):
    """Pure post-closure composition; no I/O, launch, or manufactured instance.

    The root calls this separately after actual actor and observer closure.
    Its read_ref admits only the consumer's exact held raw role inventory.
    The candidate is returned only after validate_parent accepts all twelve
    actual raw documents and externally admitted manifest/recipe/GO authority.
    """
    require(type(raw_refs) is dict and set(raw_refs) == ROLES
            and raw_refs['ownedControllerGo']['sha256'] == expected['ownedControllerGoSHA256'],
            'composer requires exact twelve held refs and external GO authority')
    owned_go = load(raw_refs['ownedControllerGo'], read_ref)
    candidate = {'schema': 'private_continuation_parent_closure/1', 'passed': True,
        'sourceCommit': expected['sourceCommit'], 'recipeSHA256': expected['recipeSHA256'],
        'orchestrationManifestSHA256': expected['orchestrationManifestSHA256'],
        'limits': copy.deepcopy(expected['limits']),
        'sourceIdentityMap': copy.deepcopy(owned_go['continuationController']['sourceIdentityMap']),
        'rawEvidence': copy.deepcopy(raw_refs), 'historicalWholeRunAccepted': False,
        'ordinaryV3Acceptance': False}
    validate_parent(candidate, expected, read_ref)
    return candidate
