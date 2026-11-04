"""Actual orchestration/reader/admission; process and Windows APIs are fakes."""
import ctypes as C
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import prestart_accounting_probe as subject
import prestart_accounting as accounting
from test_prestart_accounting import FakeBridge
from test_supervise import Boundary, subject as supervisor_module


class ProbeTests(unittest.TestCase):
    def setUp(self):
        supervisor_module.WORK.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(prefix='abi-proof-test-',dir=supervisor_module.WORK)
        self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.boundary=Boundary(self.root);self.events=[];self.jobs=[]
        with patch.object(supervisor_module,'HERE',self.root):
            self.s=self.boundary.supervisor(job_gib=.5,resident_gib=.5,physical_prestart_credit=True)
        self.s.sleep=self.sleep
        original=self.s.job_factory
        def job_factory(budget):
            value=original(budget);self.jobs.append(value);return value
        self.s.job_factory=job_factory

    def sleep(self,seconds):
        self.boundary.now+=seconds;run=self.s.run
        if (run/'PREPARE').exists() and not (run/'READY.json').exists():
            self.assertEqual(self.boundary.events,['configured','assigned','affinity'])
            self.assertFalse((run/'START').exists());self.events.append('fake_touch_after_prepare')
            subject.write_json(run/'READY.json',dict(pid=self.boundary.child.pid,parent_pid=subject.os.getpid(),
                touched_bytes=subject.TOUCH_BYTES,touch_checksum=subject.TOUCH_BYTES//4096))
        if (run/'START').exists() and not (run/'CHILD.json').exists():
            self.events.append('fake_natural_exit')
            subject.write_json(run/'CHILD.json',dict(pid=self.boundary.child.pid,parent_pid=subject.os.getpid(),
                touched_bytes=subject.TOUCH_BYTES,touch_checksum=subject.TOUCH_BYTES//4096,complete=True))
            self.boundary.child.code=0

    def spawn(self,command,**options):
        self.assertEqual(command,['named_fake_python_child'])
        self.assertEqual(self.boundary.events,['configured'])
        self.assertFalse((self.s.run/'PREPARE').exists())
        self.assertEqual(options['env']['DOTNET_ADD_GLOBAL_TOOLS_TO_PATH'],'false')
        self.boundary.spawned+=1;return self.boundary.child

    def bridge(self):
        boundary=self.boundary
        class ApiBridge(FakeBridge):
            memory=accounting.NativeReadBridge.memory
            _ok=staticmethod(accounting.NativeReadBridge._ok)
            def __init__(self):
                super().__init__();self.identity_value['pid']=boundary.child.pid
                self.limits['limitBytes']=subject.JOB_BYTES;self.members['pids']=[boundary.child.pid]
                self.rows=[(1,0),(boundary.child.pid,1)]
                def native(handle,pointer,count):
                    self.calls.append(('fake_native_memory',handle,count));value=pointer._obj
                    value.WorkingSetSize=20*2**20;value.PrivateWorkingSetSize=12*2**20
                    value.PrivateUsage=value.PagefileUsage=30*2**20;value.SharedCommitUsage=123
                    return True
                self.ps=NS(GetProcessMemoryInfo=native)
        return ApiBridge()

    def run_probe(self,**options):
        return subject.run_probe(self.s,['named_fake_python_child'],lambda:dict(complete=True),'a'*64,
            bridge_factory=options.pop('bridge_factory',self.bridge),spawn=self.spawn,**options)

    def test_actual_production_reader_admission_and_same_buffer_observer_with_fake_apis(self):
        value=self.run_probe();self.assertTrue(value['complete'],value)
        self.assertEqual(self.events,['fake_touch_after_prepare','fake_natural_exit'])
        self.assertTrue(self.boundary.closed);self.assertFalse(self.boundary.child.terminated)
        self.assertTrue(value['child_natural_exit']);self.assertEqual(value['commit_credit_bytes'],0)
        decision=value['prestart_admission'];self.assertEqual(decision['physicalCreditBytes'],12*2**20)
        self.assertEqual(decision['physicalRequirementBytes'],subject.JOB_BYTES-12*2**20+4*2**30)
        self.assertEqual(decision['commitRequirementBytes'],subject.JOB_BYTES+4*2**30)
        for name in ('before_ex2','reader_ex2','after_ex2'):
            self.assertTrue(value[name]['same_buffer']);self.assertFalse(value[name]['independent_snapshot'])
            self.assertEqual(len(bytes.fromhex(value[name]['raw_hex'])),96)
        self.assertEqual(value['paired_decisions'],dict(full=None,credited=None))
        self.assertFalse(value['real_worker_opt_in_enabled'])

    def test_initial_host_floor_or_conflict_refuses_before_job_or_child(self):
        self.boundary.busy=True;value=self.run_probe()
        self.assertFalse(value['complete']);self.assertEqual(self.boundary.spawned,0)
        self.assertEqual(self.jobs,[])

    def test_unsupported_reader_is_unqualified_and_closes_its_owned_child(self):
        def unsupported():
            value=self.bridge();value.support_value['ex2_bytes']=80;return value
        value=self.run_probe(bridge_factory=unsupported)
        self.assertFalse(value['native_abi_qualified']);self.assertFalse(value['real_worker_opt_in_enabled'])
        self.assertTrue(self.boundary.closed);self.assertEqual(self.boundary.child.wait(1),0)

    def test_failed_final_job_query_still_closes_and_waits(self):
        original=self.s.job_factory
        def job_factory(budget):
            value=original(budget);usage=value.usage
            def current():
                if (self.s.run/'CHILD.json').exists():raise OSError('final telemetry refused')
                return usage()
            value.usage=current;return value
        self.s.job_factory=job_factory;value=self.run_probe()
        self.assertFalse(value['complete']);self.assertTrue(self.boundary.closed)
        self.assertTrue(any('final telemetry' in error for error in value['cleanup_errors']))
        self.assertEqual(value['child_exit_code'],0)

    def test_cancellation_still_closes_and_waits_its_owned_child(self):
        def cancelled():raise KeyboardInterrupt()
        original=self.s.job_factory
        def job_factory(budget):
            value=original(budget);close=value.close
            def close_with_error():close();raise OSError('cleanup note preserved')
            value.close=close_with_error;return value
        self.s.job_factory=job_factory
        with self.assertRaises(KeyboardInterrupt) as caught:self.run_probe(bridge_factory=cancelled)
        self.assertTrue(self.boundary.closed);self.assertEqual(self.boundary.child.wait(1),0)
        self.assertTrue(any('cleanup note preserved' in note for note in caught.exception.__notes__))

    def test_preexisting_directory_remains_unowned_and_child_control_is_confined(self):
        self.s.run.mkdir();marker=self.s.run/'keep';marker.write_text('foreign evidence')
        value=self.run_probe();self.assertFalse(value['owned_output_directory'])
        self.assertEqual(list(self.s.run.iterdir()),[marker]);self.assertEqual(self.boundary.spawned,0)
        with tempfile.TemporaryDirectory() as external:
            with self.assertRaisesRegex(RuntimeError,'WORK child control'):subject.child_main(Path(external))

    def test_invalid_source_ref_main_fails_before_native_queries_or_output(self):
        out=self.root/'uncreated'
        args=['probe','--source-ref','invalid','--out',str(out)]
        with patch.object(sys,'argv',args),patch.object(C,'WinDLL',side_effect=AssertionError('native query forbidden')):
            with self.assertRaisesRegex(ValueError,'complete committed source reference'):subject.main()
        self.assertFalse(out.exists())

    def test_actual_main_never_publishes_into_preexisting_output(self):
        import supervise
        import hybrid_batch_probe
        self.s.run.mkdir();marker=self.s.run/'keep';marker.write_text('foreign evidence')
        def pins(ref,*,paths):
            return {path.relative_to(subject.ROOT).as_posix():dict(sha256='a'*64) for path in paths}
        args=['probe','--source-ref','a'*40,'--out',str(self.s.run)]
        with patch.object(sys,'argv',args),patch.object(hybrid_batch_probe,'pin_sources',pins),\
                patch.object(supervise,'PilotSupervisor',return_value=self.s),\
                patch.object(supervise,'MemoryProbe',return_value=self.boundary),\
                patch.object(supervise.legacy,'Windows',return_value=self.boundary):
            with self.assertRaisesRegex(RuntimeError,'ABI proof failed'):subject.main()
        self.assertEqual(list(self.s.run.iterdir()),[marker])
        self.assertEqual(self.boundary.spawned,0)


if __name__=='__main__':unittest.main()
