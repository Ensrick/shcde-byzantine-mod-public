"""Proposed continuation ledger: unchanged source69 allocation/cap math."""

MODE = 'allocated_continuation_stored_traces'

def ledger_type(resource, manifest_sha256):
    class ContinuationLedger(resource.BatchLedger):
        def _append(self, row):
            row = dict(row)
            if row['event'] == 'header':
                row.update(schema='troop_dds_allocated_continuation_ledger/1',
                           continuationManifestSHA256=manifest_sha256)
            elif row['event'] == 'complete':
                row.update(schema='troop_dds_allocated_continuation_complete/1',
                    completedFitScopes=self.completed_scopes, settledFitBatches=self.settled_batches,
                    activeStageScopeId=(self.stage_scope['stageScopeId'] if self.stage_scope else None))
            else:
                row['schema'] = 'troop_dds_allocated_continuation_ledger/1'
            if row['event'] in ('admit', 'refuse', 'observe', 'settle', 'abort'):
                row.setdefault('stageScopeId', self.stage_scope['stageScopeId'] if self.stage_scope else None)
                row.setdefault('batch', self.active.get('batch') if self.active else None)
            resource.Ledger._append(self, row)

        def admit(self, phase, logical, files, directories=0, job=None, stage=None, batch=None):
            require = resource.require
            integer = resource.integer
            require(self.active is None and not self.closed and self.cache_tail is None
                    and getattr(self, 'cache_anchor_pending', None) is None,
                    'Only one serial active batch/stage lease permitted')
            scoped = phase in ('fit_stage_open', 'fit_batch', 'fit_stage_close')
            require(phase in ('shared_tree', 'job_setup_official', 'frame_gate', 'page_publish', 'checkpoint', 'finalizer', 'import_page')
                    or scoped, 'Unknown per-batch resource phase')
            scope = self.stage_scope
            if scoped:
                require(scope is not None and job == scope['job'] and stage == scope['stage'], 'Lease scope/job/stage differs')
                if phase == 'fit_stage_open':
                    require(not scope['opened'] and not self.mutable and batch is None, 'Cache creation requires its first open lease')
                elif phase == 'fit_stage_close':
                    require(scope['opened'] and not scope['closed'] and self.mutable and batch is None, 'Cache close requires its live scope')
                else:
                    require(scope['opened'] and self.mutable and not scope['closed']
                            and type(batch) is dict and set(batch) == {'index', 'recordCount', 'role', 'requestIdsSHA256',
                                                                      'inputMaximumBytes', 'outputMaximumBytes'}
                            and type(batch['index']) is int and batch['index'] == scope['usedBatches']
                            and batch['role'] == scope['role'] and type(batch['requestIdsSHA256']) is str
                            and len(batch['requestIdsSHA256']) == 64
                            and all(c in '0123456789abcdef' for c in batch['requestIdsSHA256']),
                            'Exact contiguous batch context required')
                    maximum_records = getattr(self, 'maximum_batch_records', 256)
                    require(type(maximum_records) is int and maximum_records in (256, 512),
                            'Reviewed batch limit must be exact integer256 or512')
                    count = integer(batch['recordCount'], 1, maximum_records)
                    integer(batch['inputMaximumBytes'], 1, 64 * 1024 ** 2)
                    integer(batch['outputMaximumBytes'], 1, 64 * 1024 ** 2)
                    require(scope['usedRequests'] + count <= scope['maximumRequests']
                            and scope['usedBatches'] < scope['maximumBatches'], 'Fit scope aggregate request/batch bound exceeded')
            else:
                require(scope is None and not self.mutable and batch is None, 'Nonfit leases require closed cache scope')
            bound, observed = self.bound(logical, files, directories), self.measure(seal=True)
            if self.mutable:
                current = self.pending_inventory[0]
                require({n: current.get(n) for n in self.mutable} == {n: self.inventory.get(n) for n in self.mutable},
                        'Mutable cache changed between admitted leases; retain RED')
            reserved = self.policy['controlReserveBytes'] + (0 if phase == 'finalizer' else self.policy['finalizerReserveBytes'])
            row = {'schema': 'troop_dds_allocated_batch_ledger/1', 'event': 'admit',
                   'leaseId': self.bindings['ownerNonce'] + ':' + str(self.sequence), 'phase': phase,
                   'job': job, 'stage': stage, 'stageScopeId': scope['stageScopeId'] if scope else None,
                   'batch': batch, 'upperBound': bound, 'observed': observed, 'reservedBytes': reserved}
            if (observed['allocatedBytes'] + bound['allocatedBytes'] + reserved > self.policy['maximumAdditionalBytes']
                    or observed['freeBytes'] < bound['allocatedBytes'] + reserved + self.policy['reserveBytes']):
                self._append(dict(row, event='refuse', reason='allocated quota/current free reserve'))
                raise ValueError('Allocated-batch lease refused before phase writes; retain RED')
            scalars = {k: v for k, v in observed.items() if k != 'inventory'}
            self.active = dict(row, peak={k: scalars[k] for k in ('allocatedBytes', 'logicalBytes', 'fileCount',
                                                                'directoryCount', 'freeBytes')}, begin=dict(scalars))
            self._append(row)
            return row['leaseId']

        def finish(self, passed):
            result = super().finish(passed)
            return dict(result, mode=MODE, continuationManifestSHA256=manifest_sha256)
    return ContinuationLedger
