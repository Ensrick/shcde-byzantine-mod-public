"""Small deterministic policy and production-flow controls; no native jobs.

CAT_SAFETY_BASELINE optionally names preserved supervisor source for RED tests.
All process/Job/OS boundaries in ProductionGuardTests are explicit fakes.
"""
import io
import json
import math
import os
from pathlib import Path
import tempfile
import threading
import types
import unittest
from unittest.mock import patch

import resource_safety as safety
import test_supervise as flow


def sample(**changes):
    value = dict(schema='cat-native-memory-probe/1', monotonicSeconds=99.9, querySeconds=.05,
        totalPhysical=32*safety.GIB, availablePhysical=24*safety.GIB,
        processCommitLimit=100*safety.GIB, processAvailableCommit=40*safety.GIB,
        systemCommitLimit=40*safety.GIB, systemAvailableCommit=30*safety.GIB,
        systemCommitTotal=10*safety.GIB, scopeProcessCount=400)
    value.update(changes)
    if ('systemAvailableCommit' in changes and 'systemCommitTotal' not in changes
            and type(value['systemAvailableCommit']) is int):
        value['systemCommitTotal']=value['systemCommitLimit']-value['systemAvailableCommit']
    return value


class HoldTests(unittest.TestCase):
    def test_only_explicit_wellformed_released_hold_allows(self):
        with tempfile.TemporaryDirectory() as directory:
            hold=Path(directory)/'hold.json'
            with patch.object(safety,'HOLD_PATH',hold):
                with self.assertRaises(safety.ResourceSafetyError): safety.require_released_hold()
                invalid = [b'not json', b'[]', b'null', b'{}', b'x'*32769,
                    b'{"schema":"cat-export-resource-safety-hold/1","active":true}',
                    b'{"schema":"cat-export-resource-safety-hold/1","active":0}',
                    b'{"schema":"cat-export-resource-safety-hold/1","active":null}',
                    b'{"schema":"cat-export-resource-safety-hold/1","active":true,"active":false}',
                    b'{"schema":"cat-export-resource-safety-hold/1","active":false,"extra":NaN}']
                for raw in invalid:
                    with self.subTest(raw=raw[:100]):
                        hold.write_bytes(raw)
                        with self.assertRaises(safety.ResourceSafetyError): safety.require_released_hold()
                hold.write_text(json.dumps(dict(schema='cat-export-resource-safety-hold/1',active=False)))
                with self.assertRaises(safety.ResourceSafetyError): safety.require_released_hold()
                from test_work_envelope import authority
                hold.write_text(json.dumps(dict(schema='cat-export-resource-safety-hold/1',active=False,
                    workEnvelope=authority())))
                self.assertIs(safety.require_released_hold()['active'],False)


