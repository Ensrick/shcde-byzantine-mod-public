"""Actual parser/finalizer; no actor module, native runtime, HOLD or renderer.

This verifies only the worker report/selection protocol. Parent process exit,
Job closure, source lifecycle and the original/current adapters require their
separate tests and actual bounded run; numeric success is never that proof.
"""
import argparse
from contextlib import redirect_stderr
import importlib.util
import io
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest

parser=argparse.ArgumentParser(add_help=False)
parser.add_argument('--entry',type=Path,required=True)
args,remaining=parser.parse_known_args();sys.argv=[sys.argv[0],*remaining]
spec=importlib.util.spec_from_file_location('depth_entry_subject',args.entry)
subject=importlib.util.module_from_spec(spec);spec.loader.exec_module(subject)


class WorkerProtocol(unittest.TestCase):
    def result(self,**updates):
        value=dict(complete=True,errors=[],cleanup_errors=[])
        value.update(updates);return value

    def test_original_numeric_success_never_claims_inprocess_cleanup_or_ack(self):
        value=subject.finalize_result(self.result(),process_exit_retirement=True)
        self.assertTrue(value['numeric_observation_complete'])
        self.assertTrue(value['experiment_complete'])
        self.assertTrue(value['worker_retirement_required'])
        self.assertFalse(value['complete']);self.assertFalse(value['cleanup']['complete'])
        self.assertTrue(value['cleanup']['pendingProcessExit'])
        self.assertIsNone(value['cleanup']['remaining_owned_resources'])
        gate=NS(request=object(),acknowledge_cleanup=lambda *a:(_ for _ in ()).throw(AssertionError('ACK forbidden')))
        self.assertFalse(subject.acknowledge_result(gate,value))

    def test_original_errors_or_unknown_observation_never_become_numeric_success(self):
        for value in (self.result(complete=False),self.result(errors=['render failed']),
                      self.result(cleanup_errors=['metadata restoration failed'])):
            with self.subTest(value=value):
                subject.finalize_result(value,process_exit_retirement=True)
                self.assertFalse(value['complete']);self.assertFalse(value['experiment_complete'])
                self.assertFalse(value['numeric_observation_complete'])
                self.assertIsNone(value['cleanup']['remaining_owned_resources'])
                self.assertTrue(value['cleanup']['pendingProcessExit'])

    def test_existing_default_keeper_current_completion_contract_is_preserved(self):
        value=subject.finalize_result(self.result())
        self.assertEqual(value,dict(complete=True,experiment_complete=True,errors=[],cleanup_errors=[],
            cleanup=dict(complete=True,remaining_owned_resources=0,errors=[])))
        failed=subject.finalize_result(self.result(cleanup_errors=['existing cleanup fault']))
        self.assertFalse(failed['complete']);self.assertFalse(failed['cleanup']['complete'])
        self.assertIsNone(failed['cleanup']['remaining_owned_resources'])

    def test_selectors_default_off_and_depth_arms_are_exact_and_exclusive(self):
        base=['--source-ref','a'*40,'--out','out','--scratch','scratch','--start-token','START']
        default=subject.parse(base)
        self.assertFalse(default.keeper14);self.assertIsNone(default.depth_arm)
        for arm in ('original','current'):
            selected=subject.parse(base+['--depth-arm',arm])
            self.assertEqual(selected.depth_arm,arm);self.assertFalse(selected.keeper14)
        with redirect_stderr(io.StringIO()):
            for extra in (['--depth-arm','other'],['--keeper14','--depth-arm','original']):
                with self.subTest(extra=extra),self.assertRaises(SystemExit):subject.parse(base+extra)


if __name__=='__main__':unittest.main()
