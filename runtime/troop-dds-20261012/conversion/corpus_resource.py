"""Serial allocated-byte leases and exact, closed ZIP_STORED fitter evidence.

No encoder, fitter, decoder or corpus input is invoked here. Windows file
allocation metadata is mandatory in production; tests inject a named volume.
"""
import ctypes
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import stat
import threading
import uuid
import zipfile

MODE = 'allocated_stage_stored_traces'
BATCH_MODE = 'allocated_batch_stored_traces'
MEMBERS = ('input.jsonl', 'output.jsonl', 'receipt.json', 'worker.log')
LEDGER_MAXIMUM_BYTES = 256 * 1024 ** 2
MANIFEST_MAXIMUM_BYTES = 65536
RECEIPT_MAXIMUM_BYTES = 1024 ** 2


def require(value, message):
    if not value:
        raise ValueError(message)


def integer(value, minimum=0, maximum=1024 ** 4):
    require(type(value) is int and minimum <= value <= maximum, 'Bounded integer resource quantity required')
    return value


def safe(path):
    path = Path(path)
    require('..' not in path.parts, 'Resource path traversal refused')
    path = Path(os.path.abspath(path))
    for part in (*reversed(path.parents), path):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        require(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400,
                'Resource reparse/symlink ancestry refused')
    return path


class WalkValidation:
    """Single-scan directory validation, never an allocation/content cache.

    Directory ancestry is validated once while the scan is active and checked
    again at closure. Every file leaf is freshly checked before use. This is
    temporal validation, not an atomic filesystem snapshot or a retained lock.
    """
    def __init__(self, root):
        root = Path(root)
        require('..' not in root.parts, 'Resource path traversal refused')
        self.root = Path(os.path.abspath(root))
        self.root_components = tuple(os.path.normcase(part) for part in self.root.parts)
        self.directories, self.active, self.used = {}, False, False
        self.thread, self.process = threading.get_ident(), os.getpid()

    def within_root(self, path):
        parts = path.parts
        return (len(parts) >= len(self.root_components)
                and tuple(os.path.normcase(part) for part in parts[:len(self.root_components)])
                == self.root_components)

    def stamp(self, path, info):
        owned = self.within_root(path)
        #Outside ancestors may have unrelated child activity. Their identity,
        #directory type and reparse status matter, not their child timestamps.
        return (info.st_ino, info.st_dev, info.st_mode, info.st_mtime_ns if owned else None,
                info.st_ctime_ns if owned else None, getattr(info, 'st_file_attributes', 0) & 0x400)

    def __enter__(self):
        require(not self.active and not self.used and not self.directories,
                'Fresh single-use walk validation required')
        self.active, self.used = True, True
        try:
            self.validate(self.root)
        except BaseException:
            self.active = False
            self.directories.clear()
            raise
        return self

    def __exit__(self, error_type, error, trace):
        try:
            if error_type is None:
                for path, stamp in self.directories.items():
                    info = path.lstat()
                    require(self.stamp(path, info) == stamp and stat.S_ISDIR(info.st_mode)
                            and not stat.S_ISLNK(info.st_mode)
                            and not getattr(info, 'st_file_attributes', 0) & 0x400,
                            'Validated directory ancestry changed during scan')
        finally:
            self.active = False
            self.directories.clear()

    def validate(self, path):
        require(self.active and threading.get_ident() == self.thread and os.getpid() == self.process,
                'Active same-thread walk validation required')
        path = Path(path)
        require('..' not in path.parts, 'Resource path traversal refused')
        path = Path(os.path.abspath(path))
        require(self.within_root(path), 'Walk validation root escape')
        #A directory in this ticket already had its entire chain validated.
        #Do not reconstruct that chain when the immediate parent is known.
        parts = (path,) if path.parent in self.directories else (*reversed(path.parents), path)
        for part in parts:
            if part in self.directories:
                continue
            info = part.lstat()
            require(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400,
                    'Resource reparse/symlink ancestry refused')
            if part != path:
                require(stat.S_ISDIR(info.st_mode), 'Walk ancestry must be an existing directory')
            if stat.S_ISDIR(info.st_mode):
                self.directories[part] = self.stamp(part, info)
        return path


def walk_path(path, scope=None):
    if scope is None:
        return safe(path)
    require(type(scope) is WalkValidation, 'Exact walk validation ticket required')
    return scope.validate(path)


def raw_hash(path, _walk=None):
    with walk_path(path, _walk).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def json_bytes(value):
    return (json.dumps(value, separators=(',', ':'), sort_keys=True, allow_nan=False) + '\n').encode('utf-8')


def binding_hash(value):
    return hashlib.sha256(json_bytes(value)).hexdigest()


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate resource JSON key')
        result[key] = value
    return result


def parse(data):
    return json.loads(data.decode('utf-8'), object_pairs_hook=unique_object,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite resource JSON')))


def relative(root, path, _walk=None):
    root, path = walk_path(root, _walk), walk_path(path, _walk)
    if _walk is not None:
        root_components = (_walk.root_components if root == _walk.root
                           else tuple(os.path.normcase(part) for part in root.parts))
        parts = path.parts
        require(len(parts) > len(root_components)
                and tuple(os.path.normcase(part) for part in parts[:len(root_components)])
                == root_components, 'Resource output escape')
        return '/'.join(parts[len(root_components):])
    require(path.is_relative_to(root) and path != root, 'Resource output escape')
    return path.relative_to(root).as_posix()


def portable(value):
    require(type(value) is str and value and not value.startswith('/') and ':' not in value and '\\' not in value
            and all(part not in ('', '.', '..') for part in value.split('/')), 'Nonportable trace path')
    return value


class WindowsAllocation:
    """Read-only filesystem APIs; no silent length-only fallback."""
    class Standard(ctypes.Structure):
        _fields_ = [('AllocationSize', ctypes.c_int64), ('EndOfFile', ctypes.c_int64),
                    ('NumberOfLinks', ctypes.c_uint32), ('DeletePending', ctypes.c_ubyte),
                    ('Directory', ctypes.c_ubyte)]

    def __init__(self):
        require(os.name == 'nt', 'Allocated-stage production requires Windows allocation metadata')
        self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self.kernel.GetDiskFreeSpaceW.argtypes = [ctypes.c_wchar_p, *([ctypes.POINTER(ctypes.c_uint32)] * 4)]
        self.kernel.GetDiskFreeSpaceW.restype = ctypes.c_int
        self.kernel.GetFileInformationByHandleEx.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p,
                                                           ctypes.c_uint32]
        self.kernel.GetFileInformationByHandleEx.restype = ctypes.c_int

    def unit(self, path):
        values = [ctypes.c_uint32() for _ in range(4)]
        require(self.kernel.GetDiskFreeSpaceW(safe(path).anchor, *(ctypes.byref(v) for v in values)),
                'Allocation unit query failed')
        return integer(values[0].value * values[1].value, 512, 16 * 1024 ** 2)

    def allocated(self, path, _walk=None):
        import msvcrt
        path = walk_path(path, _walk)
        with path.open('rb') as stream:
            info = self.Standard()
            require(self.kernel.GetFileInformationByHandleEx(msvcrt.get_osfhandle(stream.fileno()), 1,
                                                            ctypes.byref(info), ctypes.sizeof(info)),
                    'File allocation metadata query failed; no length-only fallback')
            require(info.EndOfFile == path.stat().st_size and info.NumberOfLinks == 1
                    and not info.DeletePending and not info.Directory, 'Copied owned file metadata differs')
        return integer(info.AllocationSize)

    def free(self, path):
        return shutil.disk_usage(safe(path)).free


