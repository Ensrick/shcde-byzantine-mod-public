"""Finite, asset-free public CUDA allocation/Windows commit boundary control.

Root launches only through the existing capped supervisor. No kernels, renders,
source assets, context reset, shared allocation or driver/binary edits.
"""
import argparse
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
GIB=2**30
HOST_BYTES=GIB
STEP_BYTES=64*2**20
MAX_DEVICE_BYTES=GIB
JOB_BYTES=(2*GIB,9*GIB//2)
FLOOR_BYTES=4*GIB
DEVICE_NAME='NVIDIA GeForce RTX 3080 Ti'
DOCS={
    'memory':'https://docs.nvidia.com/cuda/cuda-driver-api/group__CUDA__MEM.html',
    'primary':'https://docs.nvidia.com/cuda/cuda-driver-api/group__CUDA__PRIMARY__CTX.html',
    'context':'https://docs.nvidia.com/cuda/cuda-driver-api/group__CUDA__CTX.html',
    'errors':'https://docs.nvidia.com/cuda/cuda-driver-api/group__CUDA__ERROR.html',
    'host':'https://learn.microsoft.com/en-us/windows/win32/api/memoryapi/nf-memoryapi-virtualalloc',
    'host_free':'https://learn.microsoft.com/en-us/windows/win32/api/memoryapi/nf-memoryapi-virtualfree'}


def need(value,message):
    if not value:raise RuntimeError(message)


def file_signature(path):
    before=path.stat();h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(2**20),b''):h.update(block)
    after=path.stat()
    need((before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns),'File changed while hashing')
    return dict(bytes=after.st_size,sha256=h.hexdigest())


def bind(library,name,arguments,result=C.c_int):
    function=getattr(library,name)
    function.argtypes=arguments;function.restype=result
    return function


class SystemLibraries:
    """Load explicit native System32 libraries only, after the supervised START."""
    def __init__(self):
        need(os.name=='nt' and C.sizeof(C.c_void_p)==8,'64-bit Windows required')
        self.kernel=C.WinDLL('kernel32.dll',use_last_error=True,winmode=0x800)
        directory=C.create_unicode_buffer(32768)
        getdir=bind(self.kernel,'GetSystemDirectoryW',[C.c_wchar_p,C.c_uint],C.c_uint)
        count=getdir(directory,len(directory))
        need(0<count<len(directory),'Actual System32 path unavailable')
        self.directory=Path(directory.value).resolve()
        self.getmodule=bind(self.kernel,'GetModuleFileNameW',[C.c_void_p,C.c_wchar_p,C.c_uint],C.c_uint)
        self.verify(self.kernel,self.directory/'kernel32.dll')

    def verify(self,library,path):
        actual=C.create_unicode_buffer(32768)
        n=self.getmodule(C.c_void_p(library._handle),actual,len(actual))
        need(0<n<len(actual) and Path(actual.value).resolve()==path.resolve(),'Unexpected loaded native module path')
        return dict(path=str(path),**file_signature(path))

    def cuda(self):
        path=self.directory/'nvcuda.dll'
        library=C.WinDLL(str(path),use_last_error=True,winmode=0x800)
        return library,self.verify(library,path)


class HostCommit:
    def __init__(self,system):
        self.allocate=bind(system.kernel,'VirtualAlloc',[C.c_void_p,C.c_size_t,C.c_uint32,C.c_uint32],C.c_void_p)
        self.release=bind(system.kernel,'VirtualFree',[C.c_void_p,C.c_size_t,C.c_uint32],C.c_int)

    def reserve_commit(self,size):
        C.set_last_error(0)
        pointer=self.allocate(None,size,0x3000,0x04) # MEM_RESERVE|MEM_COMMIT, PAGE_READWRITE.
        return dict(pointer=int(pointer or 0),winerror=C.get_last_error(),bytes=size,physical_accesses=0)

    def free(self,pointer):
        C.set_last_error(0)
        ok=self.release(C.c_void_p(pointer),0,0x8000) # Exact owned base, MEM_RELEASE, size0.
        return dict(complete=bool(ok),winerror=C.get_last_error())


