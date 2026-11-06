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
MAX_MEMBERS, MAX_SECONDS, MAX_ATTEMPTS = 16, .5, 3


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
        waited = self.k.WaitForSingleObject(handle, 0)
        need(waited in (0, 258), 'Process live/exit wait failed: '+str(waited))
        return dict(pid=int(pid), creation_filetime=(creation.dwHighDateTime<<32)|creation.dwLowDateTime,
                    live=waited == 258)

    def membership(self, handle, job):
        value = W.BOOL(); self.ok(self.k.IsProcessInJob(handle, job, C.byref(value)), 'IsProcessInJob exact handle')
        return bool(value.value)

    def private(self, handle):
        value = ProcessMemory(); value.cb = C.sizeof(value)
        self.ok(self.ps.GetProcessMemoryInfo(handle, C.byref(value), value.cb), 'GetProcessMemoryInfo current PrivateUsage')
        return int(value.private)

    def close_process(self, handle): self.ok(self.k.CloseHandle(handle), 'Close owned read-only process handle')


class _MembershipChurn(ValueError):
    def __init__(self, before, after, reason):
        self.before, self.after, self.reason = before, after, reason
        super().__init__('Job membership changed during current-private census: '+repr(
            dict(before_pids=list(before), after_pids=list(after), reason=reason)))


class _ExitedHeldMember(ValueError):
    def __init__(self, pid, identity, member, phase):
        self.pid, self.identity, self.member, self.phase = pid, identity, member, phase
        super().__init__('Exited held Job member: '+repr(dict(pid=pid, identity=identity, membership=member, phase=phase)))


