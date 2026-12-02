"""Public WDDM process GPU priority for an explicitly held owned child only.

No handle is opened or owned here. No GPU context, driver/global setting or CPU
priority is changed. Set/get success is not a CUDA/OptiX latency qualification.
"""
import ctypes as C
from ctypes import wintypes as W
import os

BELOW_NORMAL = 1
IDLE = 0


def need(value, message):
    if not value: raise ValueError(message)


class NativeApi:
    def __init__(self):
        need(os.name == 'nt' and C.sizeof(C.c_void_p) == 8, 'Windows64 public GPU-priority API required')
        self.k = C.WinDLL('kernel32.dll', use_last_error=True, winmode=0x800)
        self.g = C.WinDLL('gdi32.dll', winmode=0x800)
        for name, args, result in (
            ('GetProcessId', [W.HANDLE], W.DWORD),
            ('GetProcessTimes', [W.HANDLE, *([C.POINTER(W.FILETIME)]*4)], W.BOOL),
            ('WaitForSingleObject', [W.HANDLE, W.DWORD], W.DWORD),
            ('IsProcessInJob', [W.HANDLE, W.HANDLE, C.POINTER(W.BOOL)], W.BOOL),
            ('GetCurrentProcess', [], W.HANDLE)):
            method = getattr(self.k, name); method.argtypes, method.restype = args, result
        self.g.D3DKMTSetProcessSchedulingPriorityClass.argtypes = [W.HANDLE, C.c_int32]
        self.g.D3DKMTSetProcessSchedulingPriorityClass.restype = C.c_int32
        self.g.D3DKMTGetProcessSchedulingPriorityClass.argtypes = [W.HANDLE, C.POINTER(C.c_int32)]
        self.g.D3DKMTGetProcessSchedulingPriorityClass.restype = C.c_int32

    @staticmethod
    def ok(value, name):
        if not value: raise OSError(C.get_last_error(), name)
        return value

    @staticmethod
    def status(value, name):
        if value != 0: raise OSError('GPU-priority '+name+' NTSTATUS 0x%08X' % (value & 0xffffffff))

    def identity(self, handle):
        creation, ended, kernel, user = (W.FILETIME() for _ in range(4))
        pid = self.ok(self.k.GetProcessId(handle), 'GetProcessId held process')
        self.ok(self.k.GetProcessTimes(handle, C.byref(creation), C.byref(ended), C.byref(kernel), C.byref(user)), 'GetProcessTimes held process')
        return dict(pid=int(pid), creation_filetime=(creation.dwHighDateTime<<32)|creation.dwLowDateTime,
                    live=self.k.WaitForSingleObject(handle, 0) == 258)

    def member(self, handle, job):
        value = W.BOOL()
        self.ok(self.k.IsProcessInJob(handle, job, C.byref(value)), 'Exact held process Job membership')
        return bool(value.value)

    def query(self, handle):
        value = C.c_int32(-1)
        self.status(self.g.D3DKMTGetProcessSchedulingPriorityClass(handle, C.byref(value)), 'get')
        need(0 <= value.value <= 5, 'Unknown public GPU-priority class')
        return int(value.value)

    def set_below_normal(self, handle):
        self.status(self.g.D3DKMTSetProcessSchedulingPriorityClass(handle, BELOW_NORMAL), 'set')

    def set_idle(self, handle):
        self.status(self.g.D3DKMTSetProcessSchedulingPriorityClass(handle, IDLE), 'set idle')


class GpuProcessPriority:
    def __init__(self, process_handle, pid, job_handle, *, api=None):
        need(all(type(x) is int and x > 0 for x in (process_handle, pid, job_handle))
             and pid != os.getpid(), 'Explicit positive held owned child handles/PID required')
        self.process, self.pid, self.job = process_handle, pid, job_handle
        self.api = NativeApi() if api is None else api
        self.identity = self.api.identity(self.process)
        need(self.identity.get('pid') == pid and self.identity.get('live') is True
             and type(self.identity.get('creation_filetime')) is int
             and self.identity['creation_filetime'] > 0, 'Live held child identity required')
        self._held()

    def _held(self):
        need(self.api.identity(self.process) == self.identity and self.api.member(self.process, self.job) is True,
             'Held child identity, liveness or exact Job membership changed')

    def query(self):
        self._held(); value = self.api.query(self.process); self._held()
        need(type(value) is int and 0 <= value <= 5, 'Unknown public GPU-priority class')
        return dict(schema='cat-owned-process-gpu-priority/1', pid=self.pid, process_handle=self.process,
            job_handle=self.job, identity=dict(self.identity), priority_class=value,
            native_api='D3DKMTSet/GetProcessSchedulingPriorityClass',
            scope='Owned process priority only; CUDA/OptiX effect and desktop latency unqualified')

    def set_below_normal(self):
        before = self.query()
        self.api.set_below_normal(self.process)
        self._held(); after = self.query()
        need(after['priority_class'] == BELOW_NORMAL, 'Owned child GPU-priority readback differs')
        return dict(after, original_priority_class=before['priority_class'], requested_priority_class=BELOW_NORMAL)

    def set_idle(self):
        """Select only the explicit Idle class for this same held owned child.

        Admission of the ordinary scope belongs to its retained lease. This
        primitive changes no parent/global priority and grants no memory or
        desktop-responsiveness guarantee; the caller retains both handles.
        """
        before = self.query()
        self.api.set_idle(self.process)
        self._held(); after = self.query()
        need(after['priority_class'] == IDLE, 'Owned child GPU-priority readback differs')
        return dict(after, original_priority_class=before['priority_class'], requested_priority_class=IDLE)
