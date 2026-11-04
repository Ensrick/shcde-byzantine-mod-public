"""Cold, injected public-boundary controls. No actual DLL/device/commit calls."""
import copy
import ctypes as C
import importlib.util
from pathlib import Path
import unittest

PATH=Path(__file__).with_name('cuda_commit_probe.py')
spec=importlib.util.spec_from_file_location('owned_cuda_commit_probe',PATH)
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)


def cu(code=0,**values):return dict(code=code,name='CUDA_SUCCESS' if code==0 else 'CUDA_ERROR_OUT_OF_MEMORY',
    message='success' if code==0 else 'out of memory',name_query_code=0,message_query_code=0,**values)


class FakeCuda:
    def __init__(self,*,fail_at=None,retain_fail=False,current=0,active=0,free=7*p.GIB):
        self.ctx=current;self.active=active;self.initial_active=active;self.fail_at=fail_at
        self.retain_fail=retain_fail;self.free_bytes=free;self.allocated=[];self.calls=[];self.releases=0
        self.devices_rows=[dict(device=0,name=p.DEVICE_NAME,total_bytes=12*p.GIB-655360,pci_bus_id='0000:01:00.0')]
    def initialize(self):self.calls.append('init');return cu(driver_version=13000,driver_version_query=cu())
    def current(self):self.calls.append('current');return cu(context=self.ctx)
    def devices(self):
        self.calls.append('devices')
        return dict(count_query=cu(),count=len(self.devices_rows),devices=self.devices_rows,complete=True)
    def primary(self,device):self.calls.append('primary');return cu(active=self.active,flags=0)
    def retain(self,device):
        self.calls.append('retain')
        if self.retain_fail:return cu(2,context=0)
        self.active=1;return cu(context=99)
    def set_current(self,context):self.calls.append(('set',context));self.ctx=context;return cu()
    def memory(self):return cu(free_bytes=self.free_bytes,total_bytes=12*p.GIB)
    def allocate(self,size):
        self.calls.append(('allocate',size))
        if len(self.allocated)==self.fail_at:return cu(2,pointer=0,bytes=size)
        pointer=1000+len(self.allocated);self.allocated.append(pointer);self.free_bytes-=size
        return cu(pointer=pointer,bytes=size)
    def free(self,pointer):
        self.calls.append(('free',pointer));self.allocated.remove(pointer);self.free_bytes+=p.STEP_BYTES;return cu()
    def release(self,device):self.calls.append('release');self.releases+=1;self.active=0;return cu()


class FakeHost:
    def __init__(self,*,fail=False,free_fail=False):self.calls=[];self.fail=fail;self.free_fail=free_fail
    def reserve_commit(self,size):self.calls.append(('reserve',size));return dict(pointer=0 if self.fail else 100,winerror=8 if self.fail else 0)
    def free(self,pointer):self.calls.append(('free',pointer));return dict(complete=not self.free_fail,winerror=5 if self.free_fail else 0)