class CudaDriver:
    """Typed public Driver API; all raw CUresult values survive the wrapper."""
    SIGNATURES={
        'cuInit':(C.c_uint,), 'cuDriverGetVersion':(C.POINTER(C.c_int),),
        'cuDeviceGetCount':(C.POINTER(C.c_int),), 'cuDeviceGet':(C.POINTER(C.c_int),C.c_int),
        'cuDeviceGetName':(C.c_char_p,C.c_int,C.c_int),
        'cuDeviceGetPCIBusId':(C.c_char_p,C.c_int,C.c_int),
        'cuDeviceTotalMem_v2':(C.POINTER(C.c_size_t),C.c_int),
        'cuCtxGetCurrent':(C.POINTER(C.c_void_p),), 'cuCtxSetCurrent':(C.c_void_p,),
        'cuDevicePrimaryCtxGetState':(C.c_int,C.POINTER(C.c_uint),C.POINTER(C.c_int)),
        'cuDevicePrimaryCtxRetain':(C.POINTER(C.c_void_p),C.c_int),
        'cuDevicePrimaryCtxRelease_v2':(C.c_int,),
        'cuMemGetInfo_v2':(C.POINTER(C.c_size_t),C.POINTER(C.c_size_t)),
        'cuMemAlloc_v2':(C.POINTER(C.c_uint64),C.c_size_t), 'cuMemFree_v2':(C.c_uint64,),
        'cuGetErrorName':(C.c_int,C.POINTER(C.c_char_p)),
        'cuGetErrorString':(C.c_int,C.POINTER(C.c_char_p))}

    def __init__(self,system):
        library,self.module=system.cuda()
        self.functions={n:bind(library,n,list(a)) for n,a in self.SIGNATURES.items()}
        self.library=library # Keep module strongly referenced through final cleanup.

    def call(self,name,*arguments):
        code=int(self.functions[name](*arguments));row=dict(function=name,code=code)
        for target,key in (('cuGetErrorName','name'),('cuGetErrorString','message')):
            value=C.c_char_p()
            status=int(self.functions[target](code,C.byref(value)))
            row[key+'_query_code']=status
            row[key]=value.value.decode('utf-8',errors='replace')[:1024] if status==0 and value.value else None
        return row

    def initialize(self):
        row=self.call('cuInit',0)
        if row['code']==0:
            version=C.c_int();row['driver_version_query']=self.call('cuDriverGetVersion',C.byref(version))
            row['driver_version']=version.value
        return row

    def current(self):
        value=C.c_void_p();row=self.call('cuCtxGetCurrent',C.byref(value));row['context']=int(value.value or 0)
        return row

    def devices(self):
        count=C.c_int();query=self.call('cuDeviceGetCount',C.byref(count))
        observation=dict(count_query=query,count=count.value,devices=[],complete=False)
        if query['code']!=0 or not 0<count.value<=16:return observation
        rows=[]
        for index in range(count.value):
            device=C.c_int();queries=[self.call('cuDeviceGet',C.byref(device),index)]
            row=dict(index=index,device=device.value,queries=queries);rows.append(row)
            if queries[-1]['code']!=0:break
            name=C.create_string_buffer(256);bus=C.create_string_buffer(64);total=C.c_size_t()
            queries += [self.call('cuDeviceGetName',name,len(name),device.value),
                self.call('cuDeviceGetPCIBusId',bus,len(bus),device.value),
                self.call('cuDeviceTotalMem_v2',C.byref(total),device.value)]
            if not all(q['code']==0 for q in queries):break
            row.update(name=name.value.decode('utf-8'),pci_bus_id=bus.value.decode('ascii'),total_bytes=total.value)
        observation.update(devices=rows,complete=len(rows)==count.value and all('name' in r for r in rows))
        return observation

    def primary(self,device):
        flags=C.c_uint();active=C.c_int()
        row=self.call('cuDevicePrimaryCtxGetState',device,C.byref(flags),C.byref(active))
        row.update(flags=flags.value,active=active.value);return row

    def retain(self,device):
        value=C.c_void_p();row=self.call('cuDevicePrimaryCtxRetain',C.byref(value),device)
        row['context']=int(value.value or 0);return row

    def set_current(self,context):return self.call('cuCtxSetCurrent',C.c_void_p(context))
    def release(self,device):return self.call('cuDevicePrimaryCtxRelease_v2',device)
    def memory(self):
        free,total=C.c_size_t(),C.c_size_t()
        row=self.call('cuMemGetInfo_v2',C.byref(free),C.byref(total))
        row.update(free_bytes=free.value,total_bytes=total.value);return row
    def allocate(self,size):
        value=C.c_uint64();row=self.call('cuMemAlloc_v2',C.byref(value),size)
        row.update(pointer=value.value,bytes=size);return row
    def free(self,pointer):return self.call('cuMemFree_v2',C.c_uint64(pointer))


