"""Query-only owned pre-START private-resident accounting, never commit credit.

Native calls are lazy and read only. Single-process ownership is observed at
two non-atomic bookends; this is not an atomic host/child memory snapshot.
EX2 contract: learn.microsoft.com/windows/win32/api/psapi/ns-psapi-process_memory_counters_ex2
Supported update floors: Microsoft KB5030211 (19045.3448), KB5030219 (22621.2283).
"""
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

SCHEMA = "cat-owned-prestart-memory/1"
MAX_PROCESSES = 16384
MAX_QUERY_SECONDS = 1.
COMMIT_REASON = "Process private commit cannot establish Job charge after unsuspended pre-assignment startup"


def need(value, reason):
    if not value: raise ValueError(reason)


def integer(value, maximum=2**64-1, *, positive=False):
    return type(value) is int and (0 < value if positive else 0 <= value) and value <= maximum


def _handle(value):
    need(isinstance(value, int) and not isinstance(value, bool) and integer(int(value), positive=True),
         "Existing positive integer process/Job handle required")
    return int(value)


def _supported_build(build, revision):
    return integer(build) and integer(revision) and (build >= 22631
        or build == 22621 and revision >= 2283 or build == 19045 and revision >= 3448)


class ProcessMemoryEx2(C.Structure):
    _fields_ = [("cb", W.DWORD), ("PageFaultCount", W.DWORD)] + [(name, C.c_size_t) for name in (
        "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
        "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage",
        "PrivateUsage", "PrivateWorkingSetSize")] + [("SharedCommitUsage", C.c_uint64)]


class ProcessEntry(C.Structure):
    _fields_ = [("size", W.DWORD), ("usage", W.DWORD), ("pid", W.DWORD), ("heap", C.c_size_t),
        ("module", W.DWORD), ("threads", W.DWORD), ("parent", W.DWORD), ("priority", W.LONG),
        ("flags", W.DWORD), ("name", W.WCHAR*260)]


class JobPids(C.Structure):
    _fields_ = [("assigned", W.DWORD), ("count", W.DWORD), ("pids", C.c_size_t*2)]


