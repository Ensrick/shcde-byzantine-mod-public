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
import struct
import time
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch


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
        value=self.api.exited.get(self.handle)
        if value is not None:self.record.update(signaled=True,exitCode=value,identityExact=True)
        return value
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


# Immutable Standard6 ROOT_RESULT.json replay, SHA256
# 1b4e4314d4b732ec15198273d23cd828b73f2620750be1fafc68048670beee8a.
# This is the captured metadata (264 raw bytes), not an asserted OS race cause.
CAPTURED_PARTIAL=dict(querySucceeded=True,win32Error=0,returnedLength=88,infoClass=3,
    queriedJobHandle=616,bufferBytes=264,sizeofDWORD=4,sizeofULONG_PTR=8,
    rawBufferHex=('0a000000090000004c72000000000000e85d000000000000d0c300000000000088dd000000000000ec62000000000000'
        'e8d00000000000000c93000000000000c82c000000000000409a000000000000'+'00'*184),
    assigned=10,count=9,decodedPids=[29260,24040,50128,56712,25324,53480,37644,11464,39488],
    decodedTruncated=False,querySeconds=9.400071576237679e-06)


def load_decoder(path):
    tree=ast.parse(Path(path).read_bytes())
    nodes=[next(n for n in tree.body if isinstance(n,kind)and n.name==name)
        for kind,name in ((ast.FunctionDef,'require'),(ast.ClassDef,'OwnedRunJob'))]
    scope=dict(C=C,time=time)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),scope)
    return scope['OwnedRunJob'].members_from_snapshot


def complete_snapshot(pids):
    # Explicit future-observation double. No tenth PID was present in the
    # captured partial row; these complete rows are declared test inputs only.
    row=deepcopy(CAPTURED_PARTIAL);count=len(pids)
    row.update(assigned=count,count=count,returnedLength=8+8*count,decodedPids=list(pids),
        rawBufferHex=(struct.pack('<II',count,count)+b''.join(struct.pack('<Q',pid)for pid in pids)
            +b'\0'*(256-8*count)).hex())
    return row


class ReplayBoundary(Boundary):
    def __init__(self,rows):
        super().__init__(CLASS,error=None);self.handle=616
        self.rows=iter(rows);self.events=[]
    def members_snapshot(self,capacity=32):
        need(capacity==32,'Unchanged bounded32 census')
        self.queries+=1;row=deepcopy(next(self.rows))
        self.events.append(('snapshot',row['assigned'],row['count']))
        return row
    def members_from_snapshot(self,row,maximum=32):return STRICT_DECODER(row,maximum)
    def OpenProcess(self,*args):
        self.events.append(('open',args[2]));return super().OpenProcess(*args)


