"""Actual retained-owner class; Win32/census boundaries are explicit doubles.

An unopened stale observation cannot establish process identity or exit. The
observable contract is a discarded *whole* observation followed by a complete
fresh binding; foreign/live/error observations must still fail closed.
"""
import argparse
import ast
from copy import deepcopy
import ctypes as C
from pathlib import Path
import time
from types import SimpleNamespace as NS
import unittest


def need(ok, message):
    if not ok: raise RuntimeError(message)


def load_class(path):
    tree=ast.parse(Path(path).read_bytes())
    nodes=[n for n in tree.body if isinstance(n, ast.ClassDef) and n.name=='RetainedOuterMembers']
    need(len(nodes)==1,'One actual production retained class')
    space=dict(C=C,deepcopy=deepcopy,time=time,need=need,LIMITS=dict(maximumMembers=32,maximumRetainedIdentities=64))
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),space)
    return space['RetainedOuterMembers']


class Proof:
    def __init__(self,api,handle,thread,identity):
        self.api,self.handle,self.identity=api,handle,identity
        self.record=dict(processCloseAttempted=False,processHandleClosed=False)
    def poll(self):
        return self.api.exited.get(self.handle)
    def close(self):
        self.api.closed.append(self.handle);self.handle=None
        self.record.update(processCloseAttempted=True,processHandleClosed=True)


class Boundary:
    def __init__(self,cls,*,error=87,disappear=True,fault=None):
        self.api=self;self.handle=700;self.record=dict(closeAttempted=False,closeSucceeded=False)
        self.pids=[10,20];self.queries=0;self.open_calls=[];self.closed=[];self.exited={}
        self.error,self.disappear,self.fault=error,disappear,fault
        self.members=cls(NS(RetainedProcess=Proof),self,self,NS(heartbeat=lambda:None))
    def OpenProcess(self,rights,inherit,pid):
        need((rights,inherit)==(0x101000,False),'Query/synchronize-only noninherited process proof')
        self.open_calls.append(pid)
        if pid==20 and self.error is not None:
            C.set_last_error(self.error)
            if self.disappear:self.pids.remove(pid)
            if self.fault in ('multi-unbound','held-and-multi'):
                self.pids.remove(30)
                if self.fault=='held-and-multi':self.pids.remove(10)
            return 0
        return pid
    def identity(self,handle):
        return dict(pid=handle,creationFileTime=1000+handle)
    def member(self,handle,job):
        return not (self.fault=='foreign' and handle==20)
    def members_snapshot(self,capacity=32):
        need(capacity==32,'Full32 observation')
        self.queries+=1
        if self.queries==2 and self.fault=='fresh-query':raise OSError('fresh query failed')
        if self.queries==2 and self.fault=='fresh-present':self.pids=[10,20]
        if self.queries==2 and self.fault=='held-disappears':self.pids=[]
        if self.queries==3 and self.fault=='new-member':self.pids=[10,30]
        return dict(querySeconds=0,pids=list(self.pids),complete=not(self.queries==2 and self.fault=='incomplete'))
    def members_from_snapshot(self,row,maximum=32):
        need(maximum==32 and row['complete'],'Complete32 decoder')
        return row['pids']


