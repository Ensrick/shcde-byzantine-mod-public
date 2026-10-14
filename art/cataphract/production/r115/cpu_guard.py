"""Bound only this Windows worker, with correctly typed native readback."""
import ctypes, os

def bound_current_process():
    if os.name != 'nt': raise RuntimeError('R115 worker expects the configured Windows host')
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GetCurrentProcess.argtypes = []
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    kernel.GetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), ctypes.POINTER(ctypes.c_size_t)]
    kernel.GetProcessAffinityMask.restype = ctypes.c_int
    kernel.SetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
    kernel.SetProcessAffinityMask.restype = ctypes.c_int
    handle = kernel.GetCurrentProcess()
    process_mask, system_mask = ctypes.c_size_t(), ctypes.c_size_t()
    if not kernel.GetProcessAffinityMask(handle, ctypes.byref(process_mask), ctypes.byref(system_mask)):
        raise ctypes.WinError(ctypes.get_last_error())
    original = process_mask.value
    preferred = 1 << 15
    requested = preferred if original & preferred else original & -original
    if not requested or not kernel.SetProcessAffinityMask(handle, requested):
        raise ctypes.WinError(ctypes.get_last_error())
    if not kernel.GetProcessAffinityMask(handle, ctypes.byref(process_mask), ctypes.byref(system_mask)):
        raise ctypes.WinError(ctypes.get_last_error())
    if process_mask.value != requested or requested.bit_count() != 1:
        raise RuntimeError('Owned worker affinity readback differs')
    return {'original_process_mask': original, 'requested_mask': requested,
            'actual_process_mask': process_mask.value, 'logical_cpus': 1, 'native_readback': True}
