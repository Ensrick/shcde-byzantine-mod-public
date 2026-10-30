"""Read-only Windows memory/topology probe for the owning supervisor.

GlobalMemoryStatusEx.ullAvailPageFile is the CALLING PROCESS's commit
availability. GetPerformanceInfo supplies the separate system commit budget.
Record ``probe.startup`` once beside the sampled ``probe.snapshot()`` records.
The process count describes this caller's visible namespace; a sandbox can
report a small isolated count even while some memory counters describe the PC.
No API here opens or changes another process, a Job, or process affinity.
"""
import ctypes as C
from ctypes import wintypes as W
from datetime import datetime, timezone
import hashlib
import os
import time


class MemoryStatus(C.Structure):
    _fields_ = [('length', W.DWORD), ('load', W.DWORD)] + [
        (name, C.c_ulonglong) for name in (
            'totalPhysical', 'availablePhysical', 'processCommitLimit',
            'processAvailableCommit', 'totalVirtual', 'availableVirtual',
            'availableExtendedVirtual')]


class PerformanceInfo(C.Structure):
    _fields_ = [('cb', W.DWORD)] + [(name, C.c_size_t) for name in (
        'CommitTotal', 'CommitLimit', 'CommitPeak', 'PhysicalTotal',
        'PhysicalAvailable', 'SystemCache', 'KernelTotal', 'KernelPaged',
        'KernelNonpaged', 'PageSize')] + [(name, W.DWORD) for name in (
            'HandleCount', 'ProcessCount', 'ThreadCount')]


class BasicLimit(C.Structure):
    _fields_ = [
        ('PerProcessUserTimeLimit', C.c_longlong),
        ('PerJobUserTimeLimit', C.c_longlong), ('LimitFlags', W.DWORD),
        ('MinimumWorkingSetSize', C.c_size_t), ('MaximumWorkingSetSize', C.c_size_t),
        ('ActiveProcessLimit', W.DWORD), ('Affinity', C.c_size_t),
        ('PriorityClass', W.DWORD), ('SchedulingClass', W.DWORD)]


class IoCounters(C.Structure):
    _fields_ = [(name, C.c_ulonglong) for name in (
        'ReadOperationCount', 'WriteOperationCount', 'OtherOperationCount',
        'ReadTransferCount', 'WriteTransferCount', 'OtherTransferCount')]


class ExtendedLimit(C.Structure):
    _fields_ = [('BasicLimitInformation', BasicLimit), ('IoInfo', IoCounters)] + [
        (name, C.c_size_t) for name in (
            'ProcessMemoryLimit', 'JobMemoryLimit', 'PeakProcessMemoryUsed',
            'PeakJobMemoryUsed')]


class GroupAffinity(C.Structure):
    _fields_ = [('mask', C.c_size_t), ('group', W.WORD), ('reserved', W.WORD * 3)]


class ProcessorCorePrefix(C.Structure):
    _fields_ = [('flags', C.c_ubyte), ('efficiencyClass', C.c_ubyte),
                ('reserved', C.c_ubyte * 20), ('groupCount', W.WORD)]


STRUCTURE_SIZES = {'MemoryStatus': 64, 'PerformanceInfo': 104, 'BasicLimit': 64,
                   'IoCounters': 48, 'ExtendedLimit': 144, 'GroupAffinity': 16,
                   'ProcessorCorePrefix': 24}
OBSERVED_I9_11900_TOPOLOGY_SHA256 = 'b23ebfe75ed894b1d16908cb6fdce229ce004e22b4ccec48f9624cc77f4ab382'


def _utc():
    return datetime.now(timezone.utc).isoformat()


def affinity_description(mask, cores):
    """Describe a group-zero mask; does not set or recommend an affinity."""
    if type(mask) is not int or not 0 < mask < 2**64:
        raise ValueError('Expected a nonzero 64-bit group-zero affinity mask')
    logical = [bit for bit in range(64) if mask & (1 << bit)]
    matched = [core['coreIndex'] for core in cores if any(
        group['group'] == 0 and group['mask'] & mask for group in core['groups'])]
    covered = 0
    for core in cores:
        for group in core['groups']:
            if group['group'] == 0:
                covered |= group['mask']
    return dict(mask=mask, maskHex=hex(mask), logicalProcessors=logical,
                physicalCoreIndices=matched, physicalCoreCount=len(matched),
                allLogicalProcessorsPresent=(mask & ~covered) == 0)


