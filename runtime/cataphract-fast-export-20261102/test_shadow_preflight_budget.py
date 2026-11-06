"""Real preflight/constructor/READY/close with fake owned pipes and Job counter.

No native service, DLL, Blender, GPU or process is launched.
"""
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import patch

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'runtime/cataphract-fast-export-20261102/shadow_client.py').is_file())
FAST=ROOT/'runtime/cataphract-fast-export-20261102';sys.path.insert(0,str(FAST))
import test_shadow_client as fixtures
HERE=Path(__file__).resolve().parent
subject=ModuleType('shadow_preflight_budget_candidate');subject.__file__=str(FAST/'shadow_client.py')
exec(compile((HERE/'shadow_client.py').read_bytes(),subject.__file__,'exec'),subject.__dict__)
GIB=2**30


class Tests(unittest.TestCase):
    def setUp(self):
        self.base=fixtures.ClientTests('test_preflight_reuses_real_ready_path_and_reaps_child_before_return')
        self.base.setUp();self.addCleanup(self.base.tearDown);self.calls=[]

    def preflight(self,**options):
        self.process=fixtures.FakeProcess(self.base.ready())
        def spawn(argv,**kwargs):self.calls.append((argv,kwargs));return self.process
        with patch.object(subject,'_protocol',return_value=self.base.protocol), \
             patch.object(subject.subprocess,'Popen',side_effect=spawn):
            return subject.ShadowClient.preflight_runtime(sys.executable,self.base.dll,self.base.manifest,
                self.base.root/'preflight',**options)

    def test_legacy_default_stays_five_point_five_with_real_ready_and_close(self):
        self.assertEqual(subject.MAX_JOB_BYTES,11*GIB//2)
        report=self.preflight()
        self.assertTrue(report['complete']);self.assertTrue(report['closed']);self.assertTrue(report['child_exited_zero'])
        argv,_=self.calls[0];self.assertEqual(argv[argv.index('--max-job-bytes')+1],str(11*GIB//2))
        self.assertEqual(self.process.poll(),0);self.assertTrue(self.process.stdin.closed)

    def test_explicit_six_passes_existing_exact_ready_and_clean_close(self):
        self.base.protocol.limit=6*GIB;report=self.preflight(max_job_bytes=6*GIB)
        self.assertEqual(report['ready']['job_limit_bytes'],6*GIB)
        argv,_=self.calls[0];self.assertEqual(argv[argv.index('--max-job-bytes')+1],str(6*GIB))
        self.assertTrue(report['closed']);self.assertEqual(self.process.poll(),0);self.assertEqual(self.process.kills,0)

    def test_default_still_rejects_six_and_explicit_six_refuses_larger_or_unknown_inherited_limit(self):
        self.base.protocol.limit=6*GIB
        with self.assertRaisesRegex(RuntimeError,'inherited hard Job cap'):self.preflight()
        self.assertFalse(self.calls)
        for limit in (6*GIB+1,0,True):
            with self.subTest(limit=limit):
                self.base.protocol.limit=limit
                with self.assertRaisesRegex(RuntimeError,'inherited hard Job cap'):self.preflight(max_job_bytes=6*GIB)
                self.assertFalse(self.calls)


if __name__=='__main__':unittest.main()