class Controls(unittest.TestCase):
    def setup_probe(self,*,cuda=None,host=None,job_bytes=2*p.GIB,floor=6*p.GIB,publish=None):
        cuda=cuda or FakeCuda();host=host or FakeHost();records=[]
        def sample():return dict(job_limit_bytes=job_bytes,available_physical_bytes=floor,
            caller_available_commit_bytes=floor,system_available_commit_bytes=floor,private_bytes=150*2**20,
            working_set_bytes=100*2**20,job_peak_commit_bytes=150*2**20)
        def emit(row):records.append(copy.deepcopy(row))
        return p.CommitBoundaryProbe(cuda,host,sample,publish or emit,job_bytes=job_bytes),cuda,host,records

    def test_full_1gib_steps_and_reverse_owned_cleanup(self):
        probe,cuda,host,records=self.setup_probe();result=probe.run()
        self.assertTrue(result['complete']);self.assertEqual(result['device_bytes_allocated'],p.GIB)
        self.assertEqual([c for c in cuda.calls if isinstance(c,tuple) and c[0]=='allocate'],[('allocate',p.STEP_BYTES)]*16)
        self.assertEqual([c[1] for c in cuda.calls if isinstance(c,tuple) and c[0]=='free'],list(range(1015,999,-1)))
        self.assertEqual(host.calls,[('reserve',p.GIB),('free',100)])
        self.assertEqual((cuda.ctx,cuda.active,cuda.releases),(0,0,1));self.assertFalse(cuda.allocated)
        self.assertTrue(result['cleanup']['complete']);self.assertLess(len(result['events']),96)
        self.assertGreater(len(records),20)

    def test_raw_allocation_boundary_is_observed_not_silently_promoted(self):
        probe,cuda,host,_=self.setup_probe(cuda=FakeCuda(fail_at=3));result=probe.run()
        self.assertTrue(result['complete']);self.assertEqual(result['device_bytes_allocated'],3*p.STEP_BYTES)
        row=result['allocation_boundary'];self.assertEqual(row['index'],3);self.assertEqual(row['cuda']['code'],2)
        self.assertEqual(row['cuda']['name'],'CUDA_ERROR_OUT_OF_MEMORY');self.assertFalse(cuda.allocated)
        self.assertIn('paired independent analysis',result['conclusion'])

    def test_retain_failure_keeps_raw_code_and_releases_only_host(self):
        probe,cuda,host,_=self.setup_probe(cuda=FakeCuda(retain_fail=True));result=probe.run()
        self.assertTrue(result['complete']);self.assertEqual(result['allocation_boundary']['stage'],'primary_retain')
        self.assertEqual(result['allocation_boundary']['cuda']['code'],2)
        self.assertEqual(cuda.releases,0);self.assertNotIn(('set',0),cuda.calls);self.assertEqual(host.calls[-1],('free',100))

    def test_preexisting_current_refused_without_ownership_mutations(self):
        probe,cuda,host,_=self.setup_probe(cuda=FakeCuda(current=222));result=probe.run()
        self.assertFalse(result['complete']);self.assertEqual(cuda.ctx,222);self.assertNotIn('retain',cuda.calls)
        self.assertFalse(host.calls);self.assertEqual(cuda.releases,0)

    def test_preexisting_active_primary_refused_without_reset(self):
        probe,cuda,host,_=self.setup_probe(cuda=FakeCuda(active=1));result=probe.run()
        self.assertFalse(result['complete']);self.assertEqual(cuda.active,1);self.assertNotIn('retain',cuda.calls)
        self.assertFalse(host.calls);self.assertEqual(cuda.releases,0)

    def test_wrong_or_ambiguous_device_refused_before_reservation(self):
        for rows in ([dict(device=1,name='Other GPU',total_bytes=12*p.GIB)],
                     [dict(device=i,name=p.DEVICE_NAME,total_bytes=12*p.GIB) for i in range(2)]):
            with self.subTest(rows=rows):
                cuda=FakeCuda();cuda.devices_rows=rows;probe,_,host,_=self.setup_probe(cuda=cuda)
                self.assertFalse(probe.run()['complete']);self.assertFalse(host.calls)

    def test_unaccessed_host_reservation_failure_no_cuda_retain(self):
        probe,cuda,host,_=self.setup_probe(host=FakeHost(fail=True));result=probe.run()
        self.assertFalse(result['complete']);self.assertNotIn('retain',cuda.calls)
        self.assertEqual(host.calls,[('reserve',p.GIB)]);self.assertEqual(result['physical_host_touches'],0)

    def test_host_floor_fail_before_cuda_initialization(self):
        probe,cuda,host,_=self.setup_probe(floor=p.FLOOR_BYTES-1);result=probe.run()
        self.assertFalse(result['complete']);self.assertFalse(cuda.calls);self.assertFalse(host.calls)

    def test_floor_failure_after_retain_always_cleans_owned_state(self):
        probe,cuda,host,_=self.setup_probe();old=probe.sample
        def sample():
            value=old()
            if cuda.active:value['available_physical_bytes']=p.FLOOR_BYTES-1
            return value
        probe.sample=sample;result=probe.run()
        self.assertFalse(result['complete']);self.assertTrue(result['cleanup']['complete'])
        self.assertEqual(cuda.ctx,0);self.assertEqual(cuda.releases,1);self.assertEqual(host.calls[-1],('free',100))

    def test_failed_device_free_is_never_counted_as_clean(self):
        probe,cuda,host,_=self.setup_probe(cuda=FakeCuda(fail_at=1));cuda.free=lambda pointer:cu(999)
        result=probe.run();self.assertFalse(result['complete']);self.assertTrue(result['cleanup_errors'])
        self.assertEqual(result['cleanup']['remaining_owned_allocations'],1)
        row=next(e for e in result['events'] if e['stage']=='free_owned_device')
        self.assertEqual(row['cleanup']['code'],999)

    def test_failed_host_free_keeps_owned_base_and_error(self):
        probe,cuda,host,_=self.setup_probe(cuda=FakeCuda(fail_at=0),host=FakeHost(free_fail=True))
        result=probe.run();self.assertFalse(result['complete']);self.assertEqual(probe.host_pointer,100)
        row=next(e for e in result['events'] if e['stage']=='free_owned_host')
        self.assertEqual(row['cleanup']['winerror'],5)

    def test_foreign_current_during_cleanup_never_freed_or_released(self):
        probe,cuda,host,_=self.setup_probe(cuda=FakeCuda(fail_at=1));old=cuda.allocate
        def allocate(size):
            row=old(size)
            if row['code']!=0:cuda.ctx=777
            return row
        cuda.allocate=allocate;result=probe.run()
        self.assertFalse(result['complete']);self.assertEqual(cuda.ctx,777);self.assertEqual(cuda.releases,0)
        self.assertFalse([x for x in cuda.calls if isinstance(x,tuple) and x[0]=='free'])

    def test_initial_device_free_floor_refused_before_allocations(self):
        probe,cuda,host,_=self.setup_probe(cuda=FakeCuda(free=5*p.GIB-1));result=probe.run()
        self.assertFalse(result['complete']);self.assertFalse([x for x in cuda.calls if isinstance(x,tuple) and x[0]=='allocate'])
        self.assertTrue(result['cleanup']['complete'])

    def test_close_is_idempotent(self):
        probe,cuda,host,_=self.setup_probe();probe.run();counts=(len(cuda.calls),len(host.calls));probe.close()
        self.assertEqual(counts,(len(cuda.calls),len(host.calls)))

    def test_cleanup_diagnostic_failure_does_not_skip_native_free_restore_release(self):
        def publish(row):
            if row['events'] and row['events'][-1]['stage'].startswith(('free_owned','cleanup_','restore','release_','primary_after')):
                raise OSError('controlled evidence failure')
        probe,cuda,host,_=self.setup_probe(cuda=FakeCuda(fail_at=2),publish=publish)
        with self.assertRaises(OSError):probe.run() # Final receipt remains unpublishable.
        self.assertEqual(probe.host_pointer,0);self.assertFalse(cuda.allocated)
        self.assertEqual(cuda.ctx,0);self.assertEqual(cuda.releases,1);self.assertFalse(probe.retained)
        self.assertTrue(probe.result['cleanup_errors']);self.assertFalse(probe.result['complete'])

    def test_bind_assigns_actual_abi_without_loading_native_library(self):
        class Function:
            pass
        class Library:
            cuMemAlloc_v2=Function()
        f=p.bind(Library(),'cuMemAlloc_v2',list(p.CudaDriver.SIGNATURES['cuMemAlloc_v2']))
        self.assertEqual(f.restype,C.c_int);self.assertEqual(f.argtypes,[C.POINTER(C.c_uint64),C.c_size_t])

    def test_identity_query_failure_is_durable_before_admission_refusal(self):
        probe,cuda,host,_=self.setup_probe()
        cuda.devices=lambda:dict(count_query=cu(2),count=0,devices=[],complete=False)
        result=probe.run();self.assertFalse(result['complete']);self.assertFalse(host.calls)
        row=next(e for e in result['events'] if e['stage']=='device_identity')
        self.assertEqual(row['enumeration']['count_query']['code'],2)

    def test_initialization_failure_preserves_actual_raw_error(self):
        probe,cuda,host,_=self.setup_probe();cuda.initialize=lambda:cu(304)
        result=probe.run();self.assertFalse(result['complete']);self.assertFalse(host.calls)
        row=next(e for e in result['events'] if e['stage']=='cuda_init')
        self.assertEqual(row['cuda']['code'],304)

    def test_only_two_explicit_caps_and_exact_integer_admitted(self):
        for bad in (True,1*p.GIB,3*p.GIB,float(2*p.GIB),5*p.GIB):
            with self.subTest(bad=bad):
                with self.assertRaises(RuntimeError):self.setup_probe(job_bytes=bad)
        probe,_,_,_=self.setup_probe(job_bytes=9*p.GIB//2);self.assertTrue(probe.run()['complete'])

    def test_raw_abi_fixed_width_pointer_and_size_signatures(self):
        sig=p.CudaDriver.SIGNATURES
        self.assertEqual(sig['cuMemAlloc_v2'],(C.POINTER(C.c_uint64),C.c_size_t))
        self.assertEqual(sig['cuMemFree_v2'],(C.c_uint64,));self.assertEqual(sig['cuCtxSetCurrent'],(C.c_void_p,))
        self.assertEqual(sig['cuDevicePrimaryCtxRetain'],(C.POINTER(C.c_void_p),C.c_int))
        self.assertNotIn('cuDevicePrimaryCtxReset',sig)


if __name__=='__main__':unittest.main()
