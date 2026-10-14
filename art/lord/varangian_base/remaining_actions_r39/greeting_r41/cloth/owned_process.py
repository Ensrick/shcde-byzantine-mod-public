"""Resource observation through Popen's original Windows handle, never a PID lookup."""
import ctypes
from ctypes import wintypes
from dataclasses import dataclass, asdict
from pathlib import Path
import subprocess
import time


def require(condition, message):
    if not condition:
        raise ValueError(message)


def normalized(value):
    return str(Path(value)).replace('\\', '/').casefold()


@dataclass(frozen=True)
class Identity:
    pid: int
    exe: str
    creation_filetime: int


class MemoryStatus(ctypes.Structure):
    _fields_ = [('dwLength', wintypes.DWORD), ('dwMemoryLoad', wintypes.DWORD),
                ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong),
                ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]


class ProcessMemory(ctypes.Structure):
    _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD),
                ('PeakWorkingSetSize', ctypes.c_size_t), ('WorkingSetSize', ctypes.c_size_t),
                ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t),
                ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t), ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
                ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t),
                ('PrivateUsage', ctypes.c_size_t)]


def filetime(value):
    return (value.dwHighDateTime << 32) | value.dwLowDateTime


class Windows:
    def __init__(self):
        self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self.psapi = ctypes.WinDLL('psapi', use_last_error=True)
        declarations = {
            'QueryFullProcessImageNameW': ([wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)], wintypes.BOOL),
            'GetProcessTimes': ([wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4, wintypes.BOOL),
            'GetProcessId': ([wintypes.HANDLE], wintypes.DWORD),
            'GetPriorityClass': ([wintypes.HANDLE], wintypes.DWORD),
            'WaitForSingleObject': ([wintypes.HANDLE, wintypes.DWORD], wintypes.DWORD),
            'GetExitCodeProcess': ([wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)], wintypes.BOOL),
            'GetSystemTimeAsFileTime': ([ctypes.POINTER(wintypes.FILETIME)], None),
            'GlobalMemoryStatusEx': ([ctypes.POINTER(MemoryStatus)], wintypes.BOOL),
        }
        for name, (args, result) in declarations.items():
            method = getattr(self.kernel, name); method.argtypes = args; method.restype = result
        self.psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessMemory), wintypes.DWORD]
        self.psapi.GetProcessMemoryInfo.restype = wintypes.BOOL

    def check(self, value, operation):
        if not value:
            raise ctypes.WinError(ctypes.get_last_error(), operation)
        return value

    def now(self):
        stamp = wintypes.FILETIME(); self.kernel.GetSystemTimeAsFileTime(ctypes.byref(stamp))
        return filetime(stamp)

    def ram(self):
        value = MemoryStatus(); value.dwLength = ctypes.sizeof(value)
        self.check(self.kernel.GlobalMemoryStatusEx(ctypes.byref(value)), 'GlobalMemoryStatusEx')
        return value.ullAvailPhys / 2 ** 30

    def identity(self, handle):
        pid = self.check(self.kernel.GetProcessId(handle), 'GetProcessId original Popen handle')
        size = wintypes.DWORD(32768); name = ctypes.create_unicode_buffer(size.value)
        self.check(self.kernel.QueryFullProcessImageNameW(handle, 0, name, ctypes.byref(size)), 'QueryFullProcessImageNameW original Popen handle')
        stamps = [wintypes.FILETIME() for _ in range(4)]
        self.check(self.kernel.GetProcessTimes(handle, *[ctypes.byref(stamp) for stamp in stamps]), 'GetProcessTimes original Popen handle')
        return Identity(pid, name.value, filetime(stamps[0]))

    def exited_code(self, handle):
        # Query only the original retained process object. No PID lookup/wait.
        state = self.kernel.WaitForSingleObject(handle, 0)
        if state == 258:  # WAIT_TIMEOUT: child still alive; never forgive query.
            return None
        if state == 0xffffffff:  # WAIT_FAILED: ownership/state is unproved.
            raise ctypes.WinError(ctypes.get_last_error(), 'WaitForSingleObject original Popen handle')
        require(state == 0, 'Original process handle is not signaled or has unexpected wait state')
        code = wintypes.DWORD()
        self.check(self.kernel.GetExitCodeProcess(handle, ctypes.byref(code)), 'GetExitCodeProcess signaled original Popen handle')
        return code.value

    def priority(self, handle):
        return self.check(self.kernel.GetPriorityClass(handle), 'GetPriorityClass original Popen handle')

    def memory(self, handle):
        value = ProcessMemory(); value.cb = ctypes.sizeof(value)
        self.check(self.psapi.GetProcessMemoryInfo(handle, ctypes.byref(value), value.cb), 'GetProcessMemoryInfo original Popen handle')
        return {'working_set_bytes': value.WorkingSetSize, 'private_bytes': value.PrivateUsage,
                'peak_working_set_bytes': value.PeakWorkingSetSize}