def validate_policy(policy, unit):
    keys = {'reserveBytes', 'temporaryBytes', 'maximumAdditionalBytes', 'finalizerReserveBytes',
            'directoryEntryReserveBytes', 'cacheMaximumBytes', 'controlReserveBytes'}
    require(type(policy) is dict and set(policy) == keys, 'Exact allocated-stage disk policy required')
    integer(policy['reserveBytes'], 1024 ** 3)
    integer(policy['temporaryBytes'], 1, 2 * 1024 ** 3)
    integer(policy['maximumAdditionalBytes'], 1)
    integer(policy['finalizerReserveBytes'], 1)
    integer(policy['directoryEntryReserveBytes'], unit, 16 * 1024 ** 2)
    integer(policy['cacheMaximumBytes'], 65536, 2 * 1024 ** 3)
    integer(policy['controlReserveBytes'], 2 * LEDGER_MAXIMUM_BYTES, 1024 ** 3)


def upper_bound(logical_bytes, file_slots, directory_slots, unit, entry_reserve):
    logical_bytes, file_slots, directory_slots = map(integer, (logical_bytes, file_slots, directory_slots))
    padding = file_slots * (integer(unit, 512, 16 * 1024 ** 2) - 1)
    entries = (file_slots + directory_slots) * integer(entry_reserve, unit, 16 * 1024 ** 2)
    return {'logicalBytes': logical_bytes, 'fileSlots': file_slots, 'directorySlots': directory_slots,
            'filePaddingBytes': padding, 'entryReserveBytes': entries,
            'allocatedBytes': logical_bytes + padding + entries}


def observe(root, api, unit, entry_reserve, _walk=None):
    root = walk_path(root, _walk)
    require(_walk is None or _walk.root == root, 'Observation walk ticket root differs')
    logical = allocated = files = 0
    directory_names, file_rows = ['.'], {}
    for folder, names, filenames in os.walk(root, followlinks=False):
        walk_path(folder, _walk)
        for name in names:
            require(walk_path(Path(folder) / name, _walk).is_dir(), 'Owned directory type differs')
            directory_names.append(relative(root, Path(folder) / name) if _walk is None
                                   else relative(root, Path(folder) / name, _walk))
        for name in filenames:
            path = walk_path(Path(folder) / name, _walk)
            info = path.stat()
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, 'Owned copied file/alias differs')
            size = info.st_size
            logical += size
            actual_allocation = (api.allocated(path, _walk) if _walk is not None and isinstance(api, WindowsAllocation)
                                 else api.allocated(path))
            if _walk is not None:
                integer(actual_allocation)
            allocated += max(actual_allocation, math.ceil(size / unit) * unit)
            file_rows[relative(root, path) if _walk is None else relative(root, path, _walk)] = {
                'bytes': size, 'allocatedBytes': actual_allocation}
            files += 1
    directories = len(directory_names)
    entries = (files + directories) * entry_reserve
    return {'logicalBytes': logical, 'fileAllocatedBytes': allocated, 'entryReserveBytes': entries,
            'allocatedBytes': allocated + entries, 'fileCount': files, 'directoryCount': directories,
            'allocationUnitBytes': unit, 'freeBytes': api.free(root)}, file_rows, sorted(directory_names)