def _decode_topology(raw):
    """Parse bounded RelationProcessorCore records, including processor groups."""
    offset, cores = 0, []
    while offset < len(raw):
        if len(raw) - offset < 8:
            raise ValueError('Truncated processor relationship header')
        relationship = int.from_bytes(raw[offset:offset+4], 'little')
        size = int.from_bytes(raw[offset+4:offset+8], 'little')
        if relationship != 0 or not 32 <= size <= len(raw) - offset:
            raise ValueError('Unexpected processor relationship or record size')
        prefix = ProcessorCorePrefix.from_buffer_copy(raw, offset+8)
        if not 1 <= prefix.groupCount <= 64 or size != 32 + prefix.groupCount * 16:
            raise ValueError('Invalid processor group count or layout')
        groups = []
        for index in range(prefix.groupCount):
            group = GroupAffinity.from_buffer_copy(raw, offset+32+index*16)
            if not group.mask:
                raise ValueError('Empty processor-core affinity mask')
            groups.append(dict(group=int(group.group), mask=int(group.mask),
                               logicalProcessors=[bit for bit in range(64) if group.mask & (1 << bit)]))
        cores.append(dict(coreIndex=len(cores), smt=bool(prefix.flags & 1),
                          efficiencyClass=int(prefix.efficiencyClass), groups=groups))
        offset += size
    if not cores:
        raise ValueError('Empty processor topology')
    digest = hashlib.sha256(raw).hexdigest()
    return dict(api='GetLogicalProcessorInformationEx(RelationProcessorCore)',
                bytes=len(raw), sha256=digest, cores=cores,
                knownHostTopologyMatches=(digest == OBSERVED_I9_11900_TOPOLOGY_SHA256),
                observedHostTopologySha256=OBSERVED_I9_11900_TOPOLOGY_SHA256,
                originalMask=affinity_description(49152, cores),
                twoPhysicalCoreTrialMask=affinity_description(20480, cores))


class _WindowsApi:
    def __init__(self):
        if os.name != 'nt' or C.sizeof(C.c_void_p) != 8:
            raise RuntimeError('This probe requires 64-bit Windows Python')
        for name, expected in STRUCTURE_SIZES.items():
            if C.sizeof(globals()[name]) != expected:
                raise RuntimeError('Unexpected native layout: ' + name)
        self.kernel = C.WinDLL('kernel32', use_last_error=True)
        self.psapi = C.WinDLL('psapi', use_last_error=True)
        self.kernel.GlobalMemoryStatusEx.argtypes = [C.POINTER(MemoryStatus)]
        self.kernel.GlobalMemoryStatusEx.restype = W.BOOL
        self.psapi.GetPerformanceInfo.argtypes = [C.POINTER(PerformanceInfo), W.DWORD]
        self.psapi.GetPerformanceInfo.restype = W.BOOL
        self.kernel.GetCurrentProcess.argtypes = []
        self.kernel.GetCurrentProcess.restype = W.HANDLE
        self.kernel.IsProcessInJob.argtypes = [W.HANDLE, W.HANDLE, C.POINTER(W.BOOL)]
        self.kernel.IsProcessInJob.restype = W.BOOL
        self.kernel.QueryInformationJobObject.argtypes = [
            W.HANDLE, C.c_int, C.c_void_p, W.DWORD, C.POINTER(W.DWORD)]
        self.kernel.QueryInformationJobObject.restype = W.BOOL
        self.kernel.GetLogicalProcessorInformationEx.argtypes = [
            C.c_int, C.c_void_p, C.POINTER(W.DWORD)]
        self.kernel.GetLogicalProcessorInformationEx.restype = W.BOOL

    @staticmethod
    def _failure(name):
        raise OSError(C.get_last_error(), name + ' failed')

    def memory(self):
        value = MemoryStatus()
        value.length = C.sizeof(value)
        if not self.kernel.GlobalMemoryStatusEx(C.byref(value)):
            self._failure('GlobalMemoryStatusEx')
        return value

    def performance(self):
        value = PerformanceInfo()
        value.cb = C.sizeof(value)
        if not self.psapi.GetPerformanceInfo(C.byref(value), value.cb):
            self._failure('GetPerformanceInfo')
        return value

    def current_job(self):
        in_job = W.BOOL()
        if not self.kernel.IsProcessInJob(self.kernel.GetCurrentProcess(), None, C.byref(in_job)):
            self._failure('IsProcessInJob(current process)')
        result = dict(queriedUtc=_utc(), processId=os.getpid(), inAnyJob=bool(in_job.value),
                      scope='Calling process immediate Job; ancestor/foreign Job limits are not queried')
        if not in_job.value:
            return dict(result, immediateJobPresent=False, memoryLimitsKnown=True,
                        processMemoryLimitEnabled=False, jobMemoryLimitEnabled=False)
        value, returned = ExtendedLimit(), W.DWORD()
        if not self.kernel.QueryInformationJobObject(None, 9, C.byref(value), C.sizeof(value), C.byref(returned)):
            self._failure('QueryInformationJobObject(current immediate Job)')
        if returned.value != C.sizeof(value):
            raise RuntimeError('Unexpected current Job information size')
        flags = int(value.BasicLimitInformation.LimitFlags)
        return dict(result, immediateJobPresent=True, memoryLimitsKnown=True,
                    returnedBytes=int(returned.value), limitFlags=flags, limitFlagsHex=hex(flags),
                    processMemoryLimitEnabled=bool(flags & 0x100), jobMemoryLimitEnabled=bool(flags & 0x200),
                    processMemoryLimit=int(value.ProcessMemoryLimit), jobMemoryLimit=int(value.JobMemoryLimit),
                    peakProcessMemory=int(value.PeakProcessMemoryUsed), peakJobMemory=int(value.PeakJobMemoryUsed),
                    affinity=int(value.BasicLimitInformation.Affinity))

    def topology(self):
        length = W.DWORD()
        C.set_last_error(0)
        ok = self.kernel.GetLogicalProcessorInformationEx(0, None, C.byref(length))
        if ok or C.get_last_error() != 122 or not 32 <= length.value <= 1024*1024:
            raise RuntimeError('Unexpected processor topology sizing result')
        buffer = C.create_string_buffer(length.value)
        if not self.kernel.GetLogicalProcessorInformationEx(0, buffer, C.byref(length)):
            self._failure('GetLogicalProcessorInformationEx')
        return _decode_topology(buffer.raw[:length.value])


