"""Bounded read-only Job-member current PrivateUsage; not kernel Job charge.

Microsoft documents PrivateUsage as current process commit and info3 as the
Job's process list. Stable membership bookends do not make sequential process
reads an atomic aggregate. Keep the real OS Job limit and global reserves.
"""
import ctypes as C
from ctypes import wintypes as W
import math
import os
import time

ACCOUNTING = 'job-member-current-private-sum'
MAX_MEMBERS, MAX_SECONDS = 16, .5


def need(value, reason):
    if not value: raise ValueError(reason)


class ProcessMemory(C.Structure):
    _fields_ = [('cb', W.DWORD), ('faults', W.DWORD)] + [(n, C.c_size_t) for n in (
        'peak_ws', 'ws', 'peak_paged', 'paged', 'peak_nonpaged', 'nonpaged',
        'commit', 'peak_commit', 'private')]


class JobPids(C.Structure):
    _fields_ = [('assigned', W.DWORD), ('count', W.DWORD), ('pids', C.c_size_t*MAX_MEMBERS)]


class NativeApi:
    def __init__(self):
        need(os.name == 'nt' and C.sizeof(C.c_void_p) == 8 and C.sizeof(ProcessMemory) == 80
             and C.sizeof(JobPids) == 136, 'Unsupported current-private ABI')
        self.k, self.ps = C.WinDLL('kernel32', use_last_error=True), C.WinDLL('psapi', use_last_error=True)
        for name, args, result in (
            ('OpenProcess', [W.DWORD, W.BOOL, W.DWORD], W.HANDLE),
            ('GetProcessId', [W.HANDLE], W.DWORD),
            ('GetProcessTimes', [W.HANDLE, *([C.POINTER(W.FILETIME)]*4)], W.BOOL),
            ('WaitForSingleObject', [W.HANDLE, W.DWORD], W.DWORD),
            ('IsProcessInJob', [W.HANDLE, W.HANDLE, C.POINTER(W.BOOL)], W.BOOL),
            ('QueryInformationJobObject', [W.HANDLE, C.c_int, C.c_void_p, W.DWORD, C.POINTER(W.DWORD)], W.BOOL),
            ('CloseHandle', [W.HANDLE], W.BOOL)):
            api = getattr(self.k, name); api.argtypes, api.restype = args, result
        self.ps.GetProcessMemoryInfo.argtypes = [W.HANDLE, C.POINTER(ProcessMemory), W.DWORD]
        self.ps.GetProcessMemoryInfo.restype = W.BOOL

    @staticmethod
    def ok(value, name):
        if not value: raise OSError(C.get_last_error(), name)
        return value

    def job_pids(self, job):
        value, length = JobPids(), W.DWORD()
        self.ok(self.k.QueryInformationJobObject(job, 3, C.byref(value), C.sizeof(value), C.byref(length)),
                'Query exact owned Job process list')
        need(value.assigned == value.count <= MAX_MEMBERS and
             8+int(value.count)*8 <= length.value <= C.sizeof(value), 'Incomplete bounded Job census')
        return list(value.pids)[:value.count]

    def open_process(self, pid):
        # Current Windows requires QUERY_LIMITED_INFORMATION; SYNCHRONIZE is
        # additionally needed for the live-handle check. No VM_READ is needed.
        return self.ok(self.k.OpenProcess(0x1000 | 0x100000, False, pid), 'Open only reported owned Job member')

    def identity(self, handle):
        creation, ended, kernel, user = (W.FILETIME() for _ in range(4))
        pid = self.ok(self.k.GetProcessId(handle), 'GetProcessId')
        self.ok(self.k.GetProcessTimes(handle, C.byref(creation), C.byref(ended), C.byref(kernel), C.byref(user)),
                'GetProcessTimes')
        return dict(pid=int(pid), creation_filetime=(creation.dwHighDateTime<<32)|creation.dwLowDateTime,
                    live=self.k.WaitForSingleObject(handle, 0) == 258)

    def membership(self, handle, job):
        value = W.BOOL(); self.ok(self.k.IsProcessInJob(handle, job, C.byref(value)), 'IsProcessInJob exact handle')
        return bool(value.value)

    def private(self, handle):
        value = ProcessMemory(); value.cb = C.sizeof(value)
        self.ok(self.ps.GetProcessMemoryInfo(handle, C.byref(value), value.cb), 'GetProcessMemoryInfo current PrivateUsage')
        return int(value.private)

    def close_process(self, handle): self.ok(self.k.CloseHandle(handle), 'Close owned read-only process handle')


class JobPrivateCommitSampler:
    def __init__(self, job_handle, root_pid, *, api=None, clock=time.perf_counter):
        need(type(job_handle) is int and job_handle > 0 and type(root_pid) is int and root_pid > 0,
             'Positive explicit owned Job handle and root PID required')
        self.job, self.root_pid, self.api, self.clock = job_handle, root_pid, api or NativeApi(), clock

    def _pids(self):
        values = self.api.job_pids(self.job)
        need(type(values) in (list, tuple) and 1 <= len(values) <= MAX_MEMBERS and
             all(type(p) is int and p > 0 for p in values) and len(set(values)) == len(values)
             and self.root_pid in values, 'Complete unique live Job membership required')
        return tuple(sorted(values))

    def sample(self):
        began = self.clock(); before = self._pids(); members = []
        for pid in before:
            handle = self.api.open_process(pid)
            primary = None
            try:
                first = self.api.identity(handle)
                need(first.get('pid') == pid and first.get('live') is True and
                     type(first.get('creation_filetime')) is int and first['creation_filetime'] > 0
                     and self.api.membership(handle, self.job), 'Job member identity or membership differs')
                private = self.api.private(handle)
                need(type(private) is int and 0 <= private <= 2**63-1, 'Current private commit counter invalid')
                need(self.api.identity(handle) == first and self.api.membership(handle, self.job),
                     'Job member exited or identity/membership changed')
                members.append(dict(pid=pid, creation_filetime=first['creation_filetime'], private_commit_bytes=private))
            except BaseException as error:
                primary = error; raise
            finally:
                try: self.api.close_process(handle)
                except BaseException as error:
                    if primary is None: raise
                    primary.add_note('Read-only member handle close failed: '+repr(error))
        after = self._pids(); ended = self.clock()
        need(before == after, 'Job membership changed during current-private census')
        need(type(began) in (int, float) and type(ended) in (int, float) and math.isfinite(began)
             and math.isfinite(ended) and 0 <= ended-began <= MAX_SECONDS, 'Current-private query stale or clock invalid')
        return dict(schema='cat-job-private-commit-sum/1', accounting=ACCOUNTING, job_handle=self.job,
                    private_commit_bytes=sum(m['private_commit_bytes'] for m in members), members=members,
                    before_pids=list(before), after_pids=list(after), observed_monotonic_seconds=ended,
                    query_seconds=ended-began, atomic_kernel_job_charge=False)