class Ledger:
    def __init__(self, root, policy, bindings, api=None):
        self.root, self.api = safe(root), api or WindowsAllocation()
        require(self.root.is_dir() and not any(self.root.iterdir()), 'Fresh empty positively owned output required')
        self.unit = self.api.unit(self.root)
        validate_policy(policy, self.unit)
        self.policy = dict(policy)
        self.bindings = dict(bindings, ownerNonce=uuid.uuid4().hex)
        require(set(bindings) == {'sourceCommit', 'recipeSHA256', 'sourceBindingsSHA256', 'fitterBindingSHA256'},
                'Complete resource source/recipe/fitter bindings required')
        require(len(bindings['sourceCommit']) == 40 and all(len(bindings[k]) == 64 for k in bindings if k != 'sourceCommit'),
                'Malformed resource bindings')
        self.policy_sha = binding_hash(policy)
        self.path = self.root / 'RESOURCE_LEDGER.jsonl'
        self.active, self.sequence, self.settled, self.closed = None, 0, 0, False
        self.inventory, self.directories, self.inventory_sha, self.hash_cache = {}, [], None, {}
        self.mutable = {}
        self.ledger_hash = hashlib.sha256()
        self._append({'event': 'header', 'schema': 'troop_dds_allocated_stage_ledger/1',
                      'policy': self.policy, 'allocationUnitBytes': self.unit})

    def measure(self, seal=False, complete=False, _walk=None):
        require(self.api.unit(self.root) == self.unit, 'Allocation unit drift')
        require(_walk is None or type(_walk) is WalkValidation and _walk.root == self.root,
                'Measure walk ticket root differs')
        observed, files, directories = (observe(self.root, self.api, self.unit, self.policy['directoryEntryReserveBytes'])
            if _walk is None else observe(self.root, self.api, self.unit, self.policy['directoryEntryReserveBytes'], _walk))
        if not seal:
            return observed
        for name, row in files.items():
            path = walk_path(self.root / name, _walk)
            before = path.stat()
            stamp = (before.st_size, before.st_mtime_ns, before.st_ctime_ns, before.st_ino, before.st_dev,
                     getattr(before, 'st_file_attributes', 0))
            if name in self.mutable:
                require(self.mutable_owner_matches(name)
                        and row['bytes'] <= self.mutable[name]['maximumBytes']
                        and not name.endswith(('-wal', '-shm')), 'Mutable stage ownership/DELETE-journal ceiling differs')
                row.update(sha256=None, mutableStage=self.mutable[name], **self.mutable_snapshot(before))
                self.hash_cache.pop(name, None)
                continue
            if path == self.path:
                value = self.ledger_hash.hexdigest()
                require(before.st_size == getattr(self, 'ledger_bytes', 0), 'Ledger prefix changed externally')
                if complete:
                    require((raw_hash(path) if _walk is None else raw_hash(path, _walk)) == value,
                            'Complete ledger prefix hash differs')
            elif not complete and self.hash_cache.get(name, (None, None))[0] == stamp:
                value = self.hash_cache[name][1]
            else:
                value = raw_hash(path) if _walk is None else raw_hash(path, _walk)
            after = path.stat()
            require(stamp == (after.st_size, after.st_mtime_ns, after.st_ctime_ns, after.st_ino, after.st_dev,
                              getattr(after, 'st_file_attributes', 0)), 'Owned file changed during allocation seal')
            self.hash_cache[name] = (stamp, value)
            row['sha256'] = value
        inventory_sha = binding_hash({'files': files, 'directories': directories})
        observed['inventory'] = {'schema': 'troop_dds_owned_allocation_delta/1',
            'previousInventorySHA256': self.inventory_sha, 'inventorySHA256': inventory_sha,
            'changedFiles': {k: v for k, v in files.items() if self.inventory.get(k) != v},
            'removedFiles': sorted(set(self.inventory) - set(files)),
            'addedDirectories': sorted(set(directories) - set(self.directories)),
            'removedDirectories': sorted(set(self.directories) - set(directories))}
        self.pending_inventory = (files, directories, inventory_sha)
        return observed

    def _append(self, row):
        require(not self.closed, 'Closed resource ledger')
        value = dict(row, sequence=self.sequence, policySHA256=self.policy_sha, bindings=self.bindings)
        data = json_bytes(value)
        require(len(data) <= 4 * 1024 ** 2 and (self.path.stat().st_size if self.path.exists() else 0) + len(data)
                <= LEDGER_MAXIMUM_BYTES, 'Resource ledger byte cap; retain RED')
        with self.path.open('ab' if self.path.exists() else 'xb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        self.ledger_hash.update(data)
        self.ledger_bytes = getattr(self, 'ledger_bytes', 0) + len(data)
        if 'observed' in row and 'inventory' in row['observed']:
            require(self.pending_inventory[2] == row['observed']['inventory']['inventorySHA256'],
                    'Allocation snapshot/ledger append binding differs')
            self.inventory, self.directories, self.inventory_sha = self.pending_inventory
        self.sequence += 1

    def bound(self, logical, files, directories=0):
        return upper_bound(logical, files, directories, self.unit, self.policy['directoryEntryReserveBytes'])

    def mutable_owner_matches(self, name):
        return (self.active is not None and self.active['phase'] == 'fit'
                and self.mutable[name]['leaseId'] == self.active['leaseId'])

    def mutable_snapshot(self, info):
        return {}

    def can_seal_batch(self):
        return self.active is not None and self.active['phase'] == 'fit'

    def open_mutable_cache(self, path):
        require(self.active is not None and self.active['phase'] == 'fit' and not self.mutable,
                'One mutable cache requires active fit lease')
        name = relative(self.root, path)
        require(name.startswith('jobs/' + str(self.active['job']) + '/')
                and name.rsplit('/', 1)[-1] == 'owned-options.sqlite', 'Only current owned job cache may be mutable')
        names = [name + suffix for suffix in ('', '-journal', '-wal', '-shm')]
        require(not any(safe(self.root / (name + suffix)).exists() for suffix in ('-wal', '-shm')),
                'DELETE-journal cache cannot have WAL/SHM files')
        maximum = self.policy['cacheMaximumBytes']
        self.mutable = {n: {'schema': 'troop_dds_mutable_stage_file/1', 'leaseId': self.active['leaseId'],
                            'maximumBytes': maximum if n == name else maximum + 1024 ** 2} for n in names}
        self._append({'schema': 'troop_dds_allocated_stage_ledger/1', 'event': 'mutable_open',
                      'leaseId': self.active['leaseId'], 'phase': 'fit', 'job': self.active['job'],
                      'stage': self.active['stage'], 'files': self.mutable})

    def close_mutable_cache(self):
        require(self.active is not None and self.active['phase'] == 'fit' and self.mutable,
                'No current mutable cache to close')
        #The caller closes SQLite first. The following sealed observation hashes all present bytes.
        names = sorted(self.mutable)
        self.mutable = {}
        observed = self.check(seal=True)
        self._append({'schema': 'troop_dds_allocated_stage_ledger/1', 'event': 'mutable_close',
                      'leaseId': self.active['leaseId'], 'phase': 'fit', 'job': self.active['job'],
                      'stage': self.active['stage'], 'files': names, 'observed': observed})

    def admit(self, phase, logical, files, directories=0, job=None, stage=None):
        require(self.active is None and not self.closed, 'Only one serial active stage lease permitted')
        require(phase in ('shared_tree', 'job_setup_official', 'frame_gate', 'fit', 'page_publish',
                          'checkpoint', 'finalizer'), 'Unknown resource phase')
        bound, observed = self.bound(logical, files, directories), self.measure(seal=True)
        reserved = self.policy['controlReserveBytes'] + (0 if phase == 'finalizer' else self.policy['finalizerReserveBytes'])
        row = {'schema': 'troop_dds_allocated_stage_ledger/1', 'event': 'admit',
               'leaseId': self.bindings['ownerNonce'] + ':' + str(self.sequence), 'phase': phase,
               'job': job, 'stage': stage, 'upperBound': bound, 'observed': observed, 'reservedBytes': reserved}
        if (observed['allocatedBytes'] + bound['allocatedBytes'] + reserved > self.policy['maximumAdditionalBytes']
                or observed['freeBytes'] < bound['allocatedBytes'] + reserved + self.policy['reserveBytes']):
            self._append(dict(row, event='refuse', reason='allocated quota/current free reserve'))
            raise ValueError('Allocated-stage lease refused before phase writes; retain RED')
        scalars = {k: v for k, v in observed.items() if k != 'inventory'}
        self.active = dict(row, peak={k: scalars[k] for k in ('allocatedBytes', 'logicalBytes', 'fileCount',
                                                            'directoryCount', 'freeBytes')}, begin=dict(scalars))
        self._append(row)
        return row['leaseId']

    def check(self, seal=False):
        require(self.active is not None, 'Resource writes require an active lease')
        return self._check_observed(self.measure(seal=seal))

    def _check_observed(self, observed):
        # Shared unchanged inequalities; the caller establishes the observation.
        require(self.active is not None, 'Resource writes require an active lease')
        active = self.active
        for key in ('allocatedBytes', 'logicalBytes', 'fileCount', 'directoryCount'):
            active['peak'][key] = max(active['peak'][key], observed[key])
        active['peak']['freeBytes'] = min(active['peak']['freeBytes'], observed['freeBytes'])
        bound, start = active['upperBound'], active['begin']
        require(observed['logicalBytes'] - start['logicalBytes'] <= bound['logicalBytes']
                and observed['fileCount'] - start['fileCount'] <= bound['fileSlots']
                and observed['directoryCount'] - start['directoryCount'] <= bound['directorySlots']
                and observed['allocatedBytes'] - start['allocatedBytes'] <= bound['allocatedBytes']
                and observed['allocatedBytes'] + active['reservedBytes'] <= self.policy['maximumAdditionalBytes']
                and observed['freeBytes'] >= self.policy['reserveBytes'] + active['reservedBytes'],
                'Allocated-stage observed bound/reserve exceeded; retain RED')
        return observed

    def checkpoint(self):
        observed = self.check(seal=True)
        self._append({'schema': 'troop_dds_allocated_stage_ledger/1', 'event': 'observe',
                      'leaseId': self.active['leaseId'], 'phase': self.active['phase'],
                      'job': self.active['job'], 'stage': self.active['stage'], 'observed': observed})

    def ensure_write(self, logical, files=1, directories=0):
        """Admit an exact next-write ceiling within the already reserved stage."""
        self._ensure_observed_write(self.check(), logical, files, directories)

    def _ensure_observed_write(self, observed, logical, files, directories):
        # Same exact next-write arithmetic for a full or fused fresh observation.
        bound, start = self.active['upperBound'], self.active['begin']
        additional = self.bound(logical, files, directories)
        require(observed['logicalBytes'] - start['logicalBytes'] + logical <= bound['logicalBytes']
                and observed['fileCount'] - start['fileCount'] + files <= bound['fileSlots']
                and observed['directoryCount'] - start['directoryCount'] + directories <= bound['directorySlots']
                and observed['allocatedBytes'] - start['allocatedBytes'] + additional['allocatedBytes'] <= bound['allocatedBytes']
                and observed['freeBytes'] >= additional['allocatedBytes'] + self.policy['reserveBytes']
                    + self.active['reservedBytes'],
                'Next owned write does not fit active allocated lease; retain RED')

    def settle(self):
        require(not self.mutable, 'Every mutable cache must close before stage settlement')
        observed = self.check(seal=True)
        row = dict(self.active)
        row.pop('begin')
        row.update(event='settle', observed=observed, passed=True)
        self._append(row)
        self.active = None
        self.settled += 1

    def finish(self, passed):
        require(not self.closed, 'Resource ledger already closed')
        require(not passed or not self.mutable, 'PASS requires immutable closed-stage cache inventory')
        if self.active is not None:
            require(passed is False, 'PASS requires every lease settled')
            row = dict(self.active)
            row.pop('begin')
            row.update(event='abort', observed=self.measure(seal=True), passed=False)
            self._append(row)
            self.active = None
        self._append({'schema': 'troop_dds_allocated_stage_complete/1', 'event': 'complete',
                      'passed': passed, 'settledLeases': self.settled, 'activeLease': None,
                      'observed': self.measure(seal=True, complete=True)})
        self.closed = True
        return {'source': self.path.name, 'sha256': raw_hash(self.path), 'bytes': self.path.stat().st_size,
                'settledLeases': self.settled, 'mode': MODE}


class BatchLedger(Ledger):
    """Private /3 prototype: one cache scope, serial per-batch allocation leases.

    A scope confers no write permission. Only an admitted open/batch/close lease
    permits mutation; a batch stays active until the engine finishes cache.put.
    """
    maximum_batch_records = 256
    def __init__(self, *args, **kwargs):
        self.stage_scope = None
        self.cache_tail = None
        self.cache_anchor_pending = None
        self.completed_scopes, self.settled_batches = 0, 0
        super().__init__(*args, **kwargs)

    def measure(self, seal=False, complete=False):
        with WalkValidation(self.root) as scope:
            return super().measure(seal, complete, scope)

    def _append(self, row):
        row = dict(row)
        if row.get('schema') == 'troop_dds_allocated_stage_ledger/1':
            row['schema'] = 'troop_dds_allocated_batch_ledger/1'
        if row.get('schema') == 'troop_dds_allocated_stage_complete/1':
            row.update(schema='troop_dds_allocated_batch_complete/1',
                       completedFitScopes=self.completed_scopes, settledFitBatches=self.settled_batches,
                       activeStageScopeId=(self.stage_scope['stageScopeId'] if self.stage_scope else None))
        if row['event'] in ('admit', 'refuse', 'observe', 'settle', 'abort'):
            row.setdefault('stageScopeId', self.stage_scope['stageScopeId'] if self.stage_scope else None)
            row.setdefault('batch', self.active.get('batch') if self.active else None)
        super()._append(row)

    def mutable_owner_matches(self, name):
        return (self.stage_scope is not None
                and self.mutable[name]['stageScopeId'] == self.stage_scope['stageScopeId']
                and (self.active is None or self.active['phase'] in ('fit_stage_open', 'fit_batch', 'fit_stage_close')))

    def can_seal_batch(self):
        return (self.active is not None and self.active['phase'] == 'fit_batch'
                and self.stage_scope is not None and self.mutable
                and self.active['stageScopeId'] == self.stage_scope['stageScopeId'])

    def mutable_snapshot(self, info):
        #A cheap immutable observation, never a stale hash of the live database.
        return {'mutationStamp': {'mtimeNs': info.st_mtime_ns, 'ctimeNs': info.st_ctime_ns,
                                 'inode': info.st_ino, 'device': info.st_dev}}

    def guard_cache_write(self):
        require(self.stage_scope is not None and self.active is not None
                and self.active['phase'] in ('fit_stage_open', 'fit_batch', 'fit_stage_close')
                and self.active['stageScopeId'] == self.stage_scope['stageScopeId'] and self.mutable,
                'Cache mutation requires admitted same-scope open/batch/close lease')
        #Reserve the next main-file growth and complete bounded DELETE journal
        #before SQLite mutates them; the lease already includes 3*cache+4MiB.
        if self.cache_tail is None:
            self.ensure_write(2 * self.policy['cacheMaximumBytes'] + 1024 ** 2, 2)
            return
        self._cache_write_observation()

    def checkpoint_cache_anchor(self, folder, expected):
        """Keep the real raw4+ZIP peak seal; issue no mutation permission."""
        require(self.cache_anchor_pending is None and self.cache_tail is None and self.can_seal_batch(),
                'One exact checkpoint anchor requires its active batch')
        folder = safe(folder)
        require(folder.parent == self.root / 'fit-batches' and set(expected) == set(MEMBERS)
                and {p.name for p in folder.iterdir()} == {*MEMBERS, 'traces.zip'},
                'Checkpoint anchor requires exact owned raw trace identities')
        self.checkpoint()
        files, directories, _ = self.pending_inventory
        raw_names = {name: relative(self.root, folder / name) for name in MEMBERS}
        require(all(files[n]['bytes'] == expected[name]['bytes']
                    and files[n]['sha256'] == expected[name]['sha256']
                    and expected[name]['source'] == n for name, n in raw_names.items()),
                'Checkpoint raw rows differ from captured trace identities')
        ticket = object()
        self.cache_anchor_pending = {'ticket': ticket, 'closed': False, 'folder': folder,
            'leaseId': self.active['leaseId'], 'stageScopeId': self.stage_scope['stageScopeId'],
            'batch': dict(self.active['batch']), 'threadId': threading.get_ident(), 'processId': os.getpid(),
            'sequence': self.sequence, 'ledgerBytes': self.ledger_bytes, 'rawNames': raw_names,
            'files': {n: dict(row) for n, row in files.items()}, 'directories': list(directories),
            'stamps': {n: self.hash_cache[n][0] for n in files if n not in self.mutable and n != self.path.name}}
        return ticket

    def close_cache_anchor(self, ticket, folder):
        anchor = self.cache_anchor_pending
        require(anchor is not None and ticket is anchor['ticket'] and not anchor['closed']
                and self.can_seal_batch() and anchor['leaseId'] == self.active['leaseId']
                and anchor['stageScopeId'] == self.stage_scope['stageScopeId']
                and anchor['batch'] == self.active['batch']
                and threading.get_ident() == anchor['threadId'] and os.getpid() == anchor['processId']
                and self.sequence == anchor['sequence'] and self.ledger_bytes == anchor['ledgerBytes']
                and safe(folder) == anchor['folder'], 'Only exact raw cleanup may close checkpoint anchor')
        require({p.name for p in anchor['folder'].iterdir()} == {'traces.zip'}
                and all(not safe(self.root / n).exists() for n in anchor['rawNames'].values()),
                'All and only the four captured raw files must be removed')
        anchor['closed'] = True

    def begin_cache_writes(self, folder, records, ticket):
        """After the serial worker exits and exact traces close, anchor the cache tail.

        Only the SQLite main/DELETE-journal may change until settlement. Each
        guard samples those files and real free space; other files are inferred
        from this sealed anchor, then fully checked again at batch settlement.
        This is not a new whole-tree observation at each SQLite write.
        """
        anchor = self.cache_anchor_pending
        #Consume before validation: a failed or reused proof cannot acquire a tail.
        self.cache_anchor_pending = None
        require(anchor is not None and ticket is anchor['ticket'] and anchor['closed']
                and self.cache_tail is None and self.can_seal_batch()
                and anchor['leaseId'] == self.active['leaseId']
                and anchor['stageScopeId'] == self.stage_scope['stageScopeId']
                and anchor['batch'] == self.active['batch']
                and threading.get_ident() == anchor['threadId'] and os.getpid() == anchor['processId']
                and self.sequence == anchor['sequence'] and self.ledger_bytes == anchor['ledgerBytes']
                and type(records) is int and records == self.active['batch']['recordCount'],
                'Cache tail requires its one-use same-batch closed checkpoint proof')
        folder = safe(folder)
        require(folder == anchor['folder'] and folder.is_relative_to(self.root / 'fit-batches')
                and folder.parent == self.root / 'fit-batches'
                and {p.name for p in folder.iterdir()} == {'traces.zip'},
                'Cache tail requires the sole retained closed trace container')
        require(self.api.unit(self.root) == self.unit, 'Allocation unit drift')
        files = {n: dict(row) for n, row in anchor['files'].items() if n not in anchor['rawNames'].values()}
        directories = anchor['directories']
        #The checkpoint appends its own ledger row after observing the tree.
        #Refresh that exact owned file rather than reusing its pre-append row.
        ledger_path = safe(self.path)
        before = ledger_path.stat()
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size == self.ledger_bytes,
                'Appended resource ledger ownership/length differs')
        physical = integer(self.api.allocated(ledger_path))
        require(raw_hash(ledger_path) == self.ledger_hash.hexdigest(), 'Appended resource ledger hash differs')
        after = ledger_path.stat()
        ledger_stamp = (before.st_size, before.st_mtime_ns, before.st_ctime_ns, before.st_ino, before.st_dev,
                        getattr(before, 'st_file_attributes', 0))
        require(ledger_stamp == (after.st_size, after.st_mtime_ns, after.st_ctime_ns, after.st_ino, after.st_dev,
                                getattr(after, 'st_file_attributes', 0)), 'Appended ledger changed during anchor')
        files[self.path.name] = {'bytes': before.st_size, 'allocatedBytes': physical,
                                 'sha256': self.ledger_hash.hexdigest()}
        self.hash_cache[self.path.name] = (ledger_stamp, self.ledger_hash.hexdigest())
        zip_name = relative(self.root, folder / 'traces.zip')
        zip_info = safe(self.root / zip_name).stat()
        require((zip_info.st_size, zip_info.st_mtime_ns, zip_info.st_ctime_ns, zip_info.st_ino, zip_info.st_dev,
                 getattr(zip_info, 'st_file_attributes', 0)) == anchor['stamps'][zip_name]
                and stat.S_ISREG(zip_info.st_mode) and zip_info.st_nlink == 1
                and integer(self.api.allocated(self.root / zip_name)) == files[zip_name]['allocatedBytes']
                and raw_hash(self.root / zip_name) == files[zip_name]['sha256'],
                'Retained trace container changed after checkpoint')
        zip_after = safe(self.root / zip_name).stat()
        require((zip_after.st_size, zip_after.st_mtime_ns, zip_after.st_ctime_ns, zip_after.st_ino, zip_after.st_dev,
                 getattr(zip_after, 'st_file_attributes', 0)) == anchor['stamps'][zip_name],
                'Retained trace container changed during local anchor observation')
        for name in self.mutable:
            path = safe(self.root / name)
            if name not in files:
                require(not path.exists(), 'New mutable cache file after trace checkpoint')
                continue
            info = path.stat()
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                    and not name.endswith(('-wal', '-shm')) and self.mutable_owner_matches(name)
                    and info.st_size == files[name]['bytes'] <= self.mutable[name]['maximumBytes']
                    and self.mutable_snapshot(info) == {'mutationStamp': files[name]['mutationStamp']}
                    and integer(self.api.allocated(path)) == files[name]['allocatedBytes'],
                    'Idle mutable cache changed after trace checkpoint')
            after = safe(path).stat()
            require((info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_ino, info.st_dev,
                     getattr(info, 'st_file_attributes', 0))
                    == (after.st_size, after.st_mtime_ns, after.st_ctime_ns, after.st_ino, after.st_dev,
                        getattr(after, 'st_file_attributes', 0)), 'Idle mutable cache changed during local observation')
        immutable = {n: dict(row) for n, row in files.items() if n not in self.mutable}
        main = next((n for n in self.mutable if n.endswith('/owned-options.sqlite')), None)
        require(main is not None and set(self.mutable) == {main + s for s in ('', '-journal', '-wal', '-shm')},
                'Exact registered SQLite file family required')
        parent = safe((self.root / main).parent)
        expected_parent_names = {n.rsplit('/', 1)[-1] for n in [*files, *directories]
            if n != '.' and (self.root / n).parent == parent and n not in self.mutable}
        require({p.name for p in parent.iterdir() if relative(self.root, p) not in self.mutable}
                == expected_parent_names, 'Cache parent membership changed after trace checkpoint')
        observed = {'logicalBytes': sum(row['bytes'] for row in files.values()),
            'fileAllocatedBytes': sum(max(row['allocatedBytes'], math.ceil(row['bytes'] / self.unit) * self.unit)
                                      for row in files.values()),
            'entryReserveBytes': (len(files) + len(directories)) * self.policy['directoryEntryReserveBytes'],
            'fileCount': len(files), 'directoryCount': len(directories),
            'allocationUnitBytes': self.unit, 'freeBytes': self.api.free(self.root)}
        observed['allocatedBytes'] = observed['fileAllocatedBytes'] + observed['entryReserveBytes']
        active = self.active
        for key in ('allocatedBytes', 'logicalBytes', 'fileCount', 'directoryCount'):
            active['peak'][key] = max(active['peak'][key], observed[key])
        active['peak']['freeBytes'] = min(active['peak']['freeBytes'], observed['freeBytes'])
        bound, start = active['upperBound'], active['begin']
        require(observed['logicalBytes'] - start['logicalBytes'] <= bound['logicalBytes']
                and observed['fileCount'] - start['fileCount'] <= bound['fileSlots']
                and observed['directoryCount'] - start['directoryCount'] <= bound['directorySlots']
                and observed['allocatedBytes'] - start['allocatedBytes'] <= bound['allocatedBytes']
                and observed['allocatedBytes'] + active['reservedBytes'] <= self.policy['maximumAdditionalBytes']
                and observed['freeBytes'] >= self.policy['reserveBytes'] + active['reservedBytes'],
                'Derived closed-trace allocation bound/reserve exceeded; retain RED')
        self.cache_tail = {'leaseId': self.active['leaseId'], 'stageScopeId': self.stage_scope['stageScopeId'],
            'threadId': threading.get_ident(), 'processId': os.getpid(), 'maximumCalls': 2 * records, 'calls': 0,
            'files': immutable, 'directories': list(directories), 'ledgerBytes': self.ledger_bytes,
            'stamps': {n: anchor['stamps'][n] for n in immutable if n != self.path.name},
            'parent': parent, 'parentNames': expected_parent_names,
            'logicalBytes': sum(row['bytes'] for row in immutable.values()),
            'fileAllocatedBytes': sum(max(row['allocatedBytes'], math.ceil(row['bytes'] / self.unit) * self.unit)
                                      for row in immutable.values())}

    def _cache_write_observation(self):
        tail, active = self.cache_tail, self.active
        require(tail is not None and self.stage_scope is not None and active is not None
                and active['phase'] == 'fit_batch' and active['leaseId'] == tail['leaseId']
                and self.stage_scope['stageScopeId'] == tail['stageScopeId']
                and threading.get_ident() == tail['threadId'] and os.getpid() == tail['processId']
                and tail['calls'] < tail['maximumCalls'], 'Only serial admitted cache-tail writes permitted')
        require(self.api.unit(self.root) == self.unit, 'Allocation unit drift')
        require(self.ledger_bytes == tail['ledgerBytes'] and self.path.stat().st_size == self.ledger_bytes,
                'Ledger changed during serial cache tail')
        try:
            with WalkValidation(self.root) as walk:
                walk.validate(tail['parent'])
                names = {p.name for p in tail['parent'].iterdir()
                         if relative(self.root, p, walk) not in self.mutable}
        except (FileNotFoundError, ValueError) as error:
            if not isinstance(error, FileNotFoundError) and str(error) != 'Validated directory ancestry changed during scan':
                raise
            names = {p.name for p in tail['parent'].iterdir() if relative(self.root, p) not in self.mutable}
        require(names == tail['parentNames'], 'Unexpected cache-directory file during serial cache tail')
        logical, allocated, count = tail['logicalBytes'], tail['fileAllocatedBytes'], len(tail['files'])
        for name, owner in self.mutable.items():
            require(self.mutable_owner_matches(name), 'Mutable cache ownership differs')
            path = safe(self.root / name)
            try:
                info = path.stat()
            except FileNotFoundError:
                continue
            require(path.is_file() and info.st_nlink == 1 and not name.endswith(('-wal', '-shm'))
                    and info.st_size <= owner['maximumBytes'], 'Mutable cache type/journal/byte ceiling differs')
            physical = integer(self.api.allocated(path))
            after = path.stat()
            require((info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_ino, info.st_dev)
                    == (after.st_size, after.st_mtime_ns, after.st_ctime_ns, after.st_ino, after.st_dev),
                    'Mutable cache changed during allocation sample')
            logical += info.st_size
            allocated += max(physical, math.ceil(info.st_size / self.unit) * self.unit)
            count += 1
        directory_count = len(tail['directories'])
        observed = {'logicalBytes': logical, 'fileAllocatedBytes': allocated,
            'entryReserveBytes': (count + directory_count) * self.policy['directoryEntryReserveBytes'],
            'fileCount': count, 'directoryCount': directory_count, 'allocationUnitBytes': self.unit,
            'freeBytes': self.api.free(self.root)}
        observed['allocatedBytes'] = allocated + observed['entryReserveBytes']
        for key in ('allocatedBytes', 'logicalBytes', 'fileCount', 'directoryCount'):
            active['peak'][key] = max(active['peak'][key], observed[key])
        active['peak']['freeBytes'] = min(active['peak']['freeBytes'], observed['freeBytes'])
        bound, start = active['upperBound'], active['begin']
        require(observed['logicalBytes'] - start['logicalBytes'] <= bound['logicalBytes']
                and observed['fileCount'] - start['fileCount'] <= bound['fileSlots']
                and observed['directoryCount'] - start['directoryCount'] <= bound['directorySlots']
                and observed['allocatedBytes'] - start['allocatedBytes'] <= bound['allocatedBytes']
                and observed['allocatedBytes'] + active['reservedBytes'] <= self.policy['maximumAdditionalBytes']
                and observed['freeBytes'] >= self.policy['reserveBytes'] + active['reservedBytes'],
                'Incremental cache allocation bound/reserve exceeded; retain RED')
        ceiling = 2 * self.policy['cacheMaximumBytes'] + 1024 ** 2
        additional = self.bound(ceiling, 2)
        require(observed['logicalBytes'] - start['logicalBytes'] + ceiling <= bound['logicalBytes']
                and observed['fileCount'] - start['fileCount'] + 2 <= bound['fileSlots']
                and observed['allocatedBytes'] - start['allocatedBytes'] + additional['allocatedBytes'] <= bound['allocatedBytes']
                and observed['freeBytes'] >= additional['allocatedBytes'] + self.policy['reserveBytes']
                    + active['reservedBytes'], 'Next cache write does not fit active allocated lease; retain RED')
        tail['calls'] += 1

    def begin_fit_scope(self, job, stage, role, maximum_requests, maximum_batches, budget):
        require(self.active is None and self.stage_scope is None and not self.mutable and not self.closed,
                'Fit scope requires closed prior scope and no active lease')
        require(type(job) is str and len(job) == 64 and all(c in '0123456789abcdef' for c in job)
                and role in ('colour', 'mask') and type(stage) is int and 0 <= stage < 3,
                'Canonical job/stage/role required')
        integer(maximum_requests, 1, 1048576 * 1024)
        integer(maximum_batches, 1, maximum_requests)
        first = [[4, 0, 0], [4, 0, 1], [5, 0, 0]]
        configurations = (first if stage < 2 else
                          [[4, r, s] for r in range(4) for s in (0, 1)] + [[5, r, 0] for r in range(4)])
        require(type(budget) is dict and set(budget) == {'configurations', 'starts', 'iterations'}
                and type(budget['starts']) is int and type(budget['iterations']) is int
                and type(budget['configurations']) is list
                and all(type(row) is list and len(row) == 3 and all(type(v) is int for v in row)
                        for row in budget['configurations'])
                and budget == {'configurations': configurations, 'starts': (1, 6, 12)[stage],
                               'iterations': (1, 8, 8)[stage]}, 'Explicit canonical fit budget required')
        budget = json.loads(json_bytes(budget))
        self.stage_scope = {'stageScopeId': self.bindings['ownerNonce'] + ':' + str(self.sequence),
            'job': job, 'stage': stage, 'role': role, 'maximumRequests': maximum_requests,
            'maximumBatches': maximum_batches, 'budget': budget, 'usedRequests': 0, 'usedBatches': 0,
            'opened': False, 'closed': False}
        self._append({'schema': 'troop_dds_allocated_batch_ledger/1', 'event': 'fit_scope_begin',
                      **{k: v for k, v in self.stage_scope.items() if k not in ('usedRequests', 'usedBatches', 'opened', 'closed')}})
        return self.stage_scope['stageScopeId']

    def admit(self, phase, logical, files, directories=0, job=None, stage=None, batch=None):
        require(self.active is None and not self.closed and self.cache_tail is None and self.cache_anchor_pending is None,
                'Only one serial active batch/stage lease permitted')
        scoped = phase in ('fit_stage_open', 'fit_batch', 'fit_stage_close')
        require(phase in ('shared_tree', 'job_setup_official', 'frame_gate', 'page_publish', 'checkpoint', 'finalizer')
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
                require(type(self.maximum_batch_records) is int and self.maximum_batch_records in (256, 512),
                        'Exact declared fit batch limit required')
                count = integer(batch['recordCount'], 1, self.maximum_batch_records)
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

    def admit_fit_batch(self, logical, files, directories, job, stage, batch):
        """Fuse the admission seal with its immediately adjacent trace reservation.

        No worker, folder, cache write, callback or other output operation occurs
        between the full admission seal and this observation. The only changed
        member is the owned admission-ledger append. Requery its actual physical
        allocation and real unit/free space; keep all original quota arithmetic.
        Later pre-ZIP, peak checkpoint, cache anchor and settlement still scan.
        """
        thread, process = threading.get_ident(), os.getpid()
        lease = self.admit('fit_batch', logical, files, directories, job, stage, batch)
        active, sequence = self.active, self.sequence
        require(active is not None and active['leaseId'] == lease
                and active['phase'] == 'fit_batch' and self.cache_tail is None
                and self.stage_scope is not None and self.mutable
                and active['stageScopeId'] == self.stage_scope['stageScopeId']
                and threading.get_ident() == thread and os.getpid() == process,
                'Fresh fused batch admission scope differs')
        require(self.api.unit(self.root) == self.unit, 'Allocation unit drift')
        path = safe(self.path)
        before = path.stat()
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_size == self.ledger_bytes,
                'Fresh admission ledger metadata differs')
        physical = integer(self.api.allocated(path))
        after = path.stat()
        stamp = lambda s: (s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_ino, s.st_dev,
                           s.st_nlink, getattr(s, 'st_file_attributes', 0))
        require(stamp(before) == stamp(after) and self.active is active and self.sequence == sequence
                and threading.get_ident() == thread and os.getpid() == process,
                'Fresh admission changed during actual allocation sample')
        old = self.inventory[self.path.name]
        old_charge = max(old['allocatedBytes'], math.ceil(old['bytes'] / self.unit) * self.unit)
        new_charge = max(physical, math.ceil(before.st_size / self.unit) * self.unit)
        observed = dict(active['begin'])
        observed['logicalBytes'] += before.st_size - old['bytes']
        observed['fileAllocatedBytes'] += new_charge - old_charge
        observed['allocatedBytes'] = observed['fileAllocatedBytes'] + observed['entryReserveBytes']
        observed['freeBytes'] = self.api.free(self.root)
        self._check_observed(observed)
        raw_upper = batch['inputMaximumBytes'] + batch['outputMaximumBytes'] + 1024 ** 2 + 8192
        self._ensure_observed_write(observed, 2 * raw_upper + 65536 + 4096, 5, 1)
        return lease

    def open_mutable_cache(self, path):
        require(self.active is not None and self.active['phase'] == 'fit_stage_open' and not self.mutable,
                'Mutable cache requires admitted stage-open writes')
        name = relative(self.root, path)
        require(name == 'jobs/' + self.stage_scope['job'] + '/owned-options.sqlite', 'Only current job cache may be mutable')
        require(not any(safe(self.root / (name + suffix)).exists() for suffix in ('-wal', '-shm')), 'DELETE journal required')
        maximum = self.policy['cacheMaximumBytes']
        self.mutable = {name + suffix: {'schema': 'troop_dds_mutable_stage_file/2',
            'stageScopeId': self.stage_scope['stageScopeId'], 'maximumBytes': maximum if not suffix else maximum + 1024 ** 2}
            for suffix in ('', '-journal', '-wal', '-shm')}
        self.stage_scope['opened'] = True
        self._append({'schema': 'troop_dds_allocated_batch_ledger/1', 'event': 'mutable_open',
            'leaseId': self.active['leaseId'], 'phase': self.active['phase'], 'job': self.active['job'],
            'stage': self.active['stage'], 'stageScopeId': self.stage_scope['stageScopeId'], 'files': self.mutable})

    def close_mutable_cache(self):
        require(self.active is not None and self.active['phase'] == 'fit_stage_close' and self.mutable,
                'Immutable cache closure requires admitted stage-close writes')
        names = sorted(self.mutable)
        self.mutable = {}
        observed = self.check(seal=True)
        self.stage_scope['closed'] = True
        self._append({'schema': 'troop_dds_allocated_batch_ledger/1', 'event': 'mutable_close',
            'leaseId': self.active['leaseId'], 'phase': self.active['phase'], 'job': self.active['job'],
            'stage': self.active['stage'], 'stageScopeId': self.stage_scope['stageScopeId'],
            'files': names, 'observed': observed})

    def settle(self):
        require(self.active is not None and (not self.mutable or self.can_seal_batch()
                or self.active['phase'] == 'fit_stage_open'), 'Scope settlement/mutable ownership differs')
        require(self.active['phase'] != 'fit_stage_close' or self.stage_scope['closed'], 'Cache closure not sealed')
        observed = self.check(seal=True)
        if self.cache_tail is not None:
            tail = self.cache_tail
            files, directories, _ = self.pending_inventory
            require(tail['calls'] == tail['maximumCalls']
                    and tail['leaseId'] == self.active['leaseId']
                    and {n: row for n, row in files.items() if n not in self.mutable} == tail['files']
                    and directories == tail['directories']
                    and all(self.hash_cache.get(n, (None,))[0] == stamp for n, stamp in tail['stamps'].items()),
                    'Serial cache-tail count or sealed immutable layout changed; retain RED')
        row = dict(self.active)
        row.pop('begin')
        row.update(event='settle', observed=observed, passed=True)
        self._append(row)
        if row['phase'] == 'fit_batch':
            self.stage_scope['usedRequests'] += row['batch']['recordCount']
            self.stage_scope['usedBatches'] += 1
            self.settled_batches += 1
        self.active = None
        self.cache_tail = None
        self.settled += 1

    def end_fit_scope(self):
        require(self.stage_scope is not None and self.stage_scope['closed'] and not self.mutable
                and self.active is None, 'Fit scope requires immutable closed cache and settled close lease')
        scope = self.stage_scope
        self._append({'schema': 'troop_dds_allocated_batch_ledger/1', 'event': 'fit_scope_end',
            'stageScopeId': scope['stageScopeId'], 'job': scope['job'], 'stage': scope['stage'],
            'usedRequests': scope['usedRequests'], 'usedBatches': scope['usedBatches'], 'passed': True})
        self.stage_scope = None
        self.completed_scopes += 1

    def finish(self, passed):
        require(not passed or self.stage_scope is None, 'PASS requires every fit scope closed')
        result = super().finish(passed)
        return dict(result, mode=BATCH_MODE, completedFitScopes=self.completed_scopes, settledFitBatches=self.settled_batches)


