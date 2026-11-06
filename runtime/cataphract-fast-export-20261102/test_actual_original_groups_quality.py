"""Source-author controls for typed original-group phase-0 proof acceptance.

Only source and tiny metadata fixtures are read. Checkpoint OS/source authority
is explicitly fake at the call boundary; no packet arrays, renderer or comparator.
"""
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=next(parent for parent in HERE.parents if (parent/'.git').exists())
FAST=ROOT/'runtime/cataphract-fast-export-20261102'
sys.path.insert(0,str(FAST))
import test_actual_phase_quality as fixture
import action_pilot as authority
import action_export as driver
canonical=fixture.subject
if HERE==FAST:
    subject=canonical
elif HERE==ROOT/'_work/cataphract-fast-export-20261102/actual_original_groups_quality_source':
    spec=importlib.util.spec_from_file_location('original_groups_actual_quality_under_test',HERE/'actual_phase_quality.py')
    subject=importlib.util.module_from_spec(spec);sys.modules[spec.name]=subject;spec.loader.exec_module(subject)
else:raise RuntimeError('Unrecognized actual-group quality test location')


class Tests(unittest.TestCase):
    resident_fixture=fixture.Tests.resident_fixture
    zero_predecessor_fixture=fixture.Tests.zero_predecessor_fixture

    def setUp(self):
        owned=HERE/'author_tests';owned.mkdir(exist_ok=True)
        temporary=tempfile.TemporaryDirectory(dir=owned);self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name).resolve()
        route=patch.object(fixture,'subject',subject);route.start();self.addCleanup(route.stop)
        decode=patch.object(subject,'decode',side_effect=AssertionError('No packet decode in metadata controls'))
        decode.start();self.addCleanup(decode.stop)

    def recipe(self,*,groups='absent',window=None):
        pin=dict(path=str(self.root/'proof.json'),bytes=2,sha256='a'*64)
        value=dict(schema='cat-actual-phase-quality-case/1',recipeId=subject.CASE_ID,action='lance_walk',phase=0,
            sourceRef='b'*40,candidateBank=str(self.root/'bank'),latestClosedProof=pin,phase0ClosedProof=pin)
        if groups!='absent':value['originalFacingGroups']=groups
        if window is not None:value['residentWindow']=dict(action='lance_walk',maxPhases=window)
        path=self.root/'case.json';path.write_text(json.dumps(value),encoding='utf-8')
        with patch.object(subject,'WORK',self.root):case=subject.ActualPhaseCase.read(path)
        return case,value,path

    @staticmethod
    def reseal(report):
        cap=report['bankCapabilityBeforeStart'];cap.pop('sha256',None)
        cap['sha256']=hashlib.sha256(json.dumps(cap,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        report['startToken']['bankCapabilitySha256']=cap['sha256']

    def selected_prefix(self,case):
        """Only prefix metadata needed to reach the real selected _retired call."""
        attempt=self.root/'supervisor/worker';attempt.mkdir(parents=True,exist_ok=True)
        snapshot=self.root/'selected.progress.json';snapshot.write_text('{}')
        def row(path):return dict(path=str(path),bytes=2,sha256='a'*64)
        policy=row(attempt/'POLICY.json');end=row(attempt/'END.json');report=row(attempt.parent/'SUPERVISION.json')
        body=dict(schema=authority.ClosedFastCheckpoint.SCHEMA,
            mode='resident-closed-window'if case.resident_window is not None else'closed-window',
            bank=str(case.bank_root),action='lance_walk',source_ref=case.source_ref,
            worker_sha256=driver.sha(driver.HERE/'action_export.py'),supervision=report,
            progress_snapshot=row(snapshot),policy=policy,completion=end,recipe={'same':'recipe'},prefixes={'core':dict(slots=8)})
        if case.resident_window is not None:body['resident_window']=case.resident_window.record
        progress=dict(schema='cat-fast-action-progress/1',phases_done=1,action='lance_walk',source_frame=0,
            producer_commit=case.source_ref,fast_policy=policy,fast_completion=end,prefixes=body['prefixes'])
        latest_policy=row(attempt/'LATEST_POLICY.json')
        latest=NS(done=1,progress=dict(fast_policy=latest_policy))
        values={case.phase_pin['path']:body,body['progress_snapshot']['path']:progress,
                policy['path']:{},end['path']:{},report['path']:{},latest_policy['path']:{}}
        return NS(attempt=attempt,body=body,latest=latest,values=values,policy=policy,latest_policy=latest_policy)

    def test_recipe_absent_false_true_and_malformed_flags_are_typed(self):
        for groups,window in (('absent',None),(False,None),(False,2),(True,1),(True,2)):
            with self.subTest(groups=groups,window=window):
                case,value,path=self.recipe(groups=groups,window=window)
                self.assertIs(case.original_facing_groups,groups is True)
                self.assertEqual(case.identity.get('originalFacingGroups',False),groups is True)
                case.bookend()
        for groups,window in ((True,None),(1,1),(0,1),(None,1),('true',1)):
            with self.subTest(groups=groups,window=window),self.assertRaisesRegex(ValueError,'exact bool'):
                self.recipe(groups=groups,window=window)

    def test_bookend_binds_mode_and_pixel_overlay_ast_is_unchanged(self):
        case,_,_=self.recipe(groups=True,window=1)
        object.__setattr__(case,'original_facing_groups',False)
        with self.assertRaisesRegex(ValueError,'QA mode changed'):case.bookend()
        case,_,_=self.recipe(groups=False)
        object.__setattr__(case,'original_facing_groups',0)
        with self.assertRaisesRegex(ValueError,'QA mode changed'):case.bookend()
        def definitions(module):
            return {node.name:ast.dump(node)for node in ast.parse(Path(module.__file__).read_bytes()).body
                    if isinstance(node,(ast.FunctionDef,ast.ClassDef))}
        before,after=definitions(canonical),definitions(subject)
        self.assertEqual(before.keys(),after.keys())
        for name in before.keys()-{'ActualPhaseCase','resident_phase0_inputs','zero_prefix_predecessor'}:
            self.assertEqual(after[name],before[name],name)
        self.assertEqual(case.coverage,dict(fresh_color_packets=592,fresh_shadow_packets=48,reused_companions=0,
            reference_packets=640,total_packet_pairs=640,total_compositions=13248,actual_phase=0,all_faces=list(range(8))))

    def test_actual_latest_and_selected_calls_forward_true_only_legacy_off_signatures(self):
        for on,window in ((False,None),(False,1),(True,1)):
            with self.subTest(on=on,window=window):
                case,_,_=self.recipe(groups=True if on else'absent',window=window)
                prefix=self.selected_prefix(case);calls=[];stop=RuntimeError('Selected retired boundary')
                if on:
                    def load(pin,*,bank,action,source_ref,resident_window=None,original_facing_groups=False):
                        calls.append(('load',resident_window,original_facing_groups));return prefix.latest
                    def retired(report,source_ref,bank,action,verify_source,*,resident_window=None,original_facing_groups=False):
                        calls.append(('retired',resident_window,original_facing_groups));raise stop
                else:
                    # Passing even False as a new kw would raise TypeError here.
                    def load(pin,*,bank,action,source_ref,resident_window=None):
                        calls.append(('load',resident_window,False));return prefix.latest
                    def retired(report,source_ref,bank,action,verify_source,*,resident_window=None):
                        calls.append(('retired',resident_window,False));raise stop
                with patch.object(subject,'pinned',side_effect=lambda pin:prefix.values[pin['path']]), \
                     patch.object(authority.ClosedFastCheckpoint,'_retired',side_effect=retired):
                    try:case.closed_inputs(lambda:None,api=NS(load=load))
                    except RuntimeError as error:self.assertIs(error,stop)
                    else:self.fail('Expected selected retired boundary')
                self.assertEqual(calls,[('load',case.resident_window,on),('retired',case.resident_window,on)])

    def test_selected_and_latest_policy_modes_refuse_before_any_decode(self):
        for selected,latest in ((False,True),(True,False),(1,True),(True,None)):
            with self.subTest(selected=selected,latest=latest):
                case,_,_=self.recipe(groups=True,window=1);prefix=self.selected_prefix(case)
                prefix.values[prefix.policy['path']]={'original_facing_groups':selected}
                prefix.values[prefix.latest_policy['path']]={'original_facing_groups':latest}
                with patch.object(subject,'pinned',side_effect=lambda pin:prefix.values[pin['path']]), \
                     patch.object(authority.ClosedFastCheckpoint,'_retired',return_value=prefix.attempt):
                    with self.assertRaisesRegex(ValueError,'Selected/latest original-facing-group policy mode'):
                        case.closed_inputs(lambda:None,api=NS(load=lambda *a,**k:prefix.latest))

    def test_fresh_natural_window1_phase0_accepts_on_without_ack_or_history(self):
        value=self.resident_fixture();value.case.original_facing_groups=True
        value.window=authority.ResidentWindow('lance_walk',1)
        value.case.latest_pin=value.case.phase_pin;value.latest.done=1
        value.policy.update(original_facing_groups=True,resident_window=value.window.record)
        value.end.update(resident_window=value.window.record,requested_window_complete=True)
        value.end.pop('yielded_for_memory')
        value.report['state']='EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED'
        value.report.pop('adaptiveMemory');value.report.pop('pid')
        cap=value.report['bankCapabilityBeforeStart']
        cap.update(original_facing_groups=True,resident_window=value.window.record,max_phases=1,
                   bank_proof=dict(mode='fresh',phase_begin=0,phase_end=1))
        self.reseal(value.report)
        (value.root/'MEMORY_QUIESCED.json').unlink()
        with patch.object(subject,'zero_prefix_predecessor',side_effect=AssertionError('Natural fresh has no predecessor')):
            records=subject.resident_phase0_inputs(value.case,value.latest,value.body,value.progress,value.policy,
                value.end,value.report,value.attempt,value.window,original_facing_groups=True)
        self.assertEqual(records,[value.policy['resume'],value.end['provisional_phases'][0]])

    def zero_mode(self,on):
        value=self.zero_predecessor_fixture()
        if not on:return value
        value.case.original_facing_groups=True;value.policy['original_facing_groups']=True
        value.zero.before['original_facing_groups']=True
        value.zero.body['policy']=value.save(value.zero.root/'worker/POLICY.json',value.zero.before)
        progress=subject.pinned(value.zero.body['progress_snapshot'])
        progress['fast_policy']=value.zero.body['policy']
        value.zero.body['progress_snapshot']=value.save(value.zero.root/'ZERO.progress.json',progress)
        value.zero.report['bankCapabilityBeforeStart']['original_facing_groups']=True
        self.reseal(value.zero.report)
        value.zero.body['supervision']=value.save(value.zero.root/'SUPERVISION.json',value.zero.report)
        value.zero.proof=value.save(value.zero.root/'CLOSED_ZERO_PREFIX.json',value.zero.body)
        cap=value.report['bankCapabilityBeforeStart'];cap['original_facing_groups']=True
        cap['bank_proof']['parent_closed_proof']=value.zero.proof
        self.reseal(value.report)
        return value

    def test_actual_resident_zero_chain_forwards_true_only_and_old_off_api_works(self):
        for on in (False,True):
            with self.subTest(on=on):
                value=self.zero_mode(on);calls=[]
                if on:
                    def retired(report,source_ref,bank,action,verify_source,*,yielded=False,resident_window=None,
                                original_facing_groups=False):
                        calls.append((yielded,resident_window,original_facing_groups));return value.zero.root/'worker'
                else:
                    def retired(report,source_ref,bank,action,verify_source,*,yielded=False,resident_window=None):
                        calls.append((yielded,resident_window,False));return value.zero.root/'worker'
                options=dict(original_facing_groups=True)if on else{}
                with patch.object(authority.ClosedFastCheckpoint,'_retired',side_effect=retired), \
                     patch.object(authority.ClosedFastCheckpoint,'_sources',return_value=None):
                    records=subject.resident_phase0_inputs(value.case,value.latest,value.body,value.progress,value.policy,
                        value.end,value.report,value.attempt,value.window,**options)
                self.assertIn(value.zero.proof,records)
                self.assertEqual(calls,[(True,value.window,on)])

    def test_resident_and_zero_policy_capability_mode_mismatches_refuse(self):
        for kind in ('resident-policy','resident-capability','zero-policy','zero-capability'):
            with self.subTest(kind=kind):
                value=self.zero_mode(True)
                if kind=='resident-policy':value.policy['original_facing_groups']=1
                elif kind=='resident-capability':
                    value.report['bankCapabilityBeforeStart']['original_facing_groups']=False;self.reseal(value.report)
                elif kind=='zero-policy':
                    value.zero.before['original_facing_groups']=False
                    value.zero.body['policy']=value.save(value.zero.root/'worker/POLICY.json',value.zero.before)
                    progress=subject.pinned(value.zero.body['progress_snapshot']);progress['fast_policy']=value.zero.body['policy']
                    value.zero.body['progress_snapshot']=value.save(value.zero.root/'ZERO.progress.json',progress)
                    value.zero.proof=value.save(value.zero.root/'CLOSED_ZERO_PREFIX.json',value.zero.body)
                    value.report['bankCapabilityBeforeStart']['bank_proof']['parent_closed_proof']=value.zero.proof
                    self.reseal(value.report)
                else:
                    value.zero.report['bankCapabilityBeforeStart']['original_facing_groups']=False;self.reseal(value.zero.report)
                    value.zero.body['supervision']=value.save(value.zero.root/'SUPERVISION.json',value.zero.report)
                    value.zero.proof=value.save(value.zero.root/'CLOSED_ZERO_PREFIX.json',value.zero.body)
                    value.report['bankCapabilityBeforeStart']['bank_proof']['parent_closed_proof']=value.zero.proof
                    self.reseal(value.report)
                with patch.object(authority.ClosedFastCheckpoint,'_retired',return_value=value.zero.root/'worker'), \
                     patch.object(authority.ClosedFastCheckpoint,'_sources',return_value=None),self.assertRaises(ValueError):
                    subject.resident_phase0_inputs(value.case,value.latest,value.body,value.progress,value.policy,
                        value.end,value.report,value.attempt,value.window,original_facing_groups=True)


if __name__=='__main__':unittest.main()
