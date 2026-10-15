"""Unchanged source69 complete mapping/supplemental checks, separately dispatched.
No resource footer or source INPUT_AFTER is invented by this extracted gate.
"""
def complete_gates(guard, evidence, initial, final, proof, recipe, corpus, supplemental):
    require = guard.require
    lines = guard.lines
    require(final['complete'] is True and final['schema'] == initial['schema'] == 'troop_dds_conversion/1', 'mapping not complete')
    original_rows = {r['source']: r for r in initial['files']}; final_rows = {r['source']: r for r in final['files']}
    require(len(original_rows) == len(initial['files']) and len(final_rows) == len(final['files']) and set(original_rows) == set(final_rows), 'complete mapped source set differs')
    groups = {}
    census = evidence.read('cohorts')
    repaired_sources = {c['sourcePNG_SHA256'] for c in census['cohorts']}
    require(len(repaired_sources) == len(census['cohorts']), 'duplicate original repair cohort')
    for source, row in final_rows.items():
        old = original_rows[source]
        require(all(row[k] == old[k] for k in ('source', 'target', 'oldSHA256', 'role', 'logicalWidth', 'logicalHeight', 'width', 'height')), 'original mapped identity changed')
        prior = groups.setdefault(row['oldSHA256'], row['newSHA256']); require(prior == row['newSHA256'], 'shared-source output identity diverged')
        require((row.get('corpusRepair') is not None) == (row['oldSHA256'] in repaired_sources), 'final producer cohort coverage missing/extra')
        if row['oldSHA256'] not in repaired_sources:
            require(all(row[k] == old[k] for k in ('newSHA256', 'format', 'payloadBytes')), 'unrepaired original candidate was changed')
    require(corpus['sharedSourceIdentityGroups'] == len(groups) and corpus['counts']['mapped_paths'] == len(final_rows)
            and corpus['counts']['source_sha_groups'] == len(groups) and corpus['counts'] == recipe['expectedCounts']
            and corpus['counts']['failed_source_jobs'] == len(repaired_sources)
            and corpus['counts']['affected_alias_paths'] == sum(r['oldSHA256'] in repaired_sources for r in final_rows.values()),
            'complete corpus count differs')
    require(supplemental['schema'] == 'troop_dds_corpus_supplemental_gate/1' and supplemental['passed'] is True
            and supplemental['failures'] == [] and supplemental['liveAcceptance'] == 'PENDING'
            and supplemental['gateSettingsSHA256'] == proof['gateSettingsSHA256'], 'supplementary corpus verdict differs')
    visits = 0
    for filename, fingerprint in supplemental['frameReports'].items():
        require(filename in ('frame-quality.jsonl', 'standing-frame-quality.jsonl'), 'unknown final report')
        _, path = evidence.output(filename, fingerprint)
        for row in lines(path, maximum=8 * 1024 ** 3):
            require(row['passed'] is True and row['failures'] == [], 'final original frame gate RED')
            for channel in ('blue', 'alpha'):
                metric = row['maskVisibleWeighted'][channel]
                require(0 <= metric['mae'] <= 3 and 0 <= metric['p99'] <= 24, 'final mask B/A gate RED')
            visits += 1
    require(set(supplemental['frameReports']) == {'frame-quality.jsonl', 'standing-frame-quality.jsonl'}
            and visits == supplemental['frameVisits'], 'supplementary frame coverage differs')
    _, raw_path = evidence.output('final-mask-raw-alpha.jsonl', supplemental['maskRawAlphaReportSHA256'])
    masks = {(r['oldSHA256'], r['newSHA256']) for r in final['files'] if r['role'] == 'mask'}
    observed = set()
    for row in lines(raw_path):
        key = row['sourceSHA256'], row['candidateSHA256']
        require(key in masks and key not in observed and row['passed'] is True, 'raw final mask omitted/duplicate/foreign')
        observed.add(key)
        require(set(row['rawAlpha']) == {'allPixels', 'nonzeroSourcePixels'}, 'raw alpha scopes omitted')
        for metrics in row['rawAlpha'].values():
            require(0 <= metrics['max'] <= 64 and 0 <= metrics['mae'] <= 2 and 0 <= metrics['p99'] <= 24, 'raw final alpha gate RED')
    require(observed == masks and len(observed) == supplemental['uniqueActualMaskDecodes'], 'raw mask source/candidate coverage differs')