def read_container(path, descriptor, expected_bindings, maximum_raw_bytes):
    """Strict bounded reader. Worker /1 semantic grammar remains the caller's gate."""
    path = safe(path)
    require(set(descriptor) == {'schema', 'source', 'sha256', 'bytes', 'manifestSHA256', 'member'}
            and descriptor['schema'] == 'troop_dds_stored_fit_trace/1' and descriptor['member'] in MEMBERS,
            'Exact stored trace descriptor required')
    portable(descriptor['source'])
    integer(maximum_raw_bytes, 1, 2 * 64 * 1024 ** 2)
    outer_maximum = maximum_raw_bytes + MANIFEST_MAXIMUM_BYTES + 518
    require(path.is_file() and path.stat().st_size == integer(descriptor['bytes'], 1, outer_maximum),
            'Stored trace archive outer byte bound/length differs before hash')
    require(raw_hash(path) == descriptor['sha256'], 'Stored trace archive identity differs')
    with zipfile.ZipFile(path, 'r') as archive:
        entries = archive.infolist()
        require(len(entries) == 5 and {v.filename for v in entries} == {*MEMBERS, 'manifest.json'}
                and all(v.compress_type == zipfile.ZIP_STORED and not v.flag_bits & 1 and not v.is_dir()
                        and v.file_size == v.compress_size and v.extra == b'' and v.comment == b''
                        and v.extract_version == 20 for v in entries)
                and archive.comment == b'' and path.stat().st_size == 22 + sum(
                    76 + 2 * len(v.filename.encode('ascii')) + v.file_size for v in entries),
                'Stored trace unique exact unencrypted flat members required')
        cursor = 0
        for entry in sorted(entries, key=lambda item: item.header_offset):
            require(entry.header_offset == cursor, 'Stored trace overlapping/gapped local entries refused')
            cursor += 30 + len(entry.filename.encode('ascii')) + entry.file_size
        require(archive.start_dir == cursor, 'Stored trace local/central closure differs')
        manifest_entry = archive.getinfo('manifest.json')
        require(0 < manifest_entry.file_size <= MANIFEST_MAXIMUM_BYTES, 'Stored manifest exceeds byte cap')
        manifest_data = archive.read(manifest_entry)
        require(hashlib.sha256(manifest_data).hexdigest() == descriptor['manifestSHA256'], 'Manifest hash differs')
        manifest = parse(manifest_data)
        require(set(manifest) == {'schema', 'complete', 'leaseId', *expected_bindings, 'members'}
                and manifest['schema'] == 'troop_dds_stored_fit_trace_manifest/1' and manifest['complete'] is True
                and all(manifest[k] == v for k, v in expected_bindings.items())
                and type(manifest['leaseId']) is str and manifest['leaseId'].startswith(expected_bindings['ownerNonce'] + ':'),
                'Closed trace lease/source/recipe/fitter bindings differ')
        require(set(manifest['members']) == set(MEMBERS), 'Exact raw trace manifest required')
        total, result = 0, {}
        for name in MEMBERS:
            row = manifest['members'][name]
            require(set(row) == {'source', 'bytes', 'sha256'}, 'Exact raw trace identity required')
            portable(row['source'])
            require(row['source'] == descriptor['source'].rsplit('/', 1)[0] + '/' + name,
                    'Raw source/member container path substitution refused')
            size = integer(row['bytes'], 0, maximum_raw_bytes)
            total += size
            require(total <= maximum_raw_bytes and archive.getinfo(name).file_size == size, 'Declared raw expansion differs')
            with archive.open(name) as stream:
                data = stream.read(size + 1)
            require(len(data) == size and hashlib.sha256(data).hexdigest() == row['sha256'], 'Raw trace hash/length/CRC differs')
            result[name] = data
        return manifest, result


