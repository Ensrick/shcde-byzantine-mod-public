"""Read-only Windows commit-memory gate; never changes other apps or system settings."""
import ctypes, shutil
from pathlib import Path
class Performance(ctypes.Structure):
    _fields_=[('cb',ctypes.c_ulong)]+[(n,ctypes.c_size_t) for n in
        ('CommitTotal','CommitLimit','CommitPeak','PhysicalTotal','PhysicalAvailable','SystemCache','KernelTotal','KernelPaged','KernelNonpaged','PageSize')]+[(n,ctypes.c_ulong) for n in ('HandleCount','ProcessCount','ThreadCount')]
def snapshot(folder):
    p=Performance();p.cb=ctypes.sizeof(p)
    if not ctypes.windll.psapi.GetPerformanceInfo(ctypes.byref(p),p.cb):raise ctypes.WinError()
    return {'availableCommitBytes':int((p.CommitLimit-p.CommitTotal)*p.PageSize),
            'availablePhysicalBytes':int(p.PhysicalAvailable*p.PageSize),
            'diskFreeBytes':shutil.disk_usage(Path(folder)).free}
def require(folder,minimum_commit=8*2**30,minimum_disk=4*2**30,read=snapshot):
    s=read(folder)
    if s['availableCommitBytes']<minimum_commit or s['diskFreeBytes']<minimum_disk:
        raise RuntimeError('RESOURCE GATE refuses new work: '+str(s))
    return s
