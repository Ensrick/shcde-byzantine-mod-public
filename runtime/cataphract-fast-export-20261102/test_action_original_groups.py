"""Authored opt-in action-boundary controls; no Blender, service or GPU job.

Actual authorization/main/Capture/driver code is exercised through existing
fake interfaces and the existing tiny original-Writer fixture. Native quality,
memory fit and role activation are not established by these controls.
"""
import ast
import builtins
import copy
import importlib.util
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=next(parent for parent in HERE.parents if (parent/'.git').exists())
FAST=ROOT/'runtime/cataphract-fast-export-20261102'
sys.path.insert(0,str(FAST))
import action_export as canonical
import test_action_export as fixture

if HERE==FAST:
    subject=canonical
elif HERE==ROOT/'_work/cataphract-fast-export-20261102/action_original_groups_source':
    spec=importlib.util.spec_from_file_location('original_groups_action_under_test',HERE/'action_export.py')
    subject=importlib.util.module_from_spec(spec);spec.loader.exec_module(subject)
    for name in ('HERE','ROOT','WORK','NATIVE','FAST','PROTECTED_BANK','FROZEN'):
        setattr(subject,name,getattr(canonical,name))
else:
    raise RuntimeError('Unrecognized action-group test location')


def tree(module):
    return ast.parse(Path(module.__file__).read_bytes())


def definition(module,name):
    return next(node for node in tree(module).body if getattr(node,'name',None)==name)


def execute(nodes,namespace):
    exec(compile(ast.Module(body=copy.deepcopy(nodes),type_ignores=[]),str(Path(subject.__file__))+'@boundary','exec'),namespace)