class CommitBoundaryProbe:
    def __init__(self,cuda,host,sample,publish,*,job_bytes):
        need(type(job_bytes) is int and job_bytes in JOB_BYTES,'Only the two reviewed hard Job limits are admitted')
        self.cuda,self.host,self.sample,self.publish=cuda,host,sample,publish
        self.job_bytes=job_bytes;self.host_pointer=0;self.context=0;self.retained=False
        self.allocations=[];self.device=None;self.primary_before=None
        self.result=dict(schema='cat-cuda-commit-boundary/1',complete=False,observations_complete=False,
            errors=[],cleanup_errors=[],events=[],job_limit_bytes=job_bytes,host_commit_bytes=HOST_BYTES,
            max_device_bytes=MAX_DEVICE_BYTES,step_bytes=STEP_BYTES,physical_host_touches=0,
            device_bytes_allocated=0,allocation_boundary=None,cleanup=None,assets=False,renders=0,
            conclusion='Raw bounded allocation observations only; paired independent analysis required')

    def event(self,stage,*,floor=True,**values):
        need(len(self.result['events'])<96,'Finite CUDA event bound exceeded')
        memory=self.sample()
        need(memory['job_limit_bytes']==self.job_bytes,'Actual hard Job changed')
        row=dict(stage=stage,memory=memory,**values);self.result['events'].append(row)
        self.publish(self.result)
        if floor:
            need(all(type(memory[k]) is int and memory[k]>=FLOOR_BYTES for k in
                ('available_physical_bytes','caller_available_commit_bytes','system_available_commit_bytes')),
                'Four GiB host physical/commit reserve unavailable')
        return row

    def ok(self,row,message):
        need(row['code']==0,message)
        return row

    def run(self):
        try:
            self.event('before_cuda_init')
            initialized=self.cuda.initialize();self.event('cuda_init',cuda=initialized)
            self.ok(initialized,'CUDA initialization failed')
            self.ok(initialized['driver_version_query'],'CUDA driver version query failed')
            current=self.cuda.current();self.event('prior_current',cuda=current)
            need(current['code']==0 and current['context']==0,'Preexisting current CUDA context refused')
            enumeration=self.cuda.devices();self.event('device_identity',enumeration=enumeration)
            need(enumeration['complete'],'Bounded complete CUDA device identity queries required')
            devices=enumeration['devices']
            # CUDA reports usable device capacity, which can be slightly below
            # the nominal12GiB. Name, PCI identity and unique-device admission
            # are retained; do not equate usable bytes with marketed capacity.
            exact=[d for d in devices if d['name']==DEVICE_NAME and 11*GIB<d['total_bytes']<=12*GIB]
            need(len(exact)==1,'Exactly one named12GiB RTX3080Ti required')
            self.device=exact[0]['device']
            self.primary_before=self.cuda.primary(self.device);self.event('primary_before',cuda=self.primary_before)
            need(self.primary_before['code']==0 and self.primary_before['active']==0,'Preexisting active primary context refused')
            host=self.host.reserve_commit(HOST_BYTES);self.host_pointer=host['pointer']
            self.event('host_reserve_commit',host=host)
            need(self.host_pointer!=0,'Owned1GiB host commit reservation failed')
            retain=self.cuda.retain(self.device)
            if retain['code']==0:
                self.context=retain['context'];self.retained=True
            self.event('primary_retain',cuda=retain)
            if self.retained:need(self.context!=0,'Successful retain returned no context')
            if retain['code']!=0:
                need(retain['context']==0,'Unqualified retain output on error')
                self.result['allocation_boundary']=dict(stage='primary_retain',cuda=retain)
            else:
                bound=self.cuda.set_current(self.context);self.event('set_owned_current',cuda=bound)
                self.ok(bound,'Could not bind owned context')
                actual=self.cuda.current();self.event('owned_current',cuda=actual)
                need(actual['code']==0 and actual['context']==self.context,'Owned context binding differs')
                for index in range(MAX_DEVICE_BYTES//STEP_BYTES):
                    info=self.cuda.memory();self.event('before_device_allocation',index=index,cuda=info)
                    self.ok(info,'CUDA memory availability query failed')
                    if index==0:need(info['free_bytes']>=5*GIB,'At least5GiB actual device memory must be free initially')
                    allocation=self.cuda.allocate(STEP_BYTES)
                    if allocation['code']==0:
                        need(allocation['pointer']!=0 and allocation['pointer'] not in self.allocations,'Unique owned device pointer required')
                        self.allocations.append(allocation['pointer'])
                        self.result['device_bytes_allocated']+=STEP_BYTES
                    after=self.cuda.memory()
                    self.event('device_allocation',index=index,cuda=allocation,memory_after_cuda=after)
                    if allocation['code']!=0:
                        need(allocation['pointer']==0,'Unqualified allocation output on error')
                        self.result['allocation_boundary']=dict(stage='device_allocation',index=index,cuda=allocation)
                        break
                    self.ok(after,'Post-allocation memory availability query failed')
            self.result['observations_complete']=True
        except BaseException as error:
            self.result['errors'].append(repr(error));self.result['traceback']=traceback.format_exc()[-8192:]
        finally:
            self.close()
            self.result['complete']=self.result['observations_complete'] and not self.result['errors'] and not self.result['cleanup_errors']
            self.publish(self.result)
        return self.result

    def close(self):
        if self.result['cleanup'] is not None:return
        def record(stage,call):
            try:
                value=call()
            except BaseException as error:self.result['cleanup_errors'].append(stage+': '+repr(error));return None
            # Diagnostic failure cannot erase native success or stop ownership
            # bookkeeping, later frees, context restore or retained-ref release.
            try:self.event(stage,floor=False,cleanup=value)
            except BaseException as error:self.result['cleanup_errors'].append(stage+' evidence: '+repr(error))
            if not value.get('complete',value.get('code')==0):
                self.result['cleanup_errors'].append(stage+': native cleanup refused '+repr(value))
                return None
            return value
        # Release our untouched host reservation first to make cleanup diagnostic
        # allocations possible even at the deliberately tested commit boundary.
        if self.host_pointer:
            if record('free_owned_host',lambda:self.host.free(self.host_pointer)):self.host_pointer=0
        if self.retained:
            current=record('cleanup_current',self.cuda.current)
            if current and current['context'] in (0,self.context):
                bound=current['context']==self.context or record('cleanup_bind_owned',lambda:self.cuda.set_current(self.context))
                if bound:
                    for pointer in list(reversed(self.allocations)):
                        if record('free_owned_device',lambda p=pointer:self.cuda.free(p)):self.allocations.remove(pointer)
                    record('restore_prior_null',lambda:self.cuda.set_current(0))
                    restored=record('restored_current',self.cuda.current)
                    if restored and restored['context']==0:
                        if record('release_owned_primary_retain',lambda:self.cuda.release(self.device)):self.retained=False
                    else:self.result['cleanup_errors'].append('Prior null context was not restored')
            else:self.result['cleanup_errors'].append('Foreign or unreadable current context: no device free/release attempted')
        if self.primary_before is not None:
            final=record('primary_after',lambda:self.cuda.primary(self.device))
            if final and (final['active'],final['flags'])!=(self.primary_before['active'],self.primary_before['flags']):
                self.result['cleanup_errors'].append('Primary active/flags state differs from original')
        self.result['cleanup']=dict(complete=not self.result['cleanup_errors'] and not self.host_pointer
            and not self.retained and not self.allocations,remaining_owned_allocations=len(self.allocations),
            host_commit_released=self.host_pointer==0,owned_retain_released=not self.retained)


def factory_state(bpy):
    state={}
    for prop in bpy.data.bl_rna.properties:
        if prop.type=='COLLECTION':
            values=getattr(bpy.data,prop.identifier)
            state[prop.identifier]=sorted((v.as_pointer(),v.name,v.users,bool(v.use_fake_user),bool(v.use_extra_user)) for v in values)
    return dict(main=state,scene=bpy.context.scene.as_pointer(),view_layer=bpy.context.view_layer.as_pointer(),
        filepath=bpy.data.filepath,mode=bpy.context.mode)


def main():
    parser=argparse.ArgumentParser()
    for name in ('out','start-token'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--source-ref',required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    sys.path.insert(0,str(HERE))
    from hybrid_batch_probe import pin_sources,current_memory_sampler
    from material_probe import await_start
    paths=[Path(__file__),HERE/'test_cuda_commit_probe.py',HERE/'hybrid_batch_probe.py',HERE/'material_probe.py',
        HERE.parent/'cataphract-export-speed-20261029/system_probe.py',
        HERE.parent/'cataphract-low-memory-pilot-20261029/supervise.py']
    pins=pin_sources(args.source_ref,paths=paths)
    await_start(args.start_token)
    sample,startup=current_memory_sampler()
    budget=json.loads(args.start_token.read_text())['jobCommitLimitBytes']
    need(type(budget) is int and budget in JOB_BYTES and sample()['job_limit_bytes']==budget,'Matching reviewed hard Job required')
    out=args.out.resolve();work=(ROOT/'_work/cataphract-fast-export-20261102').resolve()
    need(out!=work and out.is_relative_to(work),'Fresh owned boundary output required')
    out.mkdir(parents=True,exist_ok=True);need(not any(out.iterdir()),'Retain prior boundary evidence')
    import bpy
    need(bpy.app.background and bpy.app.version==(4,4,0) and bpy.app.build_hash==b'05377985c527','Exact background Blender4.4 required')
    before=factory_state(bpy);began=time.monotonic()
    fixed=dict(source_ref=args.source_ref,source_files=pins,memory_startup=startup,official_api=DOCS,
        runtime=dict(version=list(bpy.app.version),build_hash=bpy.app.build_hash.decode()),
        scope='Owned process/context only; VirtualAlloc pages are never accessed; no CUDA kernels or renders')
    def publish(result):
        raw=json.dumps(dict(**fixed,**result),indent=2,allow_nan=False).encode('utf-8')
        need(len(raw)<384*1024,'Boundary receipt exceeds384KiB')
        temporary=out/'CUDA_COMMIT.tmp'
        with temporary.open('wb') as stream:
            stream.write(raw+b'\n');stream.flush();os.fsync(stream.fileno())
        os.replace(temporary,out/'CUDA_COMMIT.json')
    result=dict(schema='cat-cuda-commit-boundary/1',complete=False,observations_complete=False,
        errors=[],cleanup_errors=[],events=[],setup='before_system_DLLs',job_limit_bytes=budget)
    publish(result)
    cuda=None
    try:
        system=SystemLibraries();cuda=CudaDriver(system)
        fixed['driver_module']=cuda.module
        probe=CommitBoundaryProbe(cuda,HostCommit(system),sample,publish,job_bytes=budget)
        result=probe.result # Preserve all actual events if the final publish itself fails.
        probe.run()
    except BaseException as error:
        result['errors'].append('setup/run: '+repr(error));result['complete']=False
        result['traceback']=traceback.format_exc()[-8192:]
    try:
        need(factory_state(bpy)==before,'Native factory/Main/context state changed')
        result['factory_main_context_unchanged']=True
        need(pin_sources(args.source_ref,paths=paths)==pins,'Executed source files changed')
        if cuda is not None:
            need(file_signature(Path(cuda.module['path']))=={k:cuda.module[k] for k in ('bytes','sha256')},'Loaded driver file changed')
        result['source_driver_bookends_exact']=True
    except BaseException as error:result['errors'].append('bookend: '+repr(error));result['complete']=False
    result['seconds']=time.monotonic()-began;publish(result)
    need(result['complete'],'CUDA boundary observations/cleanup incomplete; inspect CUDA_COMMIT.json')


if __name__=='__main__':main()
