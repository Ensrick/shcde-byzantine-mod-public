"""Retained Win32 owned-run primitives; initially qualified only with sleepers.

Layouts/ownership follow maintained native_safety_qualification.py and the
compiler-capture resource envelope. Calls occur only on explicit construction.
No PID-based termination, breakaway, inherited Job handles or unchecked close.
"""
import ctypes as C
from ctypes import wintypes as W
import os
from pathlib import Path
import stat
import subprocess
import sys
import time
from dataclasses import dataclass

CAP = 128 * 2**20
GIB = 2**30


def require(value, message):
    if not value:
        raise RuntimeError(message + ' (Win32=' + str(C.get_last_error()) + ')')
    return value


class BasicLimit(C.Structure):
    _fields_ = [('processTime', C.c_longlong), ('jobTime', C.c_longlong), ('flags', W.DWORD),
        ('minWS', C.c_size_t), ('maxWS', C.c_size_t), ('activeProcesses', W.DWORD),
        ('affinity', C.c_size_t), ('priority', W.DWORD), ('scheduling', W.DWORD)]


class IoCounters(C.Structure):
    _fields_ = [(name, C.c_ulonglong) for name in ('readOps', 'writeOps', 'otherOps', 'readBytes', 'writeBytes', 'otherBytes')]


class ExtendedLimit(C.Structure):
    _fields_ = [('basic', BasicLimit), ('io', IoCounters)] + [(name, C.c_size_t) for name in
        ('processMemory', 'jobMemory', 'peakProcessMemory', 'peakJobMemory')]


class MemoryStatus(C.Structure):
    _fields_ = [('length', W.DWORD), ('load', W.DWORD)] + [(name, C.c_ulonglong) for name in
        ('totalPhys', 'availPhys', 'totalPage', 'availPage', 'totalVirtual', 'availVirtual', 'extended')]


class ProcessMemory(C.Structure):
    _fields_ = [('cb', W.DWORD), ('faults', W.DWORD)] + [(name, C.c_size_t) for name in
        ('peakWS', 'ws', 'peakPaged', 'paged', 'peakNonpaged', 'nonpaged', 'pagefile', 'peakPagefile', 'private')]


class Performance(C.Structure):
    _fields_ = [('cb', W.DWORD)] + [(name, C.c_size_t) for name in
        ('commitTotal', 'commitLimit', 'commitPeak', 'physicalTotal', 'physicalAvailable',
         'systemCache', 'kernelTotal', 'kernelPaged', 'kernelNonpaged', 'pageSize')] + [
        ('handles', W.DWORD), ('processes', W.DWORD), ('threads', W.DWORD)]


class AtomicFileInformation(C.Structure):
    _fields_ = [('attributes', W.DWORD), ('created', W.FILETIME),
        ('accessed', W.FILETIME), ('written', W.FILETIME), ('volume', W.DWORD),
        ('sizeHigh', W.DWORD), ('sizeLow', W.DWORD), ('links', W.DWORD),
        ('indexHigh', W.DWORD), ('indexLow', W.DWORD)]