class NativeReadBridge:
    """Only existing owned handles and temporary read-only Toolhelp snapshots."""
    def __init__(self):
        self.job_query_rows = []
        need(os.name == "nt" and C.sizeof(C.c_void_p) == 8 and C.sizeof(ProcessMemoryEx2) == 96
             and C.sizeof(ProcessEntry) == 568 and C.sizeof(JobPids) == 24, "Unsupported native accounting ABI")
        version = sys.getwindowsversion()
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as key:
            revision, kind = winreg.QueryValueEx(key, "UBR")
            build, build_kind = winreg.QueryValueEx(key, "CurrentBuildNumber")
        need(version.major == 10 and version.minor == 0 and version.product_type == 1
             and kind == winreg.REG_DWORD and build_kind == winreg.REG_SZ
             and build == str(version.build) and _supported_build(version.build, revision),
             "Unsupported or unknown Windows EX2 update support")
        self.support_record = dict(supported=True, pointer_bytes=8, ex2_bytes=96,
            offsets=dict(private_commit=72, private_working_set=80, shared_commit=88),
            os_build=version.build, os_revision=revision)
        self.k, self.ps = C.WinDLL("kernel32", use_last_error=True), C.WinDLL("psapi", use_last_error=True)
        for name, args, result in (
            ("WaitForSingleObject", [W.HANDLE, W.DWORD], W.DWORD),
            ("GetProcessId", [W.HANDLE], W.DWORD),
            ("GetProcessTimes", [W.HANDLE, *([C.POINTER(W.FILETIME)]*4)], W.BOOL),
            ("IsProcessInJob", [W.HANDLE, W.HANDLE, C.POINTER(W.BOOL)], W.BOOL),
            ("QueryInformationJobObject", [W.HANDLE, C.c_int, C.c_void_p, W.DWORD, C.POINTER(W.DWORD)], W.BOOL),
            ("CreateToolhelp32Snapshot", [W.DWORD, W.DWORD], W.HANDLE),
            ("Process32FirstW", [W.HANDLE, C.POINTER(ProcessEntry)], W.BOOL),
            ("Process32NextW", [W.HANDLE, C.POINTER(ProcessEntry)], W.BOOL),
            ("CloseHandle", [W.HANDLE], W.BOOL)):
            api = getattr(self.k, name); api.argtypes, api.restype = args, result
        self.ps.GetProcessMemoryInfo.argtypes = [W.HANDLE, C.POINTER(ProcessMemoryEx2), W.DWORD]
        self.ps.GetProcessMemoryInfo.restype = W.BOOL

    @staticmethod
    def _ok(value, name):
        if not value: raise OSError(C.get_last_error(), name)

    def support(self): return dict(self.support_record)

    def identity(self, handle):
        creation, exit_time, kernel, user = (W.FILETIME() for _ in range(4))
        pid = int(self.k.GetProcessId(handle)); self._ok(pid, "GetProcessId")
        self._ok(self.k.GetProcessTimes(handle, C.byref(creation), C.byref(exit_time),
            C.byref(kernel), C.byref(user)), "GetProcessTimes")
        return dict(pid=pid, creation_filetime=(int(creation.dwHighDateTime)<<32)|creation.dwLowDateTime,
            live=self.k.WaitForSingleObject(handle, 0) == 258)

    def memory(self, handle):
        value = ProcessMemoryEx2(); value.cb = C.sizeof(value)
        self._ok(self.ps.GetProcessMemoryInfo(handle, C.byref(value), value.cb), "GetProcessMemoryInfo(EX2)")
        return dict(cb=int(value.cb), working_set_bytes=int(value.WorkingSetSize),
            private_working_set_bytes=int(value.PrivateWorkingSetSize), private_commit_bytes=int(value.PrivateUsage),
            pagefile_commit_bytes=int(value.PagefileUsage), shared_commit_bytes=int(value.SharedCommitUsage))

    def membership(self, process, job):
        result = W.BOOL(); self._ok(self.k.IsProcessInJob(process, job, C.byref(result)), "IsProcessInJob")
        return bool(result.value)

    def job_limits(self, job):
        value = job.usage()  # Existing CappedJob performs exact info9/returned-size checks.
        return {key: value[key] for key in ("limitBytes", "flags", "affinity")}

    def job_processes(self, handle):
        need(len(self.job_query_rows) < 2, "Bounded two-bookend Job query history required")
        value, returned = JobPids(), W.DWORD()
        C.set_last_error(0)
        ok = self.k.QueryInformationJobObject(handle, 3, C.byref(value), C.sizeof(value), C.byref(returned))
        error = C.get_last_error()
        self.job_query_rows.append(dict(schema="cat-job-pid-query/1", job_handle=handle, query_class=3,
            buffer_bytes=C.sizeof(value), returned_bytes=int(returned.value), api_result=int(ok), last_error=error,
            assigned=int(value.assigned), count=int(value.count), capacity=2,
            pids_capacity=list(value.pids), raw_hex=C.string_at(C.byref(value), C.sizeof(value)).hex()))
        self._ok(ok, "QueryInformationJobObject(BasicProcessIdList)")
        need(value.count <= 2 and 8+value.count*8 <= returned.value <= C.sizeof(value), "Invalid Job PID-list extent")
        return dict(assigned=int(value.assigned), count=int(value.count), pids=list(value.pids)[:value.count])

    def census(self):
        handle = self.k.CreateToolhelp32Snapshot(2, 0)
        need(handle not in (None, C.c_void_p(-1).value), "Process census unavailable")
        primary = None
        try:
            entry = ProcessEntry(); entry.size = C.sizeof(entry); result = []
            C.set_last_error(0); current = self.k.Process32FirstW(handle, C.byref(entry))
            while current:
                need(len(result) < MAX_PROCESSES, "Process census exceeds bound")
                result.append((int(entry.pid), int(entry.parent)))
                C.set_last_error(0); current = self.k.Process32NextW(handle, C.byref(entry))
            need(C.get_last_error() == 18, "Process census is incomplete")
            return result
        except BaseException as error:
            primary = error
            raise
        finally:
            if not self.k.CloseHandle(handle):
                error = OSError(C.get_last_error(), "Close owned process census")
                if primary is not None: primary.add_note(str(error))
                else: raise error