def seal_batch(root, folder, ledger, caps, expected, cache_anchor=False):
    root, folder = safe(root), safe(folder)
    require(root == ledger.root and folder.is_relative_to(root) and folder != root and ledger.active is not None
            and ledger.can_seal_batch() and set(caps) == set(MEMBERS), 'Only owned active fit lease may seal traces')
    require(set(expected) == set(MEMBERS), 'All captured raw identities required before sealing')
    require(type(cache_anchor) is bool and (not cache_anchor or isinstance(ledger, BatchLedger)),
            'Only explicit batch mode may request a private cache anchor')
    require({p.name for p in folder.iterdir()} == set(MEMBERS), 'Only four fresh closed raw batch files may be sealed')
    identities, stamps = {}, {}
    for name in MEMBERS:
        path = safe(folder / name)
        info = path.stat()
        require(path.is_file() and info.st_nlink == 1 and info.st_size <= integer(caps[name], 0, 64 * 1024 ** 2),
                'Fresh trace raw byte/ownership cap differs')
        stamps[name] = (info.st_size, info.st_mtime_ns, info.st_ino, info.st_dev)
        identities[name] = {'source': relative(root, path), 'bytes': info.st_size, 'sha256': raw_hash(path)}
        require(identities[name] == expected[name], 'Raw trace differs from validated captured bytes before sealing')
    manifest = {'schema': 'troop_dds_stored_fit_trace_manifest/1', 'complete': True,
                'leaseId': ledger.active['leaseId'], **ledger.bindings, 'members': identities}
    manifest_data = json_bytes(manifest)
    require(len(manifest_data) <= MANIFEST_MAXIMUM_BYTES, 'Stored manifest byte cap exceeded')
    destination = folder / 'traces.zip'
    require(not destination.exists(), 'Fresh owned trace container required')
    exact_archive_bytes = 22 + sum(76 + 2 * len(name) + identities[name]['bytes'] for name in MEMBERS)
    exact_archive_bytes += 76 + 2 * len('manifest.json') + len(manifest_data)
    ledger.ensure_write(exact_archive_bytes)
    with zipfile.ZipFile(destination, 'x', compression=zipfile.ZIP_STORED, allowZip64=False) as archive:
        for name in MEMBERS:
            archive.write(folder / name, name)
        archive.writestr('manifest.json', manifest_data)
    descriptor = {'schema': 'troop_dds_stored_fit_trace/1', 'source': relative(root, destination),
                  'sha256': raw_hash(destination), 'bytes': destination.stat().st_size,
                  'manifestSHA256': hashlib.sha256(manifest_data).hexdigest(), 'member': 'input.jsonl'}
    maximum_raw = sum(caps.values())
    read_container(destination, descriptor, ledger.bindings, maximum_raw)
    #Always retain the full simultaneous raw4+ZIP allocated peak observation.
    ticket = ledger.checkpoint_cache_anchor(folder, expected) if cache_anchor else None
    if not cache_anchor:
        ledger.checkpoint()
    # Revalidate ALL raw identities before the first unlink; failure keeps raw evidence.
    for name in MEMBERS:
        info = safe(folder / name).stat()
        require((info.st_size, info.st_mtime_ns, info.st_ino, info.st_dev) == stamps[name]
                and info.st_nlink == 1 and raw_hash(folder / name) == identities[name]['sha256'],
                'Raw trace changed before owned cleanup')
    for name in MEMBERS:
        safe(folder / name).unlink()
    if cache_anchor:
        ledger.close_cache_anchor(ticket, folder)
    traces = {name.removesuffix('.jsonl').removesuffix('.json'): dict(identities[name],
            storage=dict(descriptor, member=name)) for name in MEMBERS if name != 'worker.log'}
    return (traces, ticket) if cache_anchor else traces
