"""Actual production-source RED/GREEN fixtures; fake kernel/Popen boundaries only."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import unittest
import owned_process as candidate

ORIGINAL = Path(__file__).resolve().parents[2]/'cloth_pipeline/dispatch_v7/owned_process.py'


def old():
    spec = importlib.util.spec_from_file_location('_g46_original_monitor', ORIGINAL)
    result = importlib.util.module_from_spec(spec); sys.modules[spec.name] = result
    spec.loader.exec_module(result); return result


class Child:
    pid = 41
    _handle = 100

    def __init__(self, code=0):
        self.signaled = False; self.code = code; self.killed = False; self.wait_code = None

    def poll(self):
        return self.code if self.signaled else None

    def wait(self, timeout=None):
        if not self.signaled:
            raise subprocess.TimeoutExpired('fake live owned child', timeout)
        return self.code if self.wait_code is None else self.wait_code

    def kill(self):
        self.killed = True; self.signaled = True; self.code = 73


class Api:
    def __init__(self, module, child, signal=True, error_call=3, operation='QueryFullProcessImageNameW original Popen handle', winerror=5):
        self.module=module; self.child=child; self.signal=signal; self.error_call=error_call
        self.operation=operation; self.winerror=winerror; self.identity_calls=0; self.handles=[]
        self.exit_proof_failure=False; self.available=6.

    def identity(self, handle):
        self.handles.append(handle); assert handle == self.child._handle
        self.identity_calls += 1
        if self.identity_calls == self.error_call:
            self.child.signaled=self.signal
            error=PermissionError(13,self.operation); error.winerror=self.winerror; raise error
        return self.module.Identity(41,'C:/Apps/Blender/blender.exe',110)

    def exited_code(self, handle):
        self.handles.append(handle); assert handle == self.child._handle
        if self.exit_proof_failure: raise OSError('fake original-handle exit proof failure')
        return self.child.code if self.child.signaled else None

    def now(self): return 120
    def priority(self, handle): return 0x4000
    def ram(self): return self.available
    def memory(self, handle): return dict(working_set_bytes=10,private_bytes=11,peak_working_set_bytes=12)


def run(module, child, api, outcome):
    return module.monitor_owned(lambda:child,api,'C:/Apps/Blender/blender.exe',100,
                                lambda value:None,lambda row:None,clock=lambda:0.,outcome=outcome)


class ExitRaceTests(unittest.TestCase):
    def test_original_exited_race_RED_candidate_GREEN(self):
        previous=old(); child=Child(); api=Api(previous,child)
        with self.assertRaises(PermissionError): run(previous,child,api,{})
        child=Child();api=Api(candidate,child);result=run(candidate,child,api,{})
        self.assertEqual(result['exit_code'],0);self.assertEqual(result['memory_samples'],1)
        self.assertTrue(result['terminal_identity_query_after_exit']['original_handle_signaled'])
        self.assertFalse(child.killed);self.assertEqual(set(api.handles),{100})

    def test_live_query_failure_still_refuses_and_cleans_original(self):
        child=Child();api=Api(candidate,child,signal=False);outcome={}
        with self.assertRaises(PermissionError):run(candidate,child,api,outcome)
        self.assertTrue(child.killed);self.assertTrue(outcome['exception_cleanup_owned_child_stopped'])
        self.assertNotIn('terminal_identity_query_after_exit',outcome)

    def test_no_initial_verified_identity_cannot_be_forgiven(self):
        child=Child();api=Api(candidate,child,error_call=1)
        with self.assertRaises(PermissionError):run(candidate,child,api,{})

    def test_other_operation_or_error_cannot_be_forgiven(self):
        for change in [dict(operation='GetProcessTimes original Popen handle'),dict(winerror=6)]:
            child=Child();api=Api(candidate,child,**change)
            with self.subTest(change=change),self.assertRaises(PermissionError):run(candidate,child,api,{})

    def test_exit_signal_query_failure_cannot_be_forgiven(self):
        child=Child();api=Api(candidate,child);api.exit_proof_failure=True
        with self.assertRaisesRegex(OSError,'exit proof'):run(candidate,child,api,{})

    def test_nonzero_exit_retained_for_caller_refusal(self):
        child=Child(code=7);api=Api(candidate,child);result=run(candidate,child,api,{})
        self.assertEqual(result['exit_code'],7)

    def test_wait_exit_code_must_match_signaled_handle(self):
        child=Child();child.wait_code=7;api=Api(candidate,child)
        with self.assertRaisesRegex(ValueError,'exit codes differ'):run(candidate,child,api,{})

    def test_live_reserve_remains_enforced(self):
        child=Child();api=Api(candidate,child);api.available=1.9;result=run(candidate,child,api,{})
        self.assertTrue(child.killed);self.assertIn('below2GiB',result['termination'])

    def test_initial_wrong_identity_remains_refused(self):
        child=Child();api=Api(candidate,child)
        api.identity=lambda handle:candidate.Identity(41,'C:/Foreign/blender.exe',110)
        with self.assertRaisesRegex(ValueError,'differs'):run(candidate,child,api,{})
        self.assertTrue(child.killed)


if __name__=='__main__':unittest.main(verbosity=2)