def _census(rows, pid):
    need(type(rows) in (list, tuple) and 0 < len(rows) <= MAX_PROCESSES, "Bounded full process census required")
    parents, children = {}, {}
    for row in rows:
        need(type(row) in (list, tuple) and len(row) == 2 and all(integer(v, 2**32-1) for v in row)
             and row[0] not in parents, "Malformed or duplicate process census identity")
        parents[row[0]] = row[1]; children.setdefault(row[1], []).append(row[0])
    need(pid in parents, "Owned live process missing from census")
    need(not children.get(pid), "Owned process has observed descendants")
    raw = json.dumps(sorted(parents.items()), separators=(",", ":")).encode()
    return dict(process_count=len(rows), owned_parent_pid=parents[pid], descendants=[],
        sha256=hashlib.sha256(raw).hexdigest())


def _job_query_snapshot(bridge):
    rows = getattr(bridge, "job_query_rows", [])
    need(type(rows) is list and len(rows) <= 2, "Bounded native Job query diagnostics required")
    keys = {"schema", "job_handle", "query_class", "buffer_bytes", "returned_bytes", "api_result",
            "last_error", "assigned", "count", "capacity", "pids_capacity", "raw_hex"}
    for row in rows:
        need(type(row) is dict and set(row) == keys and row["schema"] == "cat-job-pid-query/1"
             and all(integer(row[key]) for key in keys-{"schema", "api_result", "pids_capacity", "raw_hex"})
             and type(row["api_result"]) is int and -2**31 <= row["api_result"] < 2**31
             and row["query_class"] == 3 and row["buffer_bytes"] == 24 and row["capacity"] == 2
             and type(row["pids_capacity"]) is list and len(row["pids_capacity"]) == 2
             and all(integer(value) for value in row["pids_capacity"])
             and type(row["raw_hex"]) is str and len(row["raw_hex"]) == 48
             and all(c in "0123456789abcdef" for c in row["raw_hex"]), "Malformed native Job query diagnostics")
    raw = json.dumps(rows, separators=(",", ":"), allow_nan=False)
    need(len(raw.encode()) <= 2048, "Native Job query diagnostics exceed2KiB")
    return json.loads(raw)  # Detached bytes/values, never live ctypes storage/history.


def _bookend(bridge, child, job, process_handle, job_handle, pid, expected):
    need(type(child.pid) is int and child.pid == pid and _handle(child._handle) == process_handle
         and _handle(job.handle) == job_handle, "Popen or Job handle identity changed")
    identity = bridge.identity(process_handle)
    need(type(identity) is dict and set(identity) == {"pid", "creation_filetime", "live"}
         and type(identity["pid"]) is int and identity["pid"] == pid
         and integer(identity["creation_filetime"], positive=True) and identity["live"] is True,
         "Owned process identity/liveness unavailable")
    need(bridge.membership(process_handle, job_handle) is True, "Owned process is not in the exact Job")
    limits = bridge.job_limits(job)
    need(type(limits) is dict and limits == expected and all(type(v) is int for v in limits.values()),
         "Exact owned Job budget/flags/affinity changed")
    members = bridge.job_processes(job_handle)
    need(type(members) is dict and set(members) == {"assigned", "count", "pids"}
         and type(members["assigned"]) is type(members["count"]) is int
         and members["assigned"] == members["count"] == 1 and type(members["pids"]) is list
         and len(members["pids"]) == 1 and type(members["pids"][0]) is int and members["pids"] == [pid],
         "Complete single-process owned Job membership required")
    census = _census(bridge.census(), pid)
    need(type(child.pid) is int and child.pid == pid and _handle(child._handle) == process_handle and _handle(job.handle) == job_handle,
         "Popen or Job handle identity changed")
    return dict(identity=identity, membership=True, limits=limits, job_processes=members, census=census)