class JobPrivateCommitSampler:
    def __init__(self, job_handle, root_pid, *, api=None, clock=time.perf_counter):
        need(type(job_handle) is int and job_handle > 0 and type(root_pid) is int and root_pid > 0,
             'Positive explicit owned Job handle and root PID required')
        self.job, self.root_pid, self.api, self.clock = job_handle, root_pid, api or NativeApi(), clock
        self._root_identity = None

    def _pids(self):
        values = self.api.job_pids(self.job)
        need(type(values) in (list, tuple) and 1 <= len(values) <= MAX_MEMBERS and
             all(type(p) is int and p > 0 for p in values) and len(set(values)) == len(values)
             and self.root_pid in values, 'Complete unique live Job membership required')
        return tuple(sorted(values))

    def _root_live(self):
        handle = self.api.open_process(self.root_pid)
        primary = None
        try:
            first = self.api.identity(handle)
            need(first.get('pid') == self.root_pid and first.get('live') is True
                 and type(first.get('creation_filetime')) is int and first['creation_filetime'] > 0
                 and (self._root_identity is None or first == self._root_identity)
                 and self.api.membership(handle, self.job), 'Live unchanged Job root required for census retry')
            need(self.api.identity(handle) == first and self.api.membership(handle, self.job),
                 'Job root changed during census retry')
            self._root_identity = first
        except BaseException as error:
            primary = error; raise
        finally:
            try: self.api.close_process(handle)
            except BaseException as error:
                if primary is None: raise
                primary.add_note('Root read-only handle close failed: '+repr(error))

    def _members(self, before):
        members = []
        for pid in before:
            try:
                handle = self.api.open_process(pid)
            except OSError as error:
                code = getattr(error, 'winerror', None) or error.errno
                if pid != self.root_pid and code == 87:
                    after = self._pids()
                    if before != after and pid not in after:
                        raise _MembershipChurn(before, after, 'member-disappeared-before-open') from error
                raise
            primary, first, latest, member, phase = None, None, None, None, 'initial-identity'
            def context():
                return repr(dict(pid=pid, phase=phase, initial_identity=first,
                                 latest_identity=latest, membership=member))
            try:
                first = latest = self._member_identity(handle, pid, phase)
                # A signaled non-root process object can stay in the Job list
                # and retain nonzero PrivateUsage. Read/count that charge;
                # exact membership and identity must still bookend the read.
                need(first['live'] is True or pid != self.root_pid,
                     'Job member identity or membership differs: '+context())
                phase = 'initial-membership'; member = self.api.membership(handle, self.job)
                if member is False: self._exited_member(handle, pid, before, first, phase)
                need(member is True, 'Job member identity or membership differs: '+context())
                if pid == self.root_pid:
                    need(self._root_identity is None or first == self._root_identity, 'Job root identity changed: '+context())
                    self._root_identity = first
                phase = 'private'
                private = self.api.private(handle)
                need(type(private) is int and 0 <= private <= 2**63-1, 'Current private commit counter invalid: '+context())
                phase = 'final-identity'; latest = self._member_identity(handle, pid, phase)
                need(latest['creation_filetime'] == first['creation_filetime'], 'Job member creation identity changed: '+context())
                if first['live'] is True and latest['live'] is False: self._exited_member(handle, pid, before, first, phase)
                need(latest == first, 'Job member exited or identity/membership changed: '+context())
                phase = 'final-membership'; member = self.api.membership(handle, self.job)
                if member is False: self._exited_member(handle, pid, before, first, phase)
                need(member is True, 'Job member exited or identity/membership changed: '+context())
                members.append(dict(pid=pid, creation_filetime=first['creation_filetime'],
                                    private_commit_bytes=private, live=first['live']))
            except BaseException as error:
                primary = error
                # Only documented disappearance-style errors may be classified
                # using a fresh, positive held-handle exit and census proof.
                if isinstance(error, OSError) and (getattr(error, 'winerror', None) or error.errno) in (87, 299):
                    try: self._exited_member(handle, pid, before, first, phase)
                    except BaseException as classified:
                        primary = classified; raise
                error.add_note('Current-private member context: '+context())
                raise
            finally:
                try: self.api.close_process(handle)
                except BaseException as error:
                    if primary is None or isinstance(primary, (_MembershipChurn, _ExitedHeldMember)): raise
                    primary.add_note('Read-only member handle close failed: '+repr(error))
        return members

    def _member_identity(self, handle, pid, phase):
        value = self.api.identity(handle)
        need(type(value) is dict and type(value.get('pid')) is int and value['pid'] == pid and
             type(value.get('creation_filetime')) is int and 0 < value['creation_filetime'] <= 2**64-1 and
             type(value.get('live')) is bool,
             'Invalid Job member identity: '+repr(dict(pid=pid, phase=phase, identity=value))[:512])
        return value

    def _exited_member(self, handle, pid, before, first, phase):
        if pid == self.root_pid: return
        latest = self._member_identity(handle, pid, 'exit-proof-'+phase)
        need(first is None or latest['creation_filetime'] == first['creation_filetime'],
             'Job member creation identity changed during exit proof: '+repr(dict(pid=pid, phase=phase,
                  initial_identity=first, latest_identity=latest)))
        if latest['live'] is not False: return
        member = self.api.membership(handle, self.job)
        need(type(member) is bool, 'Invalid exact Job membership during exit proof')
        # The member handle is still owned here. Its finally must close it
        # successfully before the fresh full-pass census in sample().
        raise _ExitedHeldMember(pid, latest, member, phase)

    def _elapsed(self, began, discarded):
        ended = self.clock()
        need(type(ended) in (int, float) and math.isfinite(ended) and 0 <= ended-began <= MAX_SECONDS,
             'Current-private query stale or clock invalid; discarded_censuses='+repr(discarded))
        return ended

    def sample(self):
        began = self.clock(); discarded = []
        need(type(began) in (int, float) and math.isfinite(began), 'Current-private clock invalid')
        for attempt in range(1, MAX_ATTEMPTS+1):
            try:
                before = self._pids()
                try: members = self._members(before)
                except _ExitedHeldMember as exited:
                    # _members has now closed the validated exited handle;
                    # no partial counter values can reach a successful sum.
                    after = self._pids()
                    if exited.pid in after:
                        need(exited.member is True,
                             'Exited member remains listed without exact Job membership: '+repr(dict(
                                 before_pids=list(before), after_pids=list(after), pid=exited.pid,
                                 identity=exited.identity, phase=exited.phase)))
                        reason = 'held-member-signaled-retained-'+exited.phase
                    else:
                        need(before != after, 'Exited member exclusion census did not change')
                        reason = 'held-member-exited-'+exited.phase+'-after-handle-close'
                    raise _MembershipChurn(before, after, reason) from exited
                after = self._pids()
                if before != after: raise _MembershipChurn(before, after, 'membership-bookends-differ')
            except _MembershipChurn as error:
                discarded.append(dict(attempt=attempt, before_pids=list(error.before),
                    after_pids=list(error.after), reason=error.reason))
                self._root_live()
                ended = self._elapsed(began, discarded)
                if attempt == MAX_ATTEMPTS:
                    raise ValueError('Job membership changed during current-private census after 3 attempts: '+repr(discarded)) from error
                need(ended-began < MAX_SECONDS, 'Current-private query stale or clock invalid; discarded_censuses='+repr(discarded))
                continue  # Discard all prior values; the next pass starts with a fresh full census.
            ended = self._elapsed(began, discarded)
            return dict(schema='cat-job-private-commit-sum/1', accounting=ACCOUNTING, job_handle=self.job,
                private_commit_bytes=sum(m['private_commit_bytes'] for m in members), members=members,
                before_pids=list(before), after_pids=list(after), observed_monotonic_seconds=ended,
                query_seconds=ended-began, atomic_kernel_job_charge=False,
                census_attempts=attempt, discarded_censuses=discarded)