def monitor_owned(factory, api, expected_exe, launch_filetime, publish_started, publish_sample,
                  wall_seconds=1500., reserve_gib=2., poll_seconds=.5, clock=time.monotonic, outcome=None):
    """Factory must return this launch's Popen, with its original retained handle.

    Publication and first observation are inside cleanup protection. Even if
    metadata publication/query fails, Popen.kill names our CreateProcess object,
    not an observed/reacquired PID. No STARTED file grants process ownership.
    """
    child = None
    outcome = {} if outcome is None else outcome
    outcome.update(handle_authority='Original subprocess.Popen._handle from this CreateProcess launch; no PID reacquisition',
                   memory_samples=0, minimum_available_ram_gib_observed=None,
                   observed_peak_private_bytes=0, actual_peak_working_set_bytes=0)
    started = clock()
    try:
        child = factory()
        outcome.update(native_launches=1, owned_pid=child.pid)
        handle = getattr(child, '_handle', None)
        require(handle is not None and int(handle) > 0, 'Actual original Windows Popen process handle unavailable')
        initial = api.identity(handle)
        require(initial.pid == child.pid and normalized(initial.exe) == normalized(expected_exe), 'Actual owned Popen identity differs from launch')
        require(launch_filetime <= initial.creation_filetime <= api.now(), 'Actual original child creation is outside this launch')
        require(api.priority(handle) == 0x4000, 'Actual launch priority is not BelowNormal')
        outcome.update(owned_pid=child.pid, actual_native_identity=asdict(initial), priority_readback='BelowNormal')
        publish_started(outcome)
        while child.poll() is None:
            try:
                actual = api.identity(handle)
            except PermissionError as error:
                # Narrow terminal race only, after exact initial ownership proof.
                if getattr(error, 'winerror', None) != 5 or error.strerror != 'QueryFullProcessImageNameW original Popen handle':
                    raise
                code = api.exited_code(handle)
                boundary_started = clock()
                terminal_samples = []
                grace = dict(maximum_seconds=.5, elapsed_seconds=0.,
                             ram_observations=terminal_samples, original_handle_signaled=code is not None)
                outcome['terminal_pre_signal_grace'] = grace
                while code is None and clock() - boundary_started < .5:
                    elapsed = clock() - started
                    remaining = min(.5 - (clock() - boundary_started), wall_seconds - elapsed)
                    ram = api.ram()
                    terminal_samples.append(dict(elapsed_seconds=elapsed, available_ram_gib=ram))
                    outcome['minimum_available_ram_gib_observed'] = ram if outcome['minimum_available_ram_gib_observed'] is None else min(ram, outcome['minimum_available_ram_gib_observed'])
                    grace['elapsed_seconds'] = clock() - boundary_started
                    require(ram >= reserve_gib and remaining > 0, 'Original-handle terminal grace exceeded existing resource policy')
                    try:
                        child.wait(timeout=min(.05, remaining))
                    except subprocess.TimeoutExpired:
                        pass
                    code = api.exited_code(handle)
                    grace.update(elapsed_seconds=clock()-boundary_started, original_handle_signaled=code is not None)
                require(clock() - started <= wall_seconds, 'Original-handle terminal proof exceeded wall cap')
                if code is None:
                    raise  # Still-live or unproved after bounded same-handle wait.
                grace['elapsed_seconds'] = clock() - boundary_started
                outcome['terminal_identity_query_after_exit'] = dict(
                    observed_query_error=repr(error), original_handle_signaled=True,
                    handle_exit_code=code, earlier_exact_identity=asdict(initial))
                break
            require(actual == initial, 'Original Popen handle identity changed')
            ram = api.ram(); elapsed = clock() - started
            memory = api.memory(handle)
            outcome['memory_samples'] += 1
            outcome['minimum_available_ram_gib_observed'] = ram if outcome['minimum_available_ram_gib_observed'] is None else min(ram, outcome['minimum_available_ram_gib_observed'])
            outcome['observed_peak_private_bytes'] = max(outcome['observed_peak_private_bytes'], memory['private_bytes'])
            outcome['actual_peak_working_set_bytes'] = max(outcome['actual_peak_working_set_bytes'], memory['peak_working_set_bytes'])
            reason = 'Owned original Popen child only; available RAM below2GiB reserve' if ram < reserve_gib else 'Owned original Popen child only; wall cap' if elapsed >= wall_seconds else None
            row = {'elapsed_seconds': elapsed, 'available_ram_gib': ram, 'identity_checked': True, **memory}
            if reason:
                child.kill(); outcome['termination'] = reason; row['termination'] = reason
            publish_sample(row)
            if reason:
                break
            try:
                child.wait(timeout=min(poll_seconds, max(.001, wall_seconds - elapsed)))
            except subprocess.TimeoutExpired:
                pass
        outcome['exit_code'] = child.wait(timeout=10)
        if 'terminal_identity_query_after_exit' in outcome:
            require(outcome['exit_code'] == outcome['terminal_identity_query_after_exit']['handle_exit_code'],
                    'Signaled original handle and retained Popen wait exit codes differ')
        outcome['elapsed_seconds'] = clock() - started
        return outcome
    except BaseException:
        # Ownership comes from this factory's retained Popen handle, including
        # failures before identity/publication. It never comes from STARTED.
        if child is not None and child.poll() is None:
            child.kill()
            outcome['exception_cleanup_owned_child_stopped'] = True
        if child is not None:
            child.wait(timeout=10)
        raise