class OpenRaceTests(unittest.TestCase):
    def boundary(self,**kw):return Boundary(CLASS,**kw)

    def test_vanished_before_open_restarts_whole_observation(self):
        b=self.boundary();proofs=b.members.capture()
        self.assertEqual([p.identity['pid'] for p in proofs],[10])
        self.assertEqual(b.queries,4)  # Before/failure-bookend, then fresh before/after.
        self.assertEqual(b.members._retired,[])
        self.assertNotIn(20,[key[0] for key in b.members.proofs])
        diagnostic=b.members.last_open_failure
        self.assertEqual((diagnostic['pid'],diagnostic['win32Error']),(20,87))
        self.assertTrue(diagnostic['retryWholeCapture']);self.assertFalse(diagnostic['identityOrTerminalCredit'])

    def test_rebind_observes_new_members_instead_of_filtering_old_subset(self):
        b=self.boundary(fault='new-member');proofs=b.members.capture()
        self.assertEqual([p.identity['pid'] for p in proofs],[10,30]);self.assertIn(30,b.open_calls)

    def test_access_denied_is_fatal_even_if_pid_now_absent(self):
        b=self.boundary(error=5)
        with self.assertRaisesRegex(RuntimeError,'Open only a reported outer Job member'):b.members.capture()
        self.assertEqual(b.queries,1);self.assertEqual(b.members.last_open_failure['win32Error'],5)

    def test_invalid_parameter_still_present_is_fatal(self):
        b=self.boundary(disappear=False)
        with self.assertRaisesRegex(RuntimeError,'Open only a reported outer Job member'):b.members.capture()
        self.assertEqual(b.queries,2);self.assertFalse(b.members.last_open_failure['retryWholeCapture'])

    def test_incomplete_fresh_census_never_retries_or_grants_credit(self):
        for fault in ('incomplete','fresh-query'):
            with self.subTest(fault=fault):
                b=self.boundary(fault=fault)
                with self.assertRaises((RuntimeError,OSError)):b.members.capture()
                self.assertEqual(b.open_calls,[10,20]);self.assertFalse(b.members.last_open_failure['retryWholeCapture'])

    def test_unknown_or_stale_last_error_is_fatal(self):
        for error in (0,6,299):
            with self.subTest(error=error):
                b=self.boundary(error=error)
                with self.assertRaises(RuntimeError):b.members.capture()
                self.assertEqual(b.queries,1)

    def test_succeeded_open_foreign_identity_is_fatal(self):
        b=self.boundary(error=None,fault='foreign')
        with self.assertRaisesRegex(RuntimeError,'Member escaped exact outer Job'):b.members.capture()
        self.assertEqual(b.queries,1)

    def test_previously_held_disappeared_member_still_requires_positive_exit(self):
        b=self.boundary(error=None);b.members.capture()
        original=b.members._census
        def census(stage,require_empty=False):
            if stage=='after-members':b.pids=[10]
            return original(stage,require_empty)
        b.members._census=census
        with self.assertRaisesRegex(RuntimeError,'Disappeared member lacks exact retained exit proof'):b.members.capture()

    def test_existing_three_attempt_limit_survives_perpetual_churn(self):
        b=self.boundary();original=b.members._capture_once
        def again():
            b.pids=[10,20]
            return original()
        b.members._capture_once=again
        with self.assertRaisesRegex(RuntimeError,'within three bounded observations'):b.members.capture()
        self.assertEqual(b.open_calls.count(20),3);self.assertEqual(b.queries,6)

    def test_failed_open_bookend_preserves_other_held_exit_requirement(self):
        b=self.boundary(fault='held-disappears')
        with self.assertRaisesRegex(RuntimeError,'Disappeared member lacks exact retained exit proof'):b.members.capture()
        self.assertFalse(b.members.last_open_failure['retryWholeCapture'])

    def test_failed_open_bookend_allows_other_held_positive_exit(self):
        b=self.boundary(fault='held-disappears');b.exited[10]=0
        self.assertEqual(b.members.capture(),())
        self.assertTrue(b.members.last_open_failure['retryWholeCapture'])
        self.assertEqual(b.members._retired,[])  # No fabricated archived identity for20.

    def test_multiple_unbound_disappearances_restart_without_identity_credit(self):
        b=self.boundary(fault='multi-unbound');b.pids=[10,20,30]
        proofs=b.members.capture()
        self.assertEqual([p.identity['pid'] for p in proofs],[10])
        self.assertEqual(b.open_calls,[10,20]);self.assertEqual(b.queries,4)
        self.assertTrue(b.members.last_open_failure['retryWholeCapture'])
        self.assertFalse(b.members.last_open_failure['identityOrTerminalCredit'])
        self.assertEqual({key[0] for key in b.members.proofs},{10});self.assertEqual(b.members._retired,[])

    def test_multiple_unbound_disappearances_do_not_hide_other_held_live_member(self):
        b=self.boundary(fault='held-and-multi');b.pids=[10,20,30]
        with self.assertRaisesRegex(RuntimeError,'Disappeared member lacks exact retained exit proof'):b.members.capture()
        self.assertFalse(b.members.last_open_failure['retryWholeCapture'])

    def test_multiple_unbound_disappearances_preserve_other_held_terminal_proof(self):
        b=self.boundary(fault='held-and-multi');b.pids=[10,20,30];b.exited[10]=0
        self.assertEqual(b.members.capture(),())
        self.assertTrue(b.members.last_open_failure['retryWholeCapture'])
        self.assertEqual({key[0] for key in b.members.proofs},{10});self.assertEqual(b.members._retired,[])

    def test_success_path_preserves_identity_and_membership(self):
        b=self.boundary(error=None);proofs=b.members.capture()
        self.assertEqual([p.identity for p in proofs],[dict(pid=10,creationFileTime=1010),dict(pid=20,creationFileTime=1020)])
        self.assertTrue(all(p.record['exactOuterMember'] for p in proofs))


if __name__!='__main__':CLASS=load_class(Path(__file__).with_name('raw_float_a0_entry.py'))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=Path(__file__).with_name('raw_float_a0_entry.py'));p.add_argument('--race-only',action='store_true');p.add_argument('--multi-race-only',action='store_true')
    a=p.parse_args();CLASS=load_class(a.source)
    suite=(unittest.TestSuite([OpenRaceTests('test_multiple_unbound_disappearances_restart_without_identity_credit')]) if a.multi_race_only else
           unittest.TestSuite([OpenRaceTests('test_vanished_before_open_restarts_whole_observation')]) if a.race_only else
           unittest.defaultTestLoader.loadTestsFromTestCase(OpenRaceTests))
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
