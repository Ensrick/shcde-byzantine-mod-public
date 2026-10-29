"""Bounded read-only Win32 region metadata for the exact owned Blender process.

No page contents, memory dump, debugger injection, process writes or suspension.
VirtualQueryEx reports committed virtual regions, not physical residency/leaks.
"""
from pathlib import Path
import argparse,collections,ctypes,datetime,hashlib,json,time

class Region(ctypes.Structure):
    _fields_=[('base',ctypes.c_void_p),('allocation',ctypes.c_void_p),('allocation_protect',ctypes.c_ulong),('partition',ctypes.c_ushort),('size',ctypes.c_size_t),('state',ctypes.c_ulong),('protect',ctypes.c_ulong),('kind',ctypes.c_ulong)]
assert ctypes.sizeof(ctypes.c_void_p)==8 and ctypes.sizeof(Region)==48
k=ctypes.WinDLL('kernel32',use_last_error=True)
k.OpenProcess.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];k.OpenProcess.restype=ctypes.c_void_p
k.CloseHandle.argtypes=[ctypes.c_void_p]
k.VirtualQueryEx.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.POINTER(Region),ctypes.c_size_t];k.VirtualQueryEx.restype=ctypes.c_size_t
k.QueryFullProcessImageNameW.argtypes=[ctypes.c_void_p,ctypes.c_ulong,ctypes.c_wchar_p,ctypes.POINTER(ctypes.c_ulong)]
k.GetProcessTimes.argtypes=[ctypes.c_void_p]+[ctypes.POINTER(ctypes.c_ulonglong)]*4

def query(handle,address):
    value=Region();size=k.VirtualQueryEx(handle,ctypes.c_void_p(address),ctypes.byref(value),ctypes.sizeof(value))
    if not size:
        error=ctypes.get_last_error()
        if error==87:return None
        raise OSError(error,'VirtualQueryEx failed')
    assert size==48 and value.size>0 and (value.base or 0)+value.size>address
    return value
def main():
    p=argparse.ArgumentParser();p.add_argument('--bank');p.add_argument('--out');p.add_argument('--test',action='store_true');a=p.parse_args()
    if a.test:
        import os
        handle=k.OpenProcess(0x0400,False,os.getpid());assert handle
        try:
            first=query(handle,0);assert first and (first.base or 0)==0 and first.state==0x10000
            buffer=ctypes.create_string_buffer(65536);v=query(handle,ctypes.addressof(buffer));assert v and v.state==0x1000 and v.kind==0x20000
            assert v.base<=ctypes.addressof(buffer)<v.base+v.size
        finally:k.CloseHandle(handle)
        print('PASS actual x64 Win32 structure/query/current-process buffer controls; no foreign process altered');return
    if not a.bank or not a.out:p.error('--bank/--out required')
    root=Path(__file__).resolve().parents[3]/'_work/cataphract-full-variants-20261028'
    bank=Path(a.bank).resolve();out=Path(a.out).resolve()
    assert bank.is_relative_to(root) and out.is_relative_to(root) and not out.exists()
    job=json.loads((bank/'JOB.json').read_text(encoding='utf8'))
    assert job['source']=='826179ba507e59334417179da7214797dd2d8a75' and not job.get('finished')
    handle=k.OpenProcess(0x0400,False,job['pid']);assert handle,'Cannot query owned renderer'
    started=time.monotonic();totals=collections.Counter();groups=collections.Counter();count=0
    try:
        name=ctypes.create_unicode_buffer(1024);length=ctypes.c_ulong(len(name));assert k.QueryFullProcessImageNameW(handle,0,name,ctypes.byref(length))
        assert Path(name.value)==Path('C:/Program Files/Blender Foundation/Blender 4.4/blender.exe')
        times=[ctypes.c_ulonglong() for _ in range(4)];assert k.GetProcessTimes(handle,*[ctypes.byref(v) for v in times])
        assert abs(times[0].value/1e7-11644473600-job['started'])<5,'PID creation does not match this job'
        address=0
        while True:
            v=query(handle,address)
            if v is None:break
            count+=1
            if count>100000 or time.monotonic()-started>5:raise RuntimeError('Bounded region walk exceeded; no full-map claim')
            if v.state==0x1000:
                kind={0x20000:'private',0x40000:'mapped',0x1000000:'image'}.get(v.kind,'other')
                totals[kind]+=v.size;groups[(kind,v.allocation)]+=v.size
            address=(v.base or 0)+v.size
    finally:k.CloseHandle(handle)
    result={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':job['pid'],'source':job['source'],'seconds':time.monotonic()-started,'regions_queried':count,'committed_region_bytes':dict(totals),'largest_allocation_groups':[{'kind':kind,'committed_bytes':size,'allocation_token':hashlib.sha256(str(base).encode()).hexdigest()[:16]} for (kind,base),size in groups.most_common(20)],'limits':'Non-atomic region metadata snapshot; no page contents or allocator call stacks. Committed private regions are not equivalent to resident physical bytes and do not by themselves establish a leak.'}
    out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({key:result[key] for key in ['pid','seconds','regions_queried','committed_region_bytes']},indent=2))
if __name__=='__main__':main()
