"""Proposed continuation ledger: unchanged source69 allocation/cap math."""

import ctypes
import hashlib
import os
from pathlib import Path
import stat
import threading


class _FileIdInfo(ctypes.Structure):
    _fields_ = [('VolumeSerialNumber', ctypes.c_uint64), ('FileId', ctypes.c_ubyte * 16)]


class _RetainedCopyAnchor:
    """One import-copy phase; original observe scans and fresh allocations remain authoritative."""
    def __init__(self, ledger, resource, copies, history):
        self.ledger, self.resource = ledger, resource
        self.api, self.kernel = ledger.api, ledger.api.kernel
        self.history = Path(os.path.abspath(history))
        self._relative_path_type, self._relative_keys = type(self.history), {}
        self.plan = []
        self.files, self.dirs, self.handles = {}, {}, []
        self.next_index, self.pending = 0, None
        self.closed, self.entered, self.failed = False, False, False
        self.close_failed = False
        self.post_seal_passed = False
        self.queries = self.ledger_queries = 0
        self.close_results, self.errors = [], []
        self._path_cache_enabled = (type(ledger.root) is self._relative_path_type
                                    and type(ledger.path) is self._relative_path_type)
        self._leaf_paths, self._held_file_keys, self._held_directory_keys = {}, set(), set()
        self.path_cache_hits = self.path_cache_misses = self.ledger_path_cache_hits = 0
        self._ledger_leaf_key = ((str(ledger.path.parent), ledger.path.name)
                                 if self._path_cache_enabled else None)
        self._ledger_relative_key = (self._relative_key(ledger.root, ledger.path)
                                     if self._path_cache_enabled else None)
        self.pid, self.thread = os.getpid(), threading.get_ident()
        require = resource.require
        require(os.name == 'nt' and isinstance(self.api, resource.WindowsAllocation),
                'Retained copy requires genuine Windows allocation API')
        require(type(copies) is dict and copies, 'Nonempty exact retained copy plan required')
        require(self.history.is_relative_to(ledger.root) and self.history != ledger.root,
                'Retained history must stay inside owned output')
        seen = set()
        for name, row in copies.items():
            resource.portable(name)
            path = self.history.joinpath(*name.split('/'))
            require(path not in seen and type(row) is dict and type(row.get('sha256')) is str
                    and len(row['sha256']) == 64
                    and all(c in '0123456789abcdef' for c in row['sha256']),
                    'Exact distinct retained target/hash required')
            resource.integer(row['bytes'])
            seen.add(path)
            self.plan.append((path, row['sha256'], row['bytes']))
        self.kernel.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32,
            ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
        self.kernel.CreateFileW.restype = ctypes.c_void_p
        self.kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        self.kernel.CloseHandle.restype = ctypes.c_int

    def _phase(self):
        r, l = self.resource.require, self.ledger
        r(not self.closed and self.entered and l._retained_copy is self
          and os.getpid() == self.pid and threading.get_ident() == self.thread,
          'Retained copy anchor owner/lifetime differs')
        r(l.active is not None and l.active['leaseId'] == self.lease
          and l.active['phase'] == 'import_page' and l.stage_scope is None and not l.mutable
          and l.cache_tail is None and getattr(l, 'cache_anchor_pending', None) is None,
          'Retained copy requires unchanged serial import lease')
        r(l.sequence == self.sequence and l.ledger_bytes == self.ledger_bytes
          and self._ledger_stamp(l.path.lstat()) == self.ledger_stamp,
          'Retained copy forbids ledger append/mutation')

    @staticmethod
    def _ledger_stamp(info):
        return (info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_nlink,
                info.st_mtime_ns, info.st_ctime_ns, getattr(info, 'st_file_attributes', 0))

    @staticmethod
    def _stamp(info):
        return (info.st_dev, info.st_ino, info.st_mode, info.st_size,
                getattr(info, 'st_file_attributes', 0), info.st_nlink)

    def _file_id(self, handle):
        value = _FileIdInfo()
        self.resource.require(self.kernel.GetFileInformationByHandleEx(handle, 18,
            ctypes.byref(value), ctypes.sizeof(value)), 'Held FileIdInfo query failed')
        return value.VolumeSerialNumber, int.from_bytes(bytes(value.FileId), 'little')

    def _hold(self, path, directory=False, expected=None):
        r = self.resource.require
        path = Path(path)
        before = path.lstat()
        r(not getattr(before, 'st_file_attributes', 0) & 0x400,
          'Retained copy reparse path refused')
        r(stat.S_ISDIR(before.st_mode) if directory else
          stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
          'Retained copy owned type/link differs')
        handle = self.kernel.CreateFileW(str(path), 0x80 if directory else 0x80000000,
            3 if directory else 1, None, 3, 0x02200000 if directory else 0x00200080, None)
        r(handle not in (None, ctypes.c_void_p(-1).value), 'Retained copy read/share lock failed')
        item = {'path': path, 'handle': handle, 'directory': directory, 'closed': False}
        self.handles.append(item)  # Register before any later operation can fail.
        after = path.lstat()
        r(self._stamp(before) == self._stamp(after), 'Path changed during retained lock acquisition')
        volume, inode = self._file_id(handle)
        r(inode == after.st_ino, 'Held full128 file ID differs from actual runtime path stat')
        if hasattr(self, 'volume'):
            r(volume == self.volume, 'Retained copy filesystem volume differs')
        else:
            self.volume = volume
        item.update(stamp=self._stamp(after), identity=(volume, inode))
        if expected is not None:
            r(after.st_size == expected['bytes'], 'Retained copy initial length differs')
        (self.dirs if directory else self.files)[path] = item
        #Pure lexical cache only, registered after all original held acquisition
        #checks. No observed metadata, allocation, namespace or PASS is cached.
        if self._path_cache_enabled and type(path) is self._relative_path_type:
            if directory:
                if path != self.ledger.root and path.is_relative_to(self.ledger.root):
                    self._held_directory_keys.add(self._relative_key(self.ledger.root, path))
            else:
                self._leaf_paths[(str(path.parent), path.name)] = path
                self._held_file_keys.add(self._relative_key(self.ledger.root, path))
        return item

    def _hold_parents(self, path, create=False):
        parents = []
        current = Path(path)
        while current not in self.dirs:
            parents.append(current)
            if current.parent == current:
                break
            current = current.parent
        for parent in reversed(parents):
            if not parent.exists():
                self.resource.require(create and parent.is_relative_to(self.ledger.root),
                                      'Retained parent absent outside exact next target')
                parent.mkdir(exist_ok=False)
            self._hold(parent, directory=True)

    def __enter__(self):
        l, r = self.ledger, self.resource.require
        r(not self.entered and not self.closed and getattr(l, '_retained_copy', None) is None,
          'Retained anchor cannot be nested or reused')
        r(l.active is not None and l.active['phase'] == 'import_page' and l.stage_scope is None
          and not l.mutable and l.cache_tail is None
          and getattr(l, 'cache_anchor_pending', None) is None,
          'Retained anchor requires admitted nonfit import phase')
        self.lease, self.sequence, self.ledger_bytes = l.active['leaseId'], l.sequence, l.ledger_bytes
        self.ledger_stamp = self._ledger_stamp(l.path.lstat())
        self.entered = True
        l._retained_copy = self
        try:
            # The admission row was appended after its observation: refresh now.
            self.resource.BatchLedger.measure(l, seal=True)
            initial = l.pending_inventory[0]
            self._hold_parents(l.root)
            for name in l.pending_inventory[1]:
                if name != '.':
                    self._hold_parents(l.root.joinpath(*name.split('/')))
            for name, row in initial.items():
                path = l.root.joinpath(*name.split('/'))
                if path == l.path:
                    r(row['bytes'] == self.ledger_bytes, 'Postadmission ledger length differs')
                    continue  # Mutable ledger still uses its genuine original fresh allocation query.
                self._hold(path, expected=row)
            l.check()
            return self
        except BaseException:
            self.failed = True
            self._close_all()
            raise

    def prepare_next(self, destination):
        self._phase()
        path = Path(os.path.abspath(destination))
        self.resource.require(self.pending is None and self.next_index < len(self.plan)
          and path == self.plan[self.next_index][0] and not path.exists(),
          'Only exact next fresh retained target may be created')
        self._hold_parents(path.parent, create=True)
        self.pending = self.plan[self.next_index]

    def retain_closed(self, destination, expected_sha256):
        self._phase()
        path = Path(os.path.abspath(destination))
        r = self.resource.require
        r(self.pending is not None and path == self.pending[0]
          and expected_sha256 == self.pending[1], 'Closed retained target/order/hash differs')
        self._hold(path, expected={'bytes': self.pending[2]})
        with path.open('rb') as stream:
            r(hashlib.file_digest(stream, 'sha256').hexdigest() == expected_sha256,
              'Retained target changed before held-handle acquisition')
        self.next_index += 1
        self.pending = None

    def _fresh_held_allocation(self, path, before):
        r = self.resource.require
        r(path in self.files, 'Unexpected or not-yet-retained owned file')
        item = self.files[path]
        r(self._stamp(before) == item['stamp'] and stat.S_ISREG(before.st_mode)
          and before.st_nlink == 1 and not stat.S_ISLNK(before.st_mode)
          and not getattr(before, 'st_file_attributes', 0) & 0x400,
          'Held output path identity/size/attributes/link differs')
        info = self.api.Standard()
        self.queries += 1
        r(self.kernel.GetFileInformationByHandleEx(item['handle'], 1, ctypes.byref(info), ctypes.sizeof(info)),
          'Fresh held-handle allocation query failed')
        r(info.EndOfFile == before.st_size and info.NumberOfLinks == 1
          and not info.DeletePending and not info.Directory,
          'Fresh held-handle allocation metadata differs')
        return self.resource.integer(info.AllocationSize)

    def allocated(self, path):
        # Public scalar seam used only with an explicit current-phase check.
        self._phase()
        path = Path(path)
        if path == self.ledger.path:
            self.ledger_queries += 1
            return self.api.allocated(path)
        before = path.lstat()
        value = self._fresh_held_allocation(path, before)
        self.resource.require(self._ledger_stamp(before) == self._ledger_stamp(path.lstat()),
                              'Held output path changed during allocation query')
        return value

    def free(self, path):
        return self.api.free(path)

    def _relative_key(self, root, path):
        if type(root) is not self._relative_path_type or type(path) is not self._relative_path_type:
            return path.relative_to(root).as_posix()
        key = (str(root), str(path))
        value = self._relative_keys.get(key)
        if value is None:
            value = path.relative_to(root).as_posix()
            self._relative_keys[key] = value
        return value

    def _cached_leaf_path(self, folder, name):
        if (not self._path_cache_enabled or type(folder) is not self._relative_path_type
                or type(name) is not str):
            return folder / name  #Original evaluation before any string conversion.
        key = (str(folder), name)
        if key == self._ledger_leaf_key:
            self.ledger_path_cache_hits += 1
            return self.ledger.path
        path = self._leaf_paths.get(key)
        if path is None:
            self.path_cache_misses += 1
            self.resource.require(False, 'Unexpected or escaping retained owned leaf')
        self.path_cache_hits += 1
        return path

    def observe(self):
        # One fresh complete observation per original per-file guard. Directory
        # ancestry and closure use the genuine single-scan WalkValidation.
        self._phase()
        l, r = self.ledger, self.resource.require
        r(self.api.unit(l.root) == l.unit, 'Allocation unit drift')
        if self._path_cache_enabled:
            expected_files = self._held_file_keys | {self._ledger_relative_key}
            expected_dirs = {'.'} | self._held_directory_keys
        else:
            expected_files = {self._relative_key(l.root, p) for p in self.files}
            expected_files.add(self._relative_key(l.root, l.path))
            expected_dirs = {'.'} | {self._relative_key(l.root, p) for p in self.dirs
                if p != l.root and p.is_relative_to(l.root)}
        logical = allocated = files = 0
        directories, rows = ['.'], {}
        with self.resource.WalkValidation(l.root) as scope:
            for folder, names, filenames in os.walk(l.root, followlinks=False):
                folder = self.resource.walk_path(folder, scope)
                for name in names:
                    path = folder / name
                    r(self.resource.walk_path(path, scope).is_dir(), 'Owned directory type differs')
                    directories.append(self.resource.relative(l.root, path, scope))
                for name in filenames:
                    path = self._cached_leaf_path(folder, name)
                    if path == l.path:
                        # The mutable ledger keeps the exact original leaf/query path.
                        path = self.resource.walk_path(path, scope)
                        info = path.stat()
                        r(stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
                          'Owned copied file/alias differs')
                        self.ledger_queries += 1
                        actual = self.api.allocated(path, scope)
                        self.resource.integer(actual)
                        relative = self.resource.relative(l.root, path, scope)
                        size = info.st_size
                    else:
                        # Parent was validated above in this same walk, and is
                        # independently held delete-deny. Never re-use a leaf stat.
                        r(path in self.files and path.parent == folder and scope.within_root(path)
                          and len(path.parts) > len(scope.root_components),
                          'Unexpected or escaping retained owned leaf')
                        before = path.lstat()
                        actual = self._fresh_held_allocation(path, before)
                        after = path.lstat()
                        r(self._ledger_stamp(before) == self._ledger_stamp(after)
                          and self._stamp(after) == self.files[path]['stamp'],
                          'Retained leaf changed during fresh allocation query')
                        relative = '/'.join(path.parts[len(scope.root_components):])
                        size = before.st_size
                    r(relative not in rows, 'Duplicate owned relative path')
                    logical += size
                    allocated += max(actual, self.resource.math.ceil(size / l.unit) * l.unit)
                    rows[relative] = {'bytes': size, 'allocatedBytes': actual}
                    files += 1
            r(set(rows) == expected_files and set(directories) == expected_dirs,
              'Fresh whole owned membership differs from held import anchor')
            for path, item in self.dirs.items():
                fresh = path.lstat()
                stamp, prior = self._stamp(fresh), item['stamp']
                r(stamp[:3] == prior[:3] and stamp[4:] == prior[4:]
                  and stat.S_ISDIR(fresh.st_mode) and not stamp[4] & 0x400,
                  'Retained parent/directory identity/attributes/link differs')
        self._phase()  # Includes a fresh post-scan ledger identity/length/timestamp check.
        entries = (files + len(directories)) * l.policy['directoryEntryReserveBytes']
        return {'logicalBytes': logical, 'fileAllocatedBytes': allocated, 'entryReserveBytes': entries,
                'allocatedBytes': allocated + entries, 'fileCount': files, 'directoryCount': len(directories),
                'allocationUnitBytes': l.unit, 'freeBytes': self.api.free(l.root)}

    def _close_all(self):
        for item in reversed(self.handles):
            if item['closed']:
                continue
            try:
                result = int(self.kernel.CloseHandle(item['handle']))
                item['closed'] = result == 1
                if result != 1:
                    self.close_failed = True
            except BaseException:
                result = None
                self.close_failed = True
            try:
                self.close_results.append(result)
                if result != 1:
                    self.errors.append('CloseHandle did not return integer one')
            except BaseException:
                self.close_failed = True  # Recording cannot skip any remaining close attempt.
        self.closed = True
        if (all(item['closed'] for item in self.handles)
                and getattr(self.ledger, '_retained_copy', None) is self):
            self.ledger._retained_copy = None

    def __exit__(self, kind, error, traceback):
        phase_error = None
        try:
            self._phase()
        except BaseException as failure:
            phase_error = failure
        valid_exit = phase_error is None
        self.failed = error is not None or not valid_exit
        incomplete = self.pending is not None or self.next_index != len(self.plan)
        self._close_all()  # Never format/record the primary before every close attempt.
        if error is not None:
            return False
        try:
            if phase_error is not None:
                raise phase_error
            self.resource.require(valid_exit, 'Retained anchor exit owner/lifetime differs; no reuse')
            self.resource.require(not self.close_failed and not self.errors and all(item['closed'] for item in self.handles),
                                  'Retained copy raw handle closure failed')
            self.resource.require(not incomplete, 'Retained copy plan incomplete')
            # Original full path-open/hash seal after every held handle has closed.
            self.ledger.check(seal=True)
            self.post_seal_passed = True
        except BaseException:
            self.failed = True
            raise
        return False

    def receipt(self):
        return {'schema': 'retained_copy_fresh_held_allocation/2',
            'passed': self.closed and self.post_seal_passed and not self.failed and not self.close_failed and not self.errors
                and self.pending is None and self.next_index == len(self.plan)
                and all(item['closed'] for item in self.handles),
            'plannedFiles': len(self.plan), 'retainedFiles': self.next_index,
            'heldFileAcquisitions': sum(not x['directory'] for x in self.handles),
            'heldDirectoryAcquisitions': sum(x['directory'] for x in self.handles),
            'heldAllocationQueries': self.queries,
            'originalLedgerAllocationQueries': self.ledger_queries,
            'rawCloseHandleResults': list(self.close_results),
            'allHandlesClosed': all(x['closed'] for x in self.handles),
            'postSealPassed': self.post_seal_passed,
            'errors': list(self.errors)}


MODE = 'allocated_continuation_stored_traces'

def ledger_type(resource, manifest_sha256):
    class ContinuationLedger(resource.BatchLedger):
        def retained_copy_anchor(self, copies, history):
            return _RetainedCopyAnchor(self, resource, copies, history)

        def measure(self, seal=False, complete=False, _walk=None):
            anchor = getattr(self, '_retained_copy', None)
            if anchor is not None:
                resource.require(not seal and not complete and _walk is None,
                                 'Retained anchor must close before seal/checkpoint/settlement')
                return anchor.observe()
            if _walk is None:
                return super().measure(seal=seal, complete=complete)
            return resource.Ledger.measure(self, seal=seal, complete=complete, _walk=_walk)

        def _append(self, row):
            resource.require(getattr(self, '_retained_copy', None) is None,
                             'Ledger append forbidden while retained copy handles are held')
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