def read_owned_prestart(child, job, token, *, budget, flags, affinity, clock=time.monotonic, bridge=None):
    """Return bounded proof or zero-credit fallback; cancellation propagates.

    PrivateUsage is telemetry only: unsuspended pre-assignment startup prevents
    attributing that process counter to the Job's charged current commitment.
    """
    result = dict(schema=SCHEMA, complete=False, pid=None, process_handle=None, job_handle=None,
        physical_private_resident_bytes=0, commit_credit_bytes=0, commit_credit_reason=COMMIT_REASON,
        sampled_monotonic=None, query_seconds=0., current_counters={}, ownership={}, reason="unavailable",
        native_job_pid_queries=[])
    current_history = None
    try:
        if bridge is not None:
            bridge.job_query_rows = []; current_history = bridge
        began = clock(); need(type(began) in (int, float) and math.isfinite(began), "Finite monotonic clock required")
        need(all(integer(v, positive=True) for v in (budget, flags, affinity)), "Exact positive accounting policy required")
        pid, process_handle, job_handle = child.pid, _handle(child._handle), _handle(job.handle)
        need(integer(pid, 2**32-1, positive=True) and integer(process_handle, positive=True)
             and integer(job_handle, positive=True), "Existing owned process/Job handles required")
        result.update(pid=pid, process_handle=process_handle, job_handle=job_handle)
        token = Path(token); pending = token.with_name(token.name+".pending")
        def unstarted():
            need(not any(path.exists() or path.is_symlink() for path in (token, pending)), "START or pending token already exists")
        unstarted()
        bridge = NativeReadBridge() if bridge is None else bridge
        bridge.job_query_rows = []  # A reused private bridge must report only THIS read.
        current_history = bridge
        support = bridge.support()
        need(type(support) is dict and set(support) == {"supported", "pointer_bytes", "ex2_bytes", "offsets", "os_build", "os_revision"}
             and support["supported"] is True and type(support["pointer_bytes"]) is type(support["ex2_bytes"]) is int
             and support["pointer_bytes"] == 8 and support["ex2_bytes"] == 96
             and support["offsets"] == dict(private_commit=72, private_working_set=80, shared_commit=88)
             and _supported_build(support["os_build"], support["os_revision"]), "Supported exact96-byte EX2 ABI required")
        expected = dict(limitBytes=budget, flags=flags, affinity=affinity)
        before = _bookend(bridge, child, job, process_handle, job_handle, pid, expected)
        counters = bridge.memory(process_handle); sampled = clock()
        need(type(counters) is dict and set(counters) == {"cb", "working_set_bytes", "private_working_set_bytes",
             "private_commit_bytes", "pagefile_commit_bytes", "shared_commit_bytes"}
             and all(integer(value) for value in counters.values()) and counters["cb"] == 96
             and counters["private_working_set_bytes"] <= min(counters["working_set_bytes"], counters["private_commit_bytes"])
             and counters["private_commit_bytes"] == counters["pagefile_commit_bytes"], "Malformed current EX2 counters")
        after = _bookend(bridge, child, job, process_handle, job_handle, pid, expected)
        unstarted(); ended = clock()
        need(before["identity"] == after["identity"], "Owned process lifetime changed during query")
        need(all(type(v) in (int, float) and math.isfinite(v) for v in (sampled, ended))
             and began <= sampled <= ended and ended-began <= MAX_QUERY_SECONDS, "Accounting sample is slow or nonmonotonic")
        result.update(complete=True, physical_private_resident_bytes=counters["private_working_set_bytes"],
            sampled_monotonic=sampled, query_seconds=ended-began, current_counters=counters,
            ownership=dict(support=support, before=before, after=after), reason=None,
            native_job_pid_queries=_job_query_snapshot(bridge))
        need(len(json.dumps(result, allow_nan=False).encode()) <= 8192, "Accounting receipt exceeds8KiB")
        return result
    except Exception as error:
        result.update(complete=False, physical_private_resident_bytes=0, current_counters={}, ownership={},
            reason=(type(error).__name__+": "+str(error))[:512])
        try: result["native_job_pid_queries"] = _job_query_snapshot(current_history)
        except Exception as diagnostic_error:
            result["reason"] = (result["reason"]+"; diagnostics: "+str(diagnostic_error))[:512]
        return result