class Native:
    def __init__(self):
        if os.name != 'nt':
            raise RuntimeError('Windows qualification only')
        self.api = C.WinDLL('kernel32', use_last_error=True)
        signatures = {
            'CreateFileW': ([W.LPCWSTR, W.DWORD, W.DWORD, C.c_void_p, W.DWORD, W.DWORD, W.HANDLE], W.HANDLE),
            'GetFileType': ([W.HANDLE], W.DWORD),
            'GetFileInformationByHandle': ([W.HANDLE, C.POINTER(AtomicFileInformation)], W.BOOL),
            'ReadFile': ([W.HANDLE, C.c_void_p, W.DWORD, C.POINTER(W.DWORD), C.c_void_p], W.BOOL),
            'ReplaceFileW': ([W.LPCWSTR, W.LPCWSTR, W.LPCWSTR, W.DWORD, C.c_void_p, C.c_void_p], W.BOOL),
            'CreateJobObjectW': ([C.c_void_p, W.LPCWSTR], W.HANDLE),
            'SetInformationJobObject': ([W.HANDLE, C.c_int, C.c_void_p, W.DWORD], W.BOOL),
            'QueryInformationJobObject': ([W.HANDLE, C.c_int, C.c_void_p, W.DWORD, C.c_void_p], W.BOOL),
            'AssignProcessToJobObject': ([W.HANDLE, W.HANDLE], W.BOOL),
            'TerminateJobObject': ([W.HANDLE, W.UINT], W.BOOL),
            'CloseHandle': ([W.HANDLE], W.BOOL),
            'WaitForSingleObject': ([W.HANDLE, W.DWORD], W.DWORD),
            'GetExitCodeProcess': ([W.HANDLE, C.POINTER(W.DWORD)], W.BOOL),
            'GetProcessTimes': ([W.HANDLE] + [C.POINTER(W.FILETIME)] * 4, W.BOOL),
            'GetProcessId': ([W.HANDLE], W.DWORD),
            'GetCurrentProcess': ([], W.HANDLE),
            'GetProcessAffinityMask': ([W.HANDLE, C.POINTER(C.c_size_t), C.POINTER(C.c_size_t)], W.BOOL),
            'IsProcessInJob': ([W.HANDLE, W.HANDLE, C.POINTER(W.BOOL)], W.BOOL),
            'OpenProcess': ([W.DWORD, W.BOOL, W.DWORD], W.HANDLE),
            'ResumeThread': ([W.HANDLE], W.DWORD),
            'TerminateProcess': ([W.HANDLE, W.UINT], W.BOOL),
            'GlobalMemoryStatusEx': ([C.POINTER(MemoryStatus)], W.BOOL),
            'K32GetProcessMemoryInfo': ([W.HANDLE, C.c_void_p, W.DWORD], W.BOOL),
            'K32GetPerformanceInfo': ([C.c_void_p, W.DWORD], W.BOOL),
        }
        for name, (arguments, result) in signatures.items():
            method = getattr(self.api, name)
            method.argtypes, method.restype = arguments, result

    def identity(self, handle):
        values = [W.FILETIME() for _ in range(4)]
        require(self.api.GetProcessTimes(handle, *[C.byref(v) for v in values]), 'Process creation identity unavailable')
        pid = require(self.api.GetProcessId(handle), 'Retained process PID unavailable')
        created = (values[0].dwHighDateTime << 32) | values[0].dwLowDateTime
        require(created > 0, 'Zero process creation identity')
        return {'pid': int(pid), 'creationFileTime': created}

    def read_owned_atomic_snapshot(self, path, maximum):
        """Read one immutable version of an owned, atomically replaced file.

        The caller owns the canonical parent directory and its sole publisher.
        That publisher writes/closes a sibling and atomically replaces the name;
        it must never mutate a published version in place or through a mapping.
        This is not the static path-identity contract of read_regular.
        READ and DELETE sharing permit a later replacement; WRITE sharing is
        deliberately absent. Identity/size/mtime belong to the one held version,
        not whichever version occupies its pathname after the read. Only an
        open-time ERROR_FILE_NOT_FOUND (2) or ERROR_SHARING_VIOLATION (32),
        before a handle is acquired, may retry: at most three opens total,
        including mixed errors, with 1 ms pauses and a 20 ms retry-admission
        window from the first acquisition failure. Missing bytes are never a
        snapshot: success still requires one real held version. A retry may see
        a later publication; the caller validates its exact identity, sequence
        and original freshness/progress budgets. An OS call/scheduler is not
        preempted by that window. The caller must still charge actual completion
        time against its original pulse freshness, progress and live deadlines.
        No freshness/progress credit or JSON interpretation occurs here. Every
        other error fails closed; reads, bookends and handle close never retry.
        """
        path = Path(path)
        require(type(maximum) is int and 0 < maximum <= 4096, 'Bounded owned snapshot extent')
        require(path.is_absolute() and path.parent.resolve() == path.parent
                and not path.parent.is_symlink(), 'Exact owned snapshot parent')
        parent = path.parent.lstat()
        require(stat.S_ISDIR(parent.st_mode) and not getattr(parent, 'st_file_attributes', 0) & 0x400,
                'Owned snapshot parent must be an ordinary directory')
        parent_identity = parent.st_dev, parent.st_ino
        acquisition_started = None
        for attempt in range(3):
            if acquisition_started is not None:
                elapsed = time.perf_counter() - acquisition_started
                if not 0 <= elapsed < .020:
                    failure.add_note('Owned atomic snapshot acquisition retry window expired; no progress credit')
                    raise failure
            C.set_last_error(0)
            # GENERIC_READ; FILE_SHARE_READ|FILE_SHARE_DELETE; OPEN_EXISTING;
            # FILE_FLAG_OPEN_REPARSE_POINT rejects rather than follows a leaf link.
            handle = self.api.CreateFileW(str(path), 0x80000000, 0x1 | 0x4, None, 3, 0x00200000, None)
            error = C.get_last_error()
            if handle is not None and int(handle) != C.c_void_p(-1).value:
                break
            failure = C.WinError(error)
            failure.add_note('Owned atomic snapshot open: '+str(path)+' (Win32='+str(error)+')')
            if error not in (2, 32) or attempt == 2:
                raise failure
            if acquisition_started is None:
                acquisition_started = time.perf_counter()
            time.sleep(.001)
        primary = None
        try:
            require(self.api.GetFileType(handle) == 1, 'Owned snapshot must be a disk file')
            before = AtomicFileInformation()
            require(self.api.GetFileInformationByHandle(handle, C.byref(before)), 'Read owned snapshot handle identity')
            extent = (int(before.sizeHigh) << 32) | int(before.sizeLow)
            index = (int(before.indexHigh) << 32) | int(before.indexLow)
            require(not int(before.attributes) & (0x10 | 0x400) and index != 0
                    and 0 < extent <= maximum and int(before.links) <= 1,
                    'Bounded regular non-reparse owned snapshot version required')
            mark = (int(before.volume), index, extent,
                    int(before.created.dwHighDateTime), int(before.created.dwLowDateTime),
                    int(before.written.dwHighDateTime), int(before.written.dwLowDateTime))
            data, count = C.create_string_buffer(maximum+1), W.DWORD()
            C.set_last_error(0)
            ok = bool(self.api.ReadFile(handle, data, maximum+1, C.byref(count), None))
            error = C.get_last_error()
            if not ok:
                failure = C.WinError(error)
                failure.add_note('Owned atomic snapshot read (Win32='+str(error)+')')
                raise failure
            after = AtomicFileInformation()
            require(self.api.GetFileInformationByHandle(handle, C.byref(after)), 'Read owned snapshot handle bookend')
            current = (int(after.volume), (int(after.indexHigh) << 32) | int(after.indexLow),
                       (int(after.sizeHigh) << 32) | int(after.sizeLow),
                       int(after.created.dwHighDateTime), int(after.created.dwLowDateTime),
                       int(after.written.dwHighDateTime), int(after.written.dwLowDateTime))
            require(current == mark and not int(after.attributes) & (0x10 | 0x400)
                    and int(after.links) <= 1 and int(count.value) == extent,
                    'Owned snapshot handle changed or read extent differs')
            # Deletion/replacement may reduce this version's link count to zero.
            # Its identity/data remain readable through the retained DELETE-share
            # handle; requiring the pathname to retain this inode would be wrong.
            final_parent = path.parent.lstat()
            require(stat.S_ISDIR(final_parent.st_mode)
                    and not getattr(final_parent, 'st_file_attributes', 0) & 0x400
                    and (final_parent.st_dev, final_parent.st_ino) == parent_identity,
                    'Owned snapshot directory changed')
            return data.raw[:extent]
        except BaseException as failure:
            primary = failure
            raise
        finally:
            C.set_last_error(0)
            closed = bool(self.api.CloseHandle(handle))
            error = C.get_last_error()
            if not closed:
                failure = C.WinError(error)
                failure.add_note('Owned atomic snapshot handle close (Win32='+str(error)+'); no retry')
                if primary is not None:
                    primary.add_note(str(failure))
                else:
                    raise failure

    def replace_owned_snapshot(self, pending, target):
        """Publish one closed sibling over an existing owned pulse, without retry.

        Only the sole publisher of this canonical private directory may call.
        Both leaves must already be regular, non-reparse, bounded pulse files;
        pending must be target's exact .pending sibling. Initial publication is
        deliberately handled by the caller's existing Path.replace operation.
        ReplaceFileW flags0 permits the qualified READ/DELETE-share snapshot
        handle to retain the old version; it does not weaken its no-WRITE rule.
        An OS failure can leave partial target/pending state. Propagate it once
        and preserve those observations: never retry, clean up or invent rollback.
        This primitive supplies no pulse freshness/sequence/progress credit.
        """
        pending, target = Path(pending), Path(target)
        require(target.is_absolute() and pending == target.with_name(target.name+'.pending')
                and pending.parent == target.parent and target.parent.resolve() == target.parent
                and not target.parent.is_symlink(), 'Exact same-parent owned pulse replacement')
        parent = target.parent.lstat()
        require(stat.S_ISDIR(parent.st_mode) and not getattr(parent, 'st_file_attributes', 0) & 0x400,
                'Ordinary owned pulse directory required')
        parent_identity = parent.st_dev, parent.st_ino
        for path in (pending, target):
            info = path.lstat()
            require(stat.S_ISREG(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400
                    and 0 < info.st_size <= 4096, 'Regular non-reparse bounded pulse pair required')
        C.set_last_error(0)
        ok = bool(self.api.ReplaceFileW(str(target), str(pending), None, 0, None, None))
        error = C.get_last_error()
        if not ok:
            failure = C.WinError(error)
            failure.add_note('Owned existing-pulse ReplaceFileW failed (Win32='+str(error)+'); no retry/cleanup')
            raise failure
        final_parent = target.parent.lstat()
        require(stat.S_ISDIR(final_parent.st_mode)
                and not getattr(final_parent, 'st_file_attributes', 0) & 0x400
                and (final_parent.st_dev, final_parent.st_ino) == parent_identity,
                'Owned pulse directory changed during publication')

    def process_image(self, handle):
        """Read an image name through a caller-retained or current-process handle.

        The caller retains handle ownership and supplies process query rights.
        Success binds the raw OS Win32 path to the same PID/creation identity
        before and after the query. No handle is opened or closed, and the path
        is neither normalized nor replaced with an interpreter/module fallback.
        The reported count is UTF-16 code units, excluding the terminating NUL.
        The optional signature is configured only when this method is called.
        Contract: https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-queryfullprocessimagenamew
        """
        before = self.identity(handle)
        query = self.api.QueryFullProcessImageNameW
        query.argtypes = [W.HANDLE, W.DWORD, W.LPWSTR, C.POINTER(W.DWORD)]
        query.restype = W.BOOL
        capacity = 32768
        require(C.sizeof(W.WCHAR) == 2, 'Process image requires UTF-16 WCHAR units')
        buffer = C.create_unicode_buffer(capacity)
        C.memset(buffer, 0xff, C.sizeof(buffer))  # A missing terminator cannot borrow a zero-filled tail.
        count = W.DWORD(capacity)
        C.set_last_error(0)
        ok = bool(query(handle, 0, buffer, C.byref(count)))
        error = C.get_last_error()
        if not ok:
            raise RuntimeError('Retained process image query failed (Win32=' + str(error) + ')')
        reported = int(count.value)
        require(0 < reported < capacity and buffer[reported] == '\0', 'Process image count or terminator invalid')
        raw = C.string_at(C.addressof(buffer), reported * 2)
        path = raw.decode('utf-16-le', errors='surrogatepass')
        require('\0' not in path and len(path.encode('utf-16-le', errors='surrogatepass')) == reported * 2,
                'Process image UTF-16 count differs')
        require(self.identity(handle) == before, 'Retained process image identity changed')
        return {'identity': before, 'path': path, 'queryFlags': 0, 'reportedCharacters': reported}

    def member(self, handle, job):
        snapshot = self.member_snapshot(handle, job)
        require(snapshot['querySucceeded'], 'Exact Job membership unavailable')
        return snapshot['inJob']

    def member_snapshot(self, handle, job):
        value = W.BOOL()
        C.set_last_error(0)
        ok = bool(self.api.IsProcessInJob(handle, job, C.byref(value)))
        error = C.get_last_error()
        return dict(querySucceeded=ok, win32Error=error, inJob=bool(value.value) if ok else None)

    def sample(self, processes=()):
        began = time.perf_counter()
        status, perf = MemoryStatus(), Performance()
        status.length, perf.cb = C.sizeof(status), C.sizeof(perf)
        require(self.api.GlobalMemoryStatusEx(C.byref(status)), 'Host memory query failed')
        require(self.api.K32GetPerformanceInfo(C.byref(perf), C.sizeof(perf)), 'System commit query failed')
        owned_ws = owned_private = 0
        for process in processes:
            row = ProcessMemory()
            row.cb = C.sizeof(row)
            require(self.api.K32GetProcessMemoryInfo(process.handle, C.byref(row), C.sizeof(row)), 'Current owned private/WS query failed')
            owned_ws += int(row.ws)
            owned_private += int(row.private)
        finished = time.perf_counter()
        if (finished-began > .5 or status.totalPhys == 0 or status.totalPage == 0 or perf.pageSize == 0
                or status.availPhys > status.totalPhys or perf.commitTotal > perf.commitLimit):
            raise RuntimeError('Slow/incoherent host memory query')
        return dict(measuredAt=began, querySeconds=finished-began, ownedAt=finished,
            totalPhysical=int(status.totalPhys), availablePhysical=int(status.availPhys),
            processCommitLimit=int(status.totalPage), processAvailableCommit=int(status.availPage),
            systemCommitLimit=int(perf.commitLimit*perf.pageSize), systemCommitTotal=int(perf.commitTotal*perf.pageSize),
            systemAvailableCommit=int((perf.commitLimit-perf.commitTotal)*perf.pageSize),
            ownedWS=owned_ws, ownedPrivate=owned_private, osProcessCount=int(perf.processes))

    def open_proof(self, identity):
        handle = require(self.api.OpenProcess(0x100000 | 0x1000, False, identity['pid']), 'Open reported helper read-only')
        process = RetainedProcess(self, handle, None, identity)
        try:
            require(self.identity(handle) == identity, 'Reported helper creation identity differs')
            return process
        except BaseException as original:
            try:
                process.close()
            except BaseException as cleanup:
                original.add_note('Read-only proof cleanup: ' + str(cleanup))
            raise

    def spawn_suspended(self, argv, root, job):
        # _winapi returns BOTH retained handles; no Popen primary-thread loss.
        # No handle inheritance: a helper cannot retain its own kill-on-close Job.
        import _winapi
        env = os.environ.copy()
        env.update(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false', DOTNET_GENERATE_ASPNET_CERTIFICATE='false',
                   PYTHONDONTWRITEBYTECODE='1', TEMP=str(root / 'temp'), TMP=str(root / 'temp'))
        startup = subprocess.STARTUPINFO()
        startup.dwFlags = subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
        ph, th, pid, _ = _winapi.CreateProcess(str(Path(sys.executable).resolve()),
            subprocess.list2cmdline(argv), None, None, False,
            0x4 | subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS,
            env, str(root), startup)
        process = RetainedProcess(self, ph, th, {'pid': int(pid), 'creationFileTime': None})
        try:
            process.identity = self.identity(ph)
            process.record['identity'] = process.identity
            require(process.identity['pid'] == pid, 'Created helper identity differs')
            require(self.api.AssignProcessToJobObject(job.handle, ph), 'Assign suspended helper before resume')
            process.assigned = True
            require(self.member(ph, job.handle), 'New helper not in exact Job')
            C.set_last_error(0)
            resume = int(self.api.ResumeThread(th))
            resume_error = C.get_last_error()
            process.record['resumeThread'] = dict(previousSuspendCount=resume,
                win32Error=resume_error, expectedPreviousSuspendCount=1)
            require(resume == 1, 'Unexpected suspended helper resume result: previousSuspendCount='
                + str(resume) + ', expected=1, recordedWin32=' + str(resume_error))
            process.close_thread()
            return process
        except BaseException as original:
            # This handle came directly from our CreateProcess; never target a PID.
            for label, action in (
                ('stop created process', lambda: require(self.api.TerminateProcess(ph, 125),
                    'Stop only own never-assigned suspended process') if not process.assigned else job.stop()),
                ('finite created-process wait', lambda: process.wait(750)),
                ('created process/thread handles', process.close),
            ):
                try:
                    action()
                except BaseException as cleanup:
                    original.add_note(label + ': ' + str(cleanup))
            raise


class RetainedProcess:
    def __init__(self, native, handle, thread, identity):
        self.native, self.handle, self.thread, self.identity = native, handle, thread, identity
        self.assigned = False
        self.record = dict(identity=identity, processHandleClosed=False, threadHandleClosed=thread is None,
                           processCloseAttempted=False, threadCloseAttempted=thread is None)

    def poll(self):
        result = self.native.api.WaitForSingleObject(self.handle, 0)
        if result == 0x102:
            return None
        require(result == 0, 'Retained process wait failed')
        code = W.DWORD()
        require(self.native.api.GetExitCodeProcess(self.handle, C.byref(code)), 'Retained process exit unavailable')
        require(self.native.identity(self.handle) == self.identity, 'Retained process identity changed')
        self.record.update(signaled=True, exitCode=int(code.value), identityExact=True)
        return int(code.value)

    def wait(self, milliseconds):
        result = self.native.api.WaitForSingleObject(self.handle, milliseconds)
        require(result == 0, 'Owned process failed finite exit wait')
        return self.poll()

    def close_thread(self):
        if self.thread is not None:
            if self.record['threadCloseAttempted']:
                raise RuntimeError('Previous thread close failed; no hidden retry')
            self.record['threadCloseAttempted'] = True
            require(self.native.api.CloseHandle(self.thread), 'Close retained primary-thread handle')
            self.thread = None
            self.record['threadHandleClosed'] = True

    def close(self):
        errors = []
        try:
            self.close_thread()
        except BaseException as error:
            errors.append(str(error))
        if self.handle is not None:
            try:
                if self.record['processCloseAttempted']:
                    raise RuntimeError('Previous process close failed; no hidden retry')
                self.record['processCloseAttempted'] = True
                require(self.native.api.CloseHandle(self.handle), 'Close retained process handle')
                self.handle = None
                self.record['processHandleClosed'] = True
            except BaseException as error:
                errors.append(str(error))
        if errors:
            raise RuntimeError('; '.join(errors))


@dataclass(frozen=True)
class RunLimits:
    job_bytes: int
    process_bytes: int
    cpu_count: int = 1

    def __post_init__(self):
        if (type(self.job_bytes) is not int or type(self.process_bytes) is not int
                or not 0 < self.process_bytes <= self.job_bytes
                or type(self.cpu_count) is not int or not 1 <= self.cpu_count <= 2):
            raise ValueError('Invalid fixed owned-run limits')


class OwnedRunJob:
    FLAGS = 0x2000 | 0x100 | 0x200 | 0x10 | 0x20

    def __init__(self, native, limits):
        if type(limits) is not RunLimits:
            raise ValueError('Exact immutable RunLimits required')
        limits.__post_init__()
        self.native = native
        self.limits = limits
        self.handle = require(native.api.CreateJobObjectW(None, None), 'Create own retained Job')
        self.record = dict(capBytes=limits.job_bytes, processCapBytes=limits.process_bytes,
                           closeAttempted=False, closeSucceeded=False,
                           terminateAttempted=False, terminateSucceeded=False)
        self._stop_attempted = self._close_attempted = False
        try:
            process, system = C.c_size_t(), C.c_size_t()
            require(native.api.GetProcessAffinityMask(native.api.GetCurrentProcess(), C.byref(process), C.byref(system)), 'Read allowed CPU affinity')
            allowed = int(process.value)
            affinity = 0
            for _ in range(limits.cpu_count):
                bit = allowed & -allowed
                require(bit, 'Insufficient allowed CPUs')
                affinity |= bit
                allowed &= ~bit
            require(affinity, 'No allowed CPU')
            row = ExtendedLimit()
            row.basic.flags, row.basic.affinity, row.basic.priority = self.FLAGS, affinity, subprocess.BELOW_NORMAL_PRIORITY_CLASS
            row.processMemory, row.jobMemory = limits.process_bytes, limits.job_bytes
            require(native.api.SetInformationJobObject(self.handle, 9, C.byref(row), C.sizeof(row)), 'Set fixed tiny Job caps')
            actual = self.usage()
            require(actual['flags'] == self.FLAGS and actual['processCapBytes'] == limits.process_bytes and actual['capBytes'] == limits.job_bytes
                    and actual['affinity'] == affinity and actual['priority'] == subprocess.BELOW_NORMAL_PRIORITY_CLASS,
                    'Actual tiny Job limits differ')
            self.record['effectiveLimits'] = actual
        except BaseException as original:
            try:
                self.close()
            except BaseException as cleanup:
                original.add_note('Job-construction cleanup: ' + str(cleanup))
            raise

    def usage(self):
        row = ExtendedLimit()
        require(self.native.api.QueryInformationJobObject(self.handle, 9, C.byref(row), C.sizeof(row), None), 'Read tiny Job limits/peaks')
        return dict(flags=int(row.basic.flags), processCapBytes=int(row.processMemory), capBytes=int(row.jobMemory),
            affinity=int(row.basic.affinity), priority=int(row.basic.priority), peakProcessCommit=int(row.peakProcessMemory),
            peakJobCommit=int(row.peakJobMemory))

    def members_snapshot(self, capacity=8):
        # Capacity bounds this metadata buffer, never a Job resource allowance.
        # Defaults and fields preserve existing tiny/borrowed-Root callers. Do
        # not depend on self.limits: Root readbacks borrow only the live handle.
        require(type(capacity) is int and 1 <= capacity <= 32, 'Bounded Job PID-list capacity')
        require(self.handle is not None, 'A retained owned Job handle is required for the PID-list query')
        data = C.create_string_buffer(8 + capacity*C.sizeof(C.c_size_t))
        returned = W.DWORD()
        C.set_last_error(0)
        began = time.perf_counter()
        ok = bool(self.native.api.QueryInformationJobObject(self.handle, 3, data, C.sizeof(data), C.byref(returned)))
        error = C.get_last_error()
        elapsed = time.perf_counter()-began
        assigned, count = C.cast(data, C.POINTER(W.DWORD))[0:2]
        values = (C.c_size_t * min(count, capacity)).from_buffer(data, 8)
        return dict(querySucceeded=ok, win32Error=error, returnedLength=int(returned.value),
            infoClass=3, queriedJobHandle=int(self.handle), bufferBytes=C.sizeof(data),
            sizeofDWORD=C.sizeof(W.DWORD), sizeofULONG_PTR=C.sizeof(C.c_size_t),
            rawBufferHex=data.raw.hex(), assigned=int(assigned), count=int(count),
            decodedPids=[int(v) for v in values], decodedTruncated=count > capacity, querySeconds=elapsed)

    @staticmethod
    def members_from_snapshot(snapshot, maximum=8):
        require(type(maximum) is int and 1 <= maximum <= 32, 'Bounded Job PID-list maximum')
        require(snapshot['querySucceeded'] and snapshot['assigned'] == snapshot['count']
                and snapshot['count'] <= maximum and not snapshot['decodedTruncated'],
                'Incomplete/oversize tiny Job membership')
        return sorted(snapshot['decodedPids'])

    def members(self):
        return self.members_from_snapshot(self.members_snapshot())

    def stop(self):
        if self._stop_attempted:
            raise RuntimeError('Repeated native cancellation is not allowed')
        self._stop_attempted = True
        self.record['terminateAttempted'] = True
        ok = bool(self.native.api.TerminateJobObject(self.handle, 123))
        self.record.update(terminateSucceeded=ok, terminateError=0 if ok else C.get_last_error())
        require(ok, 'Terminate exact owned tiny Job')

    def close(self):
        if self._close_attempted:
            if not self.record['closeSucceeded']:
                raise RuntimeError('Previous Job close failed; no hidden retry')
            return
        self._close_attempted = True
        self.record['closeAttempted'] = True
        ok = bool(self.native.api.CloseHandle(self.handle))
        self.record.update(closeSucceeded=ok, closeError=0 if ok else C.get_last_error())
        require(ok, 'Close exact owned kill-on-close Job')
        self.handle = None