class Tests(unittest.TestCase):
    recipe=fixture.Tests.recipe
    capture=fixture.Tests.capture
    client=fixture.Tests.client
    writer=fixture.Tests.writer
    exporter=fixture.Tests.exporter
    folder=fixture.Tests.folder
    progress=fixture.Tests.progress
    assert_closed=fixture.Tests.assert_closed

    def setUp(self):
        route=patch.object(fixture,'subject',subject);route.start();self.addCleanup(route.stop)
        fixture.Tests.setUp(self)

    def hold(self,*,on=False):
        hold=dict(workEnvelope=dict(stage='adaptive-export-phase',schema='cat-adaptive-export-phase-work-envelope/1'),
            cyclesConcurrentStatesFactor='0.25',adaptiveMemory=dict(enabled=True,
                policySha256=subject.sha(FAST/'adaptive_memory.py'),
                pressureGateSha256=subject.sha(FAST/'pressure_gate.py')))
        if on:hold.update(originalFacingGroups=True,actionReadback=True,
                          residentWindow=dict(action='lance_walk',maxPhases=2))
        calls=[]
        safety=NS(require_released_hold=lambda:hold,
            load_work_envelope=lambda value:NS(validate_pilot=lambda *a,**k:calls.append((a,k))))
        return hold,calls,safety

    def selection(self):
        return dict(action_readback=True,resident_phase_commits=True,action='lance_walk',
                    max_phases=2,original_facing_groups=True)

    def cli(self,*,on=False):
        args=[]
        for name in ('start-token','bank','out','scratch','cache','dll','build-manifest','python'):
            args+=['--'+name,str(self.outputs/name)]
        return args+['--source-ref','1'*40,'--action','lance_walk' if on else 'mace_rest',
            '--max-phases','2' if on else '1','--cooperative-memory']+(
            ['--resident-phase-commits','--action-readback','--original-facing-groups']if on else [])

    def test_exact_hold_selection_and_separate4GiB_forecast_default3GiB_unchanged(self):
        for on in (False,True):
            with self.subTest(on=on):
                hold,calls,safety=self.hold(on=on);before=copy.deepcopy(hold)
                with patch.dict(os.environ,{'CYCLES_CONCURRENT_STATES_FACTOR':'0.25'}):
                    environment=dict(os.environ)
                    with patch.dict(sys.modules,resource_safety=safety):
                        result=subject.authorize_cooperative_memory(**(self.selection()if on else {}))
                    self.assertEqual(dict(os.environ),environment)
                self.assertEqual(hold,before)
                self.assertEqual(result,hold['residentWindow']if on else None)
                self.assertEqual(len(calls),1)
                self.assertEqual(calls[0][1],dict(budget=6*2**30,resident=(4 if on else 3)*2**30,
                    timeout=300,blender_threads=2,cycles_allocation_log=True,worker_runtime='blender'))
                self.assertEqual(subject.ADAPTIVE_RESIDENT_BYTES,3*2**30)

    def test_malformed_hold_selection_and_incompatible_action_roles_refuse(self):
        hold,calls,safety=self.hold(on=True)
        with patch.dict(os.environ,{'CYCLES_CONCURRENT_STATES_FACTOR':'0.25'}),patch.dict(sys.modules,resource_safety=safety):
            for value in (None,False,0,1,'true',[],{}):
                with self.subTest(declared=value):
                    hold['originalFacingGroups']=value
                    with self.assertRaisesRegex(RuntimeError,'exact HOLD boolean'):
                        subject.authorize_cooperative_memory(**self.selection())
            hold['originalFacingGroups']=True
            for value in (None,0,1,'true'):
                with self.subTest(request=value),self.assertRaisesRegex(RuntimeError,'exact HOLD boolean'):
                    subject.authorize_cooperative_memory(**{**self.selection(),'original_facing_groups':value})
            with self.assertRaisesRegex(RuntimeError,'exact HOLD boolean'):
                subject.authorize_cooperative_memory(**{**self.selection(),'original_facing_groups':False})
            for change in (dict(resident_phase_commits=False),dict(action_readback=False),dict(action='mace_rest')):
                local=copy.deepcopy(hold)
                if change.get('resident_phase_commits')is False:hold.pop('residentWindow',None)
                if change.get('action_readback')is False:hold['actionReadback']=False
                if 'action'in change:hold['residentWindow']['action']=change['action']
                with self.subTest(change=change),self.assertRaisesRegex(RuntimeError,'resident lance_walk action-readback'):
                    subject.authorize_cooperative_memory(**{**self.selection(),**change})
                hold.clear();hold.update(local)
        self.assertEqual(calls,[])

    def test_cli_rejects_incomplete_gate_then_renews_exact_selection_after_start(self):
        full=self.cli(on=True)
        for flag in ('--cooperative-memory','--resident-phase-commits','--action-readback'):
            args=[value for value in full if value!=flag]
            with self.subTest(missing=flag),patch.object(subject,'authorize_cooperative_memory',
                    side_effect=AssertionError('Authority must not run')):
                with self.assertRaisesRegex(RuntimeError,'Original facing groups require'):
                    subject.main(args)
        for on in (False,True):
            events=[];expected=self.selection()if on else dict(action_readback=False)
            def authority(**kwargs):
                self.assertEqual(kwargs,expected);events.append('authority')
                if len(events)==3:raise RuntimeError('Exact renewal stop before assets')
                return dict(action='lance_walk',maxPhases=2)if on else None
            with self.subTest(on=on),patch.object(subject,'authorize_cooperative_memory',side_effect=authority), \
                 patch.dict(sys.modules,material_probe=NS(await_start=lambda token:events.append('START'))):
                with self.assertRaisesRegex(RuntimeError,'Exact renewal stop'):
                    subject.main(self.cli(on=on))
            self.assertEqual(events,['authority','START','authority'])
        self.assertFalse(self.bank.exists());self.assertEqual(self.captures,[])

    def test_actual_capture_and_conditional_pin_provenance_fragments_default_off(self):
        main=definition(subject,'main')
        capture_node=next(node for node in main.body if isinstance(node,ast.ClassDef)and node.name=='Capture')
        conditionals=[node for node in main.body if isinstance(node,ast.If)
                      and ast.unparse(node.test)=='args.original_facing_groups']
        self.assertEqual(len(conditionals),4)
        for on in (False,True):
            calls=[];sentinels={key:object()for key in ('scratch','prepared','encode','stage','plan')}
            native=NS(data=NS(objects=object(),meshes=object()))
            namespace=dict(subject.__dict__,pressure_gate=object(),cleanup_progress=None,bpy=native,
                identity=lambda:None,args=NS(original_facing_groups=on),own=[],provenance={},authority_options={},
                adaptive_capture_stage=lambda gate:sentinels['stage'],**{key:sentinels[key]for key in ('scratch','prepared','encode')})
            def create(*args,**kwargs):calls.append((args,kwargs));return NS()
            namespace.update(create_capture=create,freeze_snapshot_boundary=lambda *a,**k:'owned-boundary')
            execute([capture_node],namespace)
            native_import=builtins.__import__
            def imports(name,*args,**kwargs):
                if name=='original_facing_group':
                    if not on:self.fail('Default path imported optional planner')
                    return NS(OriginalFacingGroupPlanner=sentinels['plan'])
                return native_import(name,*args,**kwargs)
            with patch('builtins.__import__',imports):execute(conditionals,namespace)
            item=object();created=namespace['Capture'](item)
            expected=dict(full_inventory=True,prepared=sentinels['prepared'],encoder=sentinels['encode'],stage=sentinels['stage'])
            if on:expected.update(max_contexts=30,max_pixels=2**20,plan_policy=sentinels['plan'])
            self.assertEqual(calls,[((item,sentinels['scratch']),expected)])
            self.assertEqual(created.boundary,'owned-boundary')
            self.assertEqual(namespace['own'],[FAST/'original_facing_group.py']if on else [])
            self.assertEqual(namespace['provenance'],dict(original_facing_groups=True)if on else {})
            self.assertEqual(namespace['authority_options'],dict(original_facing_groups=True)if on else {})
        old_capture=next(node for node in definition(canonical,'main').body if isinstance(node,ast.ClassDef)and node.name=='Capture')
        old_close=next(node for node in old_capture.body if getattr(node,'name',None)=='close')
        new_close=next(node for node in capture_node.body if getattr(node,'name',None)=='close')
        self.assertEqual(ast.dump(new_close),ast.dump(old_close))

    def test_typed_provenance_and_mixed_mode_resume_refuse_before_writer_mutation(self):
        for value in (None,0,1,'true'):
            self.provenance['original_facing_groups']=value
            with self.subTest(value=value),self.assertRaisesRegex(RuntimeError,'provenance must be an exact bool'):
                self.exporter()
        self.provenance['original_facing_groups']=True
        self.exporter().run(1)
        before=self.writer_calls
        self.provenance.pop('original_facing_groups')
        with self.assertRaisesRegex(RuntimeError,'original-facing-group selection changed'):
            self.exporter().run(1)
        self.assertEqual(self.writer_calls,before)
        self.assertEqual(self.progress()['phases_done'],1)
        self.assert_closed()

    def test_default_real_phase_writer_inventory_and_policy_shape_preserved(self):
        result=self.exporter(phase_factory=fixture.native.PhaseExporter).run(1)
        self.assertTrue(result['complete'])
        progress=self.progress()
        self.assertEqual(len(progress['prefixes']),80)
        self.assertTrue(all(row['slots']==8 for row in progress['prefixes'].values()))
        end=subject.read(next(self.outputs.glob('attempt_*/END.json')))
        self.assertEqual(end['phase_end'],1)
        policy=subject.read(next(self.outputs.glob('attempt_*/POLICY.json')))
        self.assertNotIn('original_facing_groups',policy)
        self.assertFalse(policy['quality_equivalence_verified'])
        self.assert_closed()


if __name__=='__main__':unittest.main()
