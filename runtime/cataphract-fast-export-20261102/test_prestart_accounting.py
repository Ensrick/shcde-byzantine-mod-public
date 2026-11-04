"""Fake query APIs only; no native Windows query or process launch."""
import copy
import ctypes as C
import importlib.util
import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import prestart_accounting as subject


class FakeBridge:
    def __init__(self):
        self.calls=[]
        self.support_value=dict(supported=True,pointer_bytes=8,ex2_bytes=96,
            offsets=dict(private_commit=72,private_working_set=80,shared_commit=88),os_build=26100,os_revision=1)
        self.identity_value=dict(pid=55,creation_filetime=123456,live=True)
        self.limits=dict(limitBytes=1024,flags=0x2230,affinity=20480)
        self.members=dict(assigned=1,count=1,pids=[55]);self.in_job=True
        self.rows=[(1,0),(55,1),(99,1)]
        self.counters=dict(cb=96,working_set_bytes=500,private_working_set_bytes=400,
            private_commit_bytes=600,pagefile_commit_bytes=600,shared_commit_bytes=77)
    def support(self):self.calls.append('support');return copy.deepcopy(self.support_value)
    def identity(self,handle):self.calls.append(('identity',handle));return copy.deepcopy(self.identity_value)
    def membership(self,process,job):self.calls.append(('membership',process,job));return self.in_job
    def job_limits(self,job):self.calls.append(('limits',job.handle));return copy.deepcopy(self.limits)
    def job_processes(self,job):self.calls.append(('members',job));return copy.deepcopy(self.members)
    def census(self):self.calls.append('census');return copy.deepcopy(self.rows)
    def memory(self,handle):self.calls.append(('memory',handle));return copy.deepcopy(self.counters)


class AccountingTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.token=Path(self.temp.name)/'START'
        self.child,self.job,self.bridge=NS(pid=55,_handle=101),NS(handle=202),FakeBridge()
    def read(self,**kwargs):
        return subject.read_owned_prestart(self.child,self.job,self.token,budget=1024,flags=0x2230,
            affinity=20480,clock=kwargs.pop('clock',lambda:10.),bridge=kwargs.pop('bridge',self.bridge),**kwargs)
    def refused(self):
        value=self.read();self.assertFalse(value['complete']);self.assertTrue(value['reason'])
        self.assertEqual((value['physical_private_resident_bytes'],value['commit_credit_bytes']),(0,0))
        return value

    def test_current_private_resident_only_with_fresh_exact_owned_bookends(self):
        value=self.read(clock=iter([10.,10.01,10.02]).__next__)
        self.assertTrue(value['complete'],value);self.assertEqual(value['physical_private_resident_bytes'],400)
        self.assertEqual(value['commit_credit_bytes'],0);self.assertIn('pre-assignment',value['commit_credit_reason'])
        self.assertEqual(value['sampled_monotonic'],10.01);self.assertAlmostEqual(value['query_seconds'],.02)
        self.assertEqual(value['current_counters'],self.bridge.counters)
        self.assertEqual(self.bridge.calls.count(('memory',101)),1)
        self.assertEqual(self.bridge.calls.count(('identity',101)),2)
        self.assertEqual(self.bridge.calls.count('census'),2)
        self.assertLess(len(json.dumps(value).encode()),8192)
        self.assertFalse(self.token.exists())

    def test_native_import_is_cold_and_x64_structure_offsets_match_header(self):
        with patch.object(C,'WinDLL',side_effect=AssertionError('native loader called')):
            spec=importlib.util.spec_from_file_location('cold_prestart_accounting',subject.__file__)
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        self.assertEqual(C.sizeof(module.ProcessMemoryEx2),96)
        self.assertEqual([getattr(module.ProcessMemoryEx2,name).offset for name in
            ('PrivateUsage','PrivateWorkingSetSize','SharedCommitUsage')],[72,80,88])

    def test_supported_update_floors_are_explicit_and_unknown_versions_refuse(self):
        for build,revision,allowed in ((19045,3447,False),(19045,3448,True),(22621,2282,False),
                (22621,2283,True),(22631,0,True),(26100,1,True),(22000,99999,False)):
            self.assertEqual(subject._supported_build(build,revision),allowed)
        self.bridge.support_value['os_build']=22000;self.refused()
        self.assertNotIn(('memory',101),self.bridge.calls)

    def test_unsupported_abi_or_capability_error_gives_zero_without_memory_read(self):
        self.bridge.support_value['ex2_bytes']=80;self.refused()
        self.assertNotIn(('memory',101),self.bridge.calls)
        self.bridge=FakeBridge()
        with patch.object(self.bridge,'support',side_effect=OSError('unsupported EX2')):self.refused()

    def test_token_and_pending_token_refuse_before_any_native_bridge_query(self):
        for path in (self.token,self.token.with_name('START.pending')):
            path.write_text('preserve');self.refused();self.assertEqual(self.bridge.calls,[]);path.unlink()
        original=self.bridge.memory
        def publish_token(handle):self.token.write_text('other publisher');return original(handle)
        with patch.object(self.bridge,'memory',side_effect=publish_token):self.refused()
        self.assertTrue(self.token.exists())

    def test_liveness_pid_creation_or_popen_handle_change_refuses(self):
        for field,value in (('live',False),('pid',77),('creation_filetime',0),('pid',True)):
            self.bridge=FakeBridge();self.bridge.identity_value[field]=value;self.refused()
        self.bridge=FakeBridge();original=self.bridge.memory
        def change_handle(handle):self.child._handle=303;return original(handle)
        with patch.object(self.bridge,'memory',side_effect=change_handle):self.refused()
        self.child._handle=101;self.bridge=FakeBridge();identity=self.bridge.identity
        def change_creation(handle):
            value=identity(handle)
            if self.bridge.calls.count(('identity',handle))==2:value['creation_filetime']+=1
            return value
        with patch.object(self.bridge,'identity',side_effect=change_creation):self.refused()

    def test_boolean_coerced_or_missing_handles_refuse_before_any_query(self):
        for value in (True,False,0,-1,None,'101',101.,2**64):
            self.child._handle=value;self.bridge=FakeBridge();self.refused()
            self.assertEqual(self.bridge.calls,[])
        self.child._handle=101;self.job.handle=True;self.refused();self.assertEqual(self.bridge.calls,[])

    def test_membership_truncation_extra_process_and_limit_drift_refuse(self):
        for members in (dict(assigned=2,count=1,pids=[55]),dict(assigned=2,count=2,pids=[55,88]),
                dict(assigned=1,count=1,pids=[88]),dict(assigned=True,count=1,pids=[55])):
            self.bridge=FakeBridge();self.bridge.members=members;self.refused()
        self.bridge=FakeBridge();self.bridge.in_job=False;self.refused()
        for field in ('limitBytes','flags','affinity'):
            self.bridge=FakeBridge();self.bridge.limits[field]+=1;self.refused()

    def test_full_process_census_rejects_descendants_missing_owner_duplicates_and_overflow(self):
        for rows in ([(1,0),(55,1),(88,55)],[(1,0)],[(55,1),(55,1)],[(55,True)]):
            self.bridge=FakeBridge();self.bridge.rows=rows;self.refused()
        self.bridge=FakeBridge()
        with patch.object(subject,'MAX_PROCESSES',2):self.refused()

    def test_malformed_current_counter_bounds_never_credit_total_ws_private_commit_or_shared(self):
        for field,value in (('cb',80),('working_set_bytes',399),('private_commit_bytes',399),
                ('private_working_set_bytes',-1),('private_working_set_bytes',True),
                ('shared_commit_bytes',2**64),('pagefile_commit_bytes',601)):
            self.bridge=FakeBridge();self.bridge.counters[field]=value;self.refused()
        self.bridge=FakeBridge();self.bridge.counters['private_working_set_bytes']=0
        value=self.read();self.assertTrue(value['complete']);self.assertEqual(value['physical_private_resident_bytes'],0)

    def test_slow_nonfinite_and_nonmonotonic_queries_fall_back(self):
        for values in ([10.,10.1,11.01],[10.,9.,10.],[10.,float('nan'),10.]):
            value=self.read(clock=iter(values).__next__)
            self.assertFalse(value['complete']);self.assertEqual(value['physical_private_resident_bytes'],0)

    def test_ordinary_query_errors_fall_back_and_cancellation_propagates(self):
        with patch.object(self.bridge,'memory',side_effect=OSError('access denied')):self.refused()
        for kind in (KeyboardInterrupt,SystemExit):
            with patch.object(self.bridge,'memory',side_effect=kind):
                with self.assertRaises(kind):self.read()

    def test_census_handle_cleanup_does_not_hide_keyboard_interrupt(self):
        bridge=subject.NativeReadBridge.__new__(subject.NativeReadBridge)
        bridge.k=NS(CreateToolhelp32Snapshot=lambda *a:333,
            Process32FirstW=lambda *a:(_ for _ in ()).throw(KeyboardInterrupt()),CloseHandle=lambda h:False)
        with patch.object(C,'get_last_error',return_value=5),patch.object(C,'set_last_error'):
            with self.assertRaises(KeyboardInterrupt):bridge.census()

    def raw_job_bridge(self, assigned=1, count=1, pids=(55,0), returned=16, api_result=1, error=0):
        class RawBridge(FakeBridge):
            job_processes=subject.NativeReadBridge.job_processes
            _ok=staticmethod(subject.NativeReadBridge._ok)
        value=RawBridge();value.job_query_rows=[];value.native_queries=0
        def query(handle,kind,pointer,capacity,out):
            self.assertEqual((handle,kind,capacity),(202,3,24));value.native_queries+=1
            raw=struct.pack('<IIQQ',assigned,count,*pids)
            C.memmove(pointer,raw,24);out._obj.value=returned;C.set_last_error(error)
            return api_result
        value.k=NS(QueryInformationJobObject=query)
        return value

    def test_actual_class3_raw_refusal_is_retained_before_single_process_validation(self):
        value=self.read(bridge=self.raw_job_bridge(assigned=2,count=2,pids=(55,88),returned=24))
        self.assertFalse(value['complete']);self.assertEqual(value['physical_private_resident_bytes'],0)
        rows=value.get('native_job_pid_queries',[]);self.assertEqual(len(rows),1)
        self.assertEqual((rows[0]['assigned'],rows[0]['count'],rows[0]['pids_capacity']), (2,2,[55,88]))
        self.assertEqual(rows[0]['raw_hex'],struct.pack('<IIQQ',2,2,55,88).hex())
        self.assertIn('single-process',value['reason'])

    def test_actual_class3_api_and_extent_errors_keep_raw_diagnostics(self):
        for bridge in (self.raw_job_bridge(returned=8),self.raw_job_bridge(api_result=0,error=122)):
            value=self.read(bridge=bridge);self.assertFalse(value['complete'])
            rows=value.get('native_job_pid_queries',[]);self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]['job_handle'],202);self.assertEqual(rows[0]['query_class'],3)
            self.assertEqual(rows[0]['buffer_bytes'],24);self.assertEqual(rows[0]['pids_capacity'],[55,0])
            self.assertEqual(rows[0]['last_error'],122 if rows[0]['api_result']==0 else 0)

    def test_actual_class3_success_detaches_and_clears_history_for_each_read(self):
        bridge=self.raw_job_bridge();first=self.read(bridge=bridge)
        self.assertTrue(first['complete']);self.assertEqual(len(first.get('native_job_pid_queries',[])),2)
        bridge.job_query_rows[0]['pids_capacity'][0]=999
        self.assertEqual(first['native_job_pid_queries'][0]['pids_capacity'],[55,0])
        second=self.read(bridge=bridge)
        self.assertTrue(second['complete']);self.assertEqual(len(second['native_job_pid_queries']),2)
        self.assertEqual(bridge.native_queries,4)
        self.token.write_text('another publisher')
        failed=self.read(bridge=bridge)
        self.assertFalse(failed['complete']);self.assertEqual(failed['native_job_pid_queries'],[])
        self.assertEqual(bridge.job_query_rows,[]);self.assertEqual(bridge.native_queries,4)


if __name__=='__main__':unittest.main()