class PolicyTests(unittest.TestCase):
    def setUp(self): self.policy=safety.DesktopReservePolicy()

    def test_reserves_use_integer_ceilings_and_floor(self):
        for physical,commit in ((16,20),(32,40),(64,68)):
            value=sample(totalPhysical=physical*safety.GIB,availablePhysical=physical*safety.GIB,
                systemCommitLimit=commit*safety.GIB,systemAvailableCommit=commit*safety.GIB)
            value['systemCommitTotal']=value['systemCommitLimit']-value['systemAvailableCommit']
            result=self.policy.validate(value,100.)
            self.assertEqual(result['physicalReserveBytes'],max(8*safety.GIB,(physical*safety.GIB+3)//4))
            self.assertEqual(result['commitReserveBytes'],max(8*safety.GIB,(commit*safety.GIB+4)//5))
        value=sample(totalPhysical=64*safety.GIB+1,systemCommitLimit=68*safety.GIB+1)
        value['systemCommitTotal']=value['systemCommitLimit']-value['systemAvailableCommit']
        result=self.policy.validate(value,100.)
        self.assertEqual(result['physicalReserveBytes'],16*safety.GIB+1)
        self.assertEqual(result['commitReserveBytes'],(68*safety.GIB+5)//5)

    def test_each_running_floor_and_admission_requirement_exact_and_one_byte_below(self):
        for admission in (False,True):
            physical=8*safety.GIB+(3*safety.GIB if admission else 0)
            commit=8*safety.GIB+(5*safety.GIB if admission else 0)
            fields=dict(availablePhysical=physical,processAvailableCommit=commit,systemAvailableCommit=commit)
            for below in (None,*fields):
                values=dict(fields)
                if below: values[below]-=1
                reason,_=self.policy.reason(sample(**values),100.,resident=3*safety.GIB,
                    budget=5*safety.GIB,admission=admission)
                self.assertEqual(reason,None if below is None else
                    'insufficient-headroom-for-capped-pilot' if admission else 'memory-reserve')

    def test_percentage_reserves_apply_to_running_and_admission_too(self):
        value=sample(totalPhysical=64*safety.GIB,availablePhysical=16*safety.GIB,
            systemCommitLimit=80*safety.GIB,systemAvailableCommit=16*safety.GIB,
            processAvailableCommit=16*safety.GIB)
        self.assertIsNone(self.policy.reason(value,100.)[0])
        self.assertEqual(self.policy.reason(value,100.,resident=1,budget=1,admission=True)[0],
            'insufficient-headroom-for-capped-pilot')
        self.assertEqual(self.policy.reason(dict(value,availablePhysical=16*safety.GIB-1),100.)[0],'memory-reserve')

    def test_invalid_stale_slow_incoherent_or_future_telemetry_refuses(self):
        edits=[dict(schema='wrong'),dict(totalPhysical=0),dict(systemCommitLimit=0),
            dict(availablePhysical=33*safety.GIB),dict(systemCommitTotal=41*safety.GIB),
            dict(systemAvailableCommit=1,systemCommitTotal=1),dict(processAvailableCommit=101*safety.GIB),
            dict(monotonicSeconds=100.1),dict(monotonicSeconds=98.),dict(querySeconds=-1),
            dict(querySeconds=.500001),dict(monotonicSeconds=math.nan),dict(querySeconds=math.inf)]
        for field in ('totalPhysical','availablePhysical','processAvailableCommit','processCommitLimit',
                      'systemAvailableCommit','systemCommitTotal','systemCommitLimit','scopeProcessCount'):
            edits.extend(({field:True},{field:-1},{field:None},{field:1.}))
        for changes in edits:
            with self.subTest(changes=changes),self.assertRaises(safety.ResourceSafetyError):
                self.policy.validate(sample(**changes),100.)
        for field in sample():
            value=sample();del value[field]
            with self.subTest(missing=field),self.assertRaises(safety.ResourceSafetyError):
                self.policy.validate(value,100.)

    def test_admission_bounds_cannot_mint_credit_or_negative_requirements(self):
        for values in (dict(resident=-1),dict(budget=True),dict(physical_credit=1),
            dict(physical_credit=True),dict(admission=1),dict(admission=True),
            dict(resident=1,budget=1,admission=True,physical_credit=2)):
            with self.subTest(values=values),self.assertRaises(safety.ResourceSafetyError):
                self.policy.reason(sample(),100.,**values)


class WatchdogTests(unittest.TestCase):
    def watchdog(self,now,deadline=600.):
        calls=[];cancel=safety.OwnedJobCancellation(lambda:calls.append('close-owned'))
        return safety.ProgressWatchdog(cancel,deadline,clock=lambda:now[0]),calls

    def test_stalled_sampler_deadline_and_invalid_clock_cancel_once_without_reset(self):
        for end,reason in ((2.,None),(2.000001,'supervision-progress-stalled'),
                           (600.,'pilot-timeout'),(-1.,'watchdog-invalid-clock'),
                           (math.nan,'watchdog-invalid-clock'),('bad','watchdog-invalid-clock')):
            now=[0.];watch,calls=self.watchdog(now);now[0]=end
            self.assertEqual(watch.check(),reason)
            if reason:
                watch.heartbeat();watch.check();watch.cancel.close()
                self.assertEqual(calls,['close-owned'])
                self.assertEqual(watch.last_progress,0.)

    def test_heartbeat_refreshes_only_after_valid_progress_and_thread_is_finite(self):
        now=[0.];watch,calls=self.watchdog(now)
        now[0]=1.;self.assertIsNone(watch.heartbeat())
        now[0]=3.;self.assertIsNone(watch.check())
        now[0]=3.1;self.assertEqual(watch.check(),'supervision-progress-stalled')
        self.assertEqual(calls,['close-owned'])
        # A deterministic event drives the actual independent loop, no sleeps.
        other,calls=self.watchdog([0.])
        other._stop=types.SimpleNamespace(wait=lambda interval:False)
        other.clock=lambda:3.
        other._run();self.assertEqual(calls,['close-owned'])

    def test_clock_exceptions_and_failed_start_still_cancel_or_allow_cleanup(self):
        watch,calls=self.watchdog([0.])
        watch.clock=lambda:(_ for _ in ()).throw(OSError('clock failed'))
        self.assertEqual(watch.check(),'watchdog-invalid-clock')
        self.assertEqual(calls,['close-owned'])
        watch,calls=self.watchdog([0.])
        with patch.object(watch._thread,'start',side_effect=RuntimeError('no thread')):
            with self.assertRaises(RuntimeError): watch.start()
        self.assertTrue(watch.stop())
        watch.cancel.close();watch.cancel.close();self.assertEqual(calls,['close-owned'])

    def test_actual_independent_thread_cancels_while_owner_is_not_progressing(self):
        now=[0.];closed=threading.Event()
        cancel=safety.OwnedJobCancellation(closed.set)
        watch=safety.ProgressWatchdog(cancel,600.,clock=lambda:now[0])
        watch.start()
        try:
            now[0]=3.
            self.assertTrue(closed.wait(1.),'independent thread did not observe fake stalled lease')
            self.assertEqual(watch.reason,'supervision-progress-stalled')
        finally:
            self.assertTrue(watch.stop())
        self.assertTrue(cancel.completed)


class ProductionGuardTests(unittest.TestCase):
    def setUp(self):
        flow.subject.WORK.mkdir(parents=True,exist_ok=True)
        temporary=tempfile.TemporaryDirectory(prefix='desktop-safety-source-',dir=flow.subject.WORK)
        self.addCleanup(temporary.cleanup);self.root=Path(temporary.name)
        self.subject=flow.subject
        baseline=os.environ.get('CAT_SAFETY_BASELINE')
        if baseline:
            self.subject=types.ModuleType('controlled_safety_baseline')
            self.subject.__file__=str(Path(flow.__file__).with_name('supervise.py'))
            exec(compile(Path(baseline).read_bytes(),str(Path(baseline).resolve()),'exec'),self.subject.__dict__)
            self.subject.resource_safety=safety
            switch=patch.object(flow,'subject',self.subject);switch.start();self.addCleanup(switch.stop)
        here=patch.object(self.subject,'HERE',self.root);here.start();self.addCleanup(here.stop)
        self.boundary=flow.Boundary(self.root)
        flow.install_released_hold(self,self.root)

    def test_hold_blocks_constructor_before_probe_pin_or_outputs(self):
        safety.HOLD_PATH.write_text(json.dumps(dict(schema='cat-export-resource-safety-hold/1',active=True)))
        with self.assertRaises(safety.ResourceSafetyError): self.boundary.supervisor()
        self.assertEqual(self.boundary.samples,0);self.assertEqual(self.boundary.spawned,0)
        self.assertFalse((self.root/'run').exists())

    def test_reactivated_hold_blocks_existing_supervisor_before_output(self):
        pilot=self.boundary.supervisor()
        safety.HOLD_PATH.write_text(json.dumps(dict(schema='cat-export-resource-safety-hold/1',active=True)))
        with self.assertRaises(safety.ResourceSafetyError): pilot.run_pilot()
        self.assertFalse((self.root/'run').exists());self.assertEqual(self.boundary.samples,0)

    def test_delayed_census_rejects_prestart_stale_sample_without_any_spawn(self):
        def stalled(): self.boundary.now=1.01;return []
        self.boundary.processes=stalled
        result=self.boundary.supervisor().run_pilot()
        self.assertEqual(result['state'],'FAILED')
        self.assertIn('stale-or-slow-memory-telemetry',result['error'])
        self.assertEqual(self.boundary.spawned,0)

    def test_job_close_precedes_failing_log_closes_and_all_closures_are_attempted(self):
        original=Path.open;closed=[];b=self.boundary
        class FailingLog(io.StringIO):
            def __init__(self,name): super().__init__();self.name=name
            def close(self):
                self.was_closed=True;closed.append((self.name,b.closed));super().close()
                raise OSError('injected '+self.name+' close failure')
        def opened(path,*args,**kwargs):
            if path.name in ('samples.jsonl','stdout.log','stderr.log'):
                return FailingLog(path.name)
            return original(path,*args,**kwargs)
        with patch.object(Path,'open',opened): result=b.supervisor().run_pilot()
        self.assertEqual(result['state'],'FAILED')
        self.assertEqual(closed,[('samples.jsonl',True),('stdout.log',True),('stderr.log',True)])
        self.assertEqual(len(result['cleanupErrors']),3)
        self.assertEqual(b.child.code,0)
        self.assertTrue((self.root/'run/SUPERVISION.json').is_file())

    def test_thread_start_failure_and_cancellation_both_preserve_owned_cleanup(self):
        with patch.object(safety.ProgressWatchdog,'start',side_effect=RuntimeError('thread unavailable')):
            result=self.boundary.supervisor().run_pilot()
        self.assertEqual(result['state'],'FAILED');self.assertTrue(self.boundary.closed)
        self.assertEqual(result['exitCode'],0);self.assertFalse(result['startedTokenIssued'])

    def test_keyboard_interrupt_propagates_after_owned_cleanup_and_receipt(self):
        def interrupted(child): raise KeyboardInterrupt('source-only injected cancel')
        self.boundary.counters=interrupted
        with self.assertRaises(KeyboardInterrupt): self.boundary.supervisor().run_pilot()
        self.assertTrue(self.boundary.closed)
        record=json.loads((self.root/'run/SUPERVISION.json').read_text())
        self.assertEqual(record['state'],'FAILED');self.assertEqual(record['exitCode'],0)

    def test_watchdog_close_error_is_observed_after_join_not_before(self):
        original=safety.ProgressWatchdog.stop
        def finished(watch):
            result=original(watch)
            watch.cancel.error='injected late watchdog close error'
            return result
        with patch.object(safety.ProgressWatchdog,'stop',finished):
            result=self.boundary.supervisor().run_pilot()
        self.assertEqual(result['state'],'FAILED')
        self.assertIn('injected late watchdog close error',' '.join(result['cleanupErrors']))


if __name__=='__main__': unittest.main()