class OpenRaceTests(unittest.TestCase):
    def boundary(self,**kw):return Boundary(CLASS,**kw)

    def test_actual_partial_census_reobserves_complete_set_before_binding_any_pid(self):
        self.assertEqual(len(bytes.fromhex(CAPTURED_PARTIAL['rawBufferHex'])),264)
        with self.assertRaisesRegex(RuntimeError,'Incomplete/oversize'):
            STRICT_DECODER(CAPTURED_PARTIAL,32)
        pids=CAPTURED_PARTIAL['decodedPids']+[61000]  # Declared future row, not historical identification.
        complete=complete_snapshot(pids)
        b=ReplayBoundary([CAPTURED_PARTIAL,complete,complete]);proofs=b.members.capture()
        self.assertEqual([p.identity['pid']for p in proofs],sorted(pids))
        self.assertEqual(b.events[:2],[('snapshot',10,9),('snapshot',10,10)])
        self.assertEqual(b.open_calls,sorted(pids));self.assertEqual(b.queries,3)
        self.assertEqual(b.members.last,tuple(sorted(pids)));self.assertEqual(b.members._retired,[])
        self.assertEqual(b.members.incomplete_census_count,1)
        self.assertEqual(b.members.first_incomplete_census['snapshot'],CAPTURED_PARTIAL)
        self.assertTrue(all(p.record['exactOuterMember']for p in proofs))

    def test_persistent_partial_census_exhausts_three_whole_observations_without_opening(self):
        b=ReplayBoundary([CAPTURED_PARTIAL]*3)
        with self.assertRaisesRegex(RuntimeError,'within three bounded observations'):b.members.capture()
        self.assertEqual((b.queries,b.open_calls,b.members.last),(3,[],()))
        self.assertEqual(b.members.incomplete_census_count,3)
        self.assertEqual(b.members.first_incomplete_census['snapshot'],CAPTURED_PARTIAL)
        self.assertEqual(b.members.proofs,{});self.assertEqual(b.members._retired,[])

    def test_allow_kernel_census_to_settle_between_discarded_attempts(self):
        pids = CAPTURED_PARTIAL['decodedPids']
        complete = complete_snapshot(pids)
        b = ReplayBoundary([])
        wait = []
        snapshot = b.members_snapshot
        def current(capacity=32):
            b.rows = iter([complete if wait else CAPTURED_PARTIAL])
            return snapshot(capacity)
        real_time = CLASS.capture.__globals__['time']
        clock = NS(sleep=wait.append, perf_counter=real_time.perf_counter)
        with patch.object(b, 'members_snapshot', current), patch.dict(CLASS.capture.__globals__, time=clock):
            proofs = b.members.capture()
        self.assertEqual(len(wait), 1)
        self.assertGreater(wait[0], 0)
        self.assertLessEqual(wait[0], .02)
        self.assertEqual(b.queries, 3)
        self.assertEqual(b.open_calls, sorted(pids))
        self.assertEqual([proof.identity['pid'] for proof in proofs], sorted(pids))

    def test_partial_after_binding_preserves_all_held_and_requires_positive_exit_for_omission(self):
        pids=CAPTURED_PARTIAL['decodedPids']+[61000]
        complete=complete_snapshot(pids);later=complete_snapshot(pids[:-1])
        for terminal in (False,True):
            with self.subTest(terminal=terminal):
                b=ReplayBoundary([complete,CAPTURED_PARTIAL,later,later])
                if terminal:b.exited[61000]=0
                if terminal:
                    proofs=b.members.capture()
                    self.assertEqual([p.identity['pid']for p in proofs],sorted(pids[:-1]))
                    held=b.members.proofs[(61000,62000)]
                    self.assertTrue(held.record['signaled']and held.record['identityExact'])
                    self.assertEqual(held.record['exitCode'],0);self.assertEqual(b.queries,4)
                else:
                    with self.assertRaises(RuntimeError):b.members.capture()
                    self.assertEqual(b.queries,3)
                self.assertEqual(set(k[0]for k in b.members.proofs),set(pids))
                self.assertEqual(b.open_calls,sorted(pids));self.assertEqual(b.closed,[])
                self.assertEqual(b.members._retired,[]);self.assertEqual(b.members.incomplete_census_count,1)

    def test_malformed_or_unrelated_partial_shapes_remain_fatal_without_reobservation(self):
        invalid=[dict(querySucceeded=False,win32Error=234),dict(win32Error=234),dict(assigned=33),
            dict(decodedTruncated=True),dict(rawBufferHex='not-hex'),dict(rawBufferHex='00'*263),
            dict(rawBufferHex='00'*264),dict(returnedLength=79),dict(returnedLength=265),dict(bufferBytes=256),
            dict(sizeofDWORD=8),dict(sizeofULONG_PTR=4),dict(queriedJobHandle=617),
            dict(querySeconds=.501),dict(querySeconds=-.1),dict(infoClass=4),
            dict(decodedPids=CAPTURED_PARTIAL['decodedPids'][:-1]),
            dict(decodedPids=[29260]*9),dict(count=True)]
        for change in invalid:
            with self.subTest(change=change):
                row=dict(CAPTURED_PARTIAL,**change);b=ReplayBoundary([row])
                with self.assertRaises((RuntimeError,ValueError,KeyError,TypeError)):b.members.capture()
                self.assertEqual(b.queries,1);self.assertEqual(b.open_calls,[])
                self.assertEqual(b.members.incomplete_census_count,0)
        for handle,closing in ((None,False),(616,True)):
            with self.subTest(stale_handle=handle,closeAttempted=closing):
                b=ReplayBoundary([CAPTURED_PARTIAL]);b.handle=handle;b.record['closeAttempted']=closing
                with self.assertRaises(RuntimeError):b.members.capture()
                self.assertEqual(b.queries,1);self.assertEqual(b.open_calls,[])
                self.assertEqual(b.members.incomplete_census_count,0)
                self.assertIsNone(b.members.first_incomplete_census)

    def test_final_empty_census_never_classifies_or_retries_partial_observation(self):
        b=ReplayBoundary([CAPTURED_PARTIAL])
        with self.assertRaisesRegex(RuntimeError,'Incomplete/oversize')as caught:
            b.members._census('final-empty',require_empty=True)
        self.assertNotIsInstance(caught.exception,CLASS._CensusInstability)
        self.assertEqual(b.queries,1);self.assertEqual(b.members.incomplete_census_count,0)
        self.assertEqual(b.members.first_failed_census['stage'],'final-empty')
        self.assertFalse(b.members.first_failed_census['admissionCredit'])
        self.assertIsNone(b.members.first_incomplete_census);self.assertIsNone(b.members.terminal_after_close)
        self.assertEqual(b.members.last,());self.assertEqual(b.open_calls,[])

    def test_first_partial_evidence_memory_failure_is_fatal_without_fallback_or_retry(self):
        b=ReplayBoundary([CAPTURED_PARTIAL]);original=deepcopy
        def failed(value):
            if isinstance(value,dict)and value.get('assigned')==10 and value.get('count')==9:
                raise MemoryError('controlled first-instability evidence allocation failure')
            return original(value)
        with patch.dict(CLASS.capture.__globals__,deepcopy=failed),self.assertRaises(MemoryError):b.members.capture()
        self.assertEqual(b.queries,1);self.assertEqual(b.open_calls,[])
        self.assertEqual(b.members.last,());self.assertEqual(b.members.proofs,{})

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


if __name__!='__main__':
    CLASS=load_class(Path(__file__).with_name('raw_float_a0_entry.py'))
    STRICT_DECODER=load_decoder(Path(__file__).with_name('owned_run_native.py'))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=Path(__file__).with_name('raw_float_a0_entry.py'));p.add_argument('--race-only',action='store_true');p.add_argument('--multi-race-only',action='store_true')
    p.add_argument('--native-source',type=Path,default=Path(__file__).with_name('owned_run_native.py'))
    p.add_argument('--census-only',action='store_true')
    a=p.parse_args();CLASS=load_class(a.source);STRICT_DECODER=load_decoder(a.native_source)
    suite=(unittest.TestSuite([OpenRaceTests('test_actual_partial_census_reobserves_complete_set_before_binding_any_pid')]) if a.census_only else
           unittest.TestSuite([OpenRaceTests('test_multiple_unbound_disappearances_restart_without_identity_credit')]) if a.multi_race_only else
           unittest.TestSuite([OpenRaceTests('test_vanished_before_open_restarts_whole_observation')]) if a.race_only else
           unittest.defaultTestLoader.loadTestsFromTestCase(OpenRaceTests))
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
