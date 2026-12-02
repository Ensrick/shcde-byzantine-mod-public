"""Pure held-child API failure controls; no OS/GPU call."""
import os
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gpu_process_priority import GpuProcessPriority, NativeApi


class Fake:
    def __init__(self):
        self.pid=12345 if os.getpid()!=12345 else 12346
        self.live=True;self.creation=10;self.foreign=False;self.priority=2
        self.setter_error=self.getter_error=False;self.wrong=False;self.calls=[]
    def identity(self, handle):
        assert handle==7
        return dict(pid=self.pid,creation_filetime=self.creation,live=self.live)
    def member(self, handle, job):assert (handle,job)==(7,8);return not self.foreign
    def query(self, handle):
        self.calls.append(('get',handle))
        if self.getter_error:raise OSError('get failed')
        return self.priority
    def set_below_normal(self, handle):
        self.calls.append(('set',handle,1))
        if self.setter_error:raise OSError('set failed')
        if not self.wrong:self.priority=1
    def set_idle(self, handle):
        self.calls.append(('set',handle,0))
        if self.setter_error:raise OSError('set failed')
        if not self.wrong:self.priority=0


class Tests(unittest.TestCase):
    def owner(self,api):return GpuProcessPriority(7,api.pid,8,api=api)
    def test_exact_owned_handle_set_and_readback(self):
        api=Fake();r=self.owner(api).set_below_normal()
        self.assertEqual((r['original_priority_class'],r['requested_priority_class'],r['priority_class']),(2,1,1))
        self.assertEqual(api.calls,[('get',7),('set',7,1),('get',7)])
    def test_parent_and_invalid_handles_refuse_without_calls(self):
        for args in ((7,os.getpid(),8),(False,12345,8),(0,12345,8),(7,12345,-1)):
            api=Fake()
            with self.subTest(args=args),self.assertRaises(ValueError):GpuProcessPriority(*args,api=api)
            self.assertEqual(api.calls,[])
    def test_foreign_exited_and_reused_child_refuse_before_set(self):
        for field,value in (('foreign',True),('live',False),('creation',11),('pid',99999)):
            api=Fake();owned=self.owner(api);setattr(api,field,value)
            with self.subTest(field=field),self.assertRaises(ValueError):owned.set_below_normal()
            self.assertEqual(api.calls,[])
    def test_setter_getter_and_readback_fail_closed(self):
        for field in ('setter_error','getter_error','wrong'):
            api=Fake();setattr(api,field,True)
            with self.subTest(field=field),self.assertRaises((ValueError,OSError)):self.owner(api).set_below_normal()
            self.assertTrue(all(row[1]==7 for row in api.calls))
    def test_post_set_identity_change_refuses(self):
        api=Fake();owned=self.owner(api);setter=api.set_below_normal
        def changed(handle):setter(handle);api.creation+=1
        api.set_below_normal=changed
        with self.assertRaises(ValueError):owned.set_below_normal()
        self.assertEqual(api.calls,[('get',7),('set',7,1)])
    def test_unknown_getter_class_refuses(self):
        for value in (-1,6,True,1.1):
            api=Fake();api.priority=value
            with self.subTest(value=value),self.assertRaises(ValueError):self.owner(api).set_below_normal()
            self.assertEqual(api.calls,[('get',7)])
    def test_native_status_requires_success(self):
        NativeApi.status(0,'test')
        for value in (0xc000000d,-1073741811,1):
            with self.subTest(value=value),self.assertRaises(OSError):NativeApi.status(value,'test')
    def test_idle_sets_only_exact_owned_handle_and_keeps_normal_setter_available(self):
        api=Fake();owned=self.owner(api);r=owned.set_idle()
        self.assertEqual((r['original_priority_class'],r['requested_priority_class'],r['priority_class']),(2,0,0))
        self.assertEqual(api.calls,[('get',7),('set',7,0),('get',7)])
        self.assertEqual(owned.set_below_normal()['priority_class'],1)
    def test_idle_rejects_foreign_dead_reused_and_wrong_pid_without_native_calls(self):
        for field,value in (('foreign',True),('live',False),('creation',11),('pid',99999)):
            api=Fake();owned=self.owner(api);setattr(api,field,value)
            with self.subTest(field=field),self.assertRaises(ValueError):owned.set_idle()
            self.assertEqual(api.calls,[])
    def test_idle_set_get_and_wrong_readback_fail_closed(self):
        for field in ('setter_error','getter_error','wrong'):
            api=Fake();setattr(api,field,True)
            with self.subTest(field=field),self.assertRaises((ValueError,OSError)):self.owner(api).set_idle()
            self.assertTrue(all(row[1]==7 for row in api.calls))
    def test_idle_post_set_job_or_creation_change_refuses(self):
        for field,value in (('creation',11),('foreign',True)):
            api=Fake();owned=self.owner(api);setter=api.set_idle
            def changed(handle):setter(handle);setattr(api,field,value)
            api.set_idle=changed
            with self.subTest(field=field),self.assertRaises(ValueError):owned.set_idle()
            self.assertEqual(api.calls,[('get',7),('set',7,0)])


if __name__=='__main__':unittest.main()