class MemoryProbe:
    """Query the caller's budgets without treating process availability as global.

    ``startup`` contains the once-queried immediate Job and CPU topology. Call
    this in the ACTUAL supervisor, recording its process count and execution
    scope. A count >=100 is an admission policy for Root's host test, not a
    universal Windows invariant, and is deliberately not hardcoded here.
    Snapshots use two consecutive read-only APIs, not an atomic joint sample.
    """
    def __init__(self, *, _api=None):
        self._api = _WindowsApi() if _api is None else _api
        self.startup = dict(schema='cat-native-memory-probe-startup/1', queriedUtc=_utc(),
                            processId=os.getpid(), pointerBits=C.sizeof(C.c_void_p)*8,
                            structureSizes=dict(STRUCTURE_SIZES),
                            currentJob=self._api.current_job(), cpuTopology=self._api.topology(),
                            scopeNote='Process/thread counts may be namespace-filtered; record the actual supervisor scope')

    def snapshot(self):
        started = time.perf_counter()
        memory, performance = self._api.memory(), self._api.performance()
        page = int(performance.PageSize)
        if page <= 0 or page & (page-1) or performance.CommitTotal > performance.CommitLimit:
            raise RuntimeError('Invalid native page size or commit accounting')
        pages = {name: int(getattr(performance, name)) for name in (
            'CommitTotal', 'CommitLimit', 'CommitPeak', 'PhysicalTotal', 'PhysicalAvailable',
            'SystemCache', 'KernelTotal', 'KernelPaged', 'KernelNonpaged')}
        global_available = (pages['CommitLimit']-pages['CommitTotal'])*page
        return dict(schema='cat-native-memory-probe/1', observedUtc=_utc(), processId=os.getpid(),
                    monotonicSeconds=started, querySeconds=time.perf_counter()-started,
                    availablePhysical=int(memory.availablePhysical), totalPhysical=int(memory.totalPhysical),
                    processAvailableCommit=int(memory.processAvailableCommit),
                    processCommitLimit=int(memory.processCommitLimit), systemAvailableCommit=global_available,
                    systemCommitTotal=pages['CommitTotal']*page, systemCommitLimit=pages['CommitLimit']*page,
                    systemCommitPeak=pages['CommitPeak']*page, systemCacheBytes=pages['SystemCache']*page,
                    kernelTotalBytes=pages['KernelTotal']*page, kernelPagedBytes=pages['KernelPaged']*page,
                    kernelNonpagedBytes=pages['KernelNonpaged']*page, pageSize=page,
                    performancePhysicalTotal=pages['PhysicalTotal']*page,
                    performanceAvailablePhysical=pages['PhysicalAvailable']*page,
                    processTotalVirtual=int(memory.totalVirtual), processAvailableVirtual=int(memory.availableVirtual),
                    memoryLoadPercent=int(memory.load), scopeProcessCount=int(performance.ProcessCount),
                    scopeThreadCount=int(performance.ThreadCount), scopeHandleCount=int(performance.HandleCount),
                    systemMinusProcessAvailableCommit=global_available-int(memory.processAvailableCommit),
                    performancePages=pages)
