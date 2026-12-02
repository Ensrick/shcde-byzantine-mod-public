"""Actual parser/finalizer; no actor module, native runtime, HOLD or renderer.

This verifies only the worker report/selection protocol. Parent process exit,
Job closure, source lifecycle and the original/current adapters require their
separate tests and actual bounded run; numeric success is never that proof.
"""
import argparse
import ast
import builtins
from copy import deepcopy
from contextlib import redirect_stderr
import importlib.util
import io
import hashlib
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

parser=argparse.ArgumentParser(add_help=False)
parser.add_argument('--entry',type=Path,required=True)
parser.add_argument('--profiles',type=Path)
parser.add_argument('--envelope',type=Path,default=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod/runtime/cataphract-fast-export-20261102/work_envelope.py'))
args,remaining=parser.parse_known_args();sys.argv=[sys.argv[0],*remaining]
spec=importlib.util.spec_from_file_location('depth_entry_subject',args.entry)
subject=importlib.util.module_from_spec(spec);spec.loader.exec_module(subject)


def loaded(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module
    spec.loader.exec_module(module);return module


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


if args.profiles is not None:
    class ActualActorMemoryBoundaries(unittest.TestCase):
        """Actual budget/authorize and main binding statements, no main startup.

        The closed profile and WorkEnvelope implementations execute. HOLD reads,
        publication location/current-file IO, metadata authority, Role and memory
        sampler are explicit interfaces. These tests do not prove a kernel Job,
        actual publication, loaded renderer, source readiness or image quality.
        """
        def setUp(self):
            self.profiles=loaded('ordinary_profiles',args.profiles)

        def tight_hold(self):
            profile=self.profiles.ORIGINAL_DEPTH14_TIGHT3
            return dict(originalDepth14=True,ordinaryMemoryPreset=profile.memory_preset,
                ordinaryDiagnosticOwner=dict(schema=profile.owner_schema))

        def budget_assignment(self):
            tree=ast.parse(args.entry.read_bytes())
            main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
            return next(n for n in main.body if isinstance(n,ast.Assign) and
                isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='memory_budget')

        def main_call_and_check(self,name):
            main=next(n for n in ast.parse(args.entry.read_bytes()).body if isinstance(n,ast.FunctionDef) and n.name=='main')
            found=[]
            for parent in ast.walk(main):
                for _,children in ast.iter_fields(parent):
                    if not isinstance(children,list):continue
                    for index,node in enumerate(children):
                        if not isinstance(node,ast.Assign) or not isinstance(node.value,ast.Call):continue
                        call=node.value.func
                        actual=(call.id if isinstance(call,ast.Name) else
                            call.value.id+'.'+call.attr if isinstance(call,ast.Attribute) and isinstance(call.value,ast.Name) else '')
                        if actual==name:
                            self.assertLess(index+1,len(children));found.append((node,children[index+1]))
            self.assertEqual(len(found),1,'One actual budget-bound call/check pair')
            self.assertIsInstance(found[0][1],ast.Expr)
            return found[0]

        def execute(self,nodes,scope):
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(args.entry),'exec'),scope)

        def test_default_and_keeper_budget_do_not_import_a_new_profile(self):
            original=builtins.__import__
            def guarded(name,*a,**kw):
                if name=='ordinary_profiles':raise AssertionError('Default/keeper profile import forbidden')
                return original(name,*a,**kw)
            with patch.object(builtins,'__import__',guarded):
                for keeper in (False,True):
                    self.assertEqual(subject.memory_budget({},keeper14=keeper),(6*2**30,4*2**30))
                    with self.assertRaises(RuntimeError):
                        subject.memory_budget(self.tight_hold(),keeper14=keeper)

        def test_exact_tight_original_and_current_select_only_275_private_35_resident(self):
            for arm in ('original','current'):
                self.assertEqual(subject.memory_budget(self.tight_hold(),depth_arm=arm),(11*2**28,7*2**29))
                # An absent marker is the unchanged standard depth role.
                self.assertEqual(subject.memory_budget({},depth_arm=arm),(6*2**30,4*2**30))

        def test_missing_malformed_mixed_and_raw_memory_roles_refuse(self):
            base=self.tight_hold()
            variants=[]
            for owner in (None,{},dict(schema='cat-ordinary-resident-owner/1')):
                variants.append({**deepcopy(base),'ordinaryDiagnosticOwner':owner})
            variants.extend(({**deepcopy(base),'keeper14':True},{**deepcopy(base),'residentWindow':{}},
                {**deepcopy(base),'rawA0Authority':{}},{**deepcopy(base),'ordinaryResidentOwner':{}}))
            malformed=deepcopy(base);malformed['ordinaryMemoryPreset']['limits']['innerJobBytes']=float(11*2**28)
            variants.append(malformed)
            variants.append({**deepcopy(base),'ordinaryMemoryPreset':{'name':'tight3'}})
            for hold in variants:
                with self.subTest(hold=hold),self.assertRaises(RuntimeError):subject.memory_budget(hold,depth_arm='original')
            with self.assertRaises(RuntimeError):subject.memory_budget(base,keeper14=True,depth_arm='original')
            with self.assertRaises(RuntimeError):subject.memory_budget(base,depth_arm='unknown')

        def test_actual_authorize_uses_real_tight_work_envelope_and_preserves_metadata_gate(self):
            E=loaded('depth_actor_fixture_work_envelope',args.envelope)
            profile=self.profiles.ORIGINAL_DEPTH14_TIGHT3
            source=args.entry.read_bytes();metadata=[];envelopes=[]
            control=NS(QUALIFICATION_SCOPE=profile.qualification,SAME_FILM_SCOPE=profile.films,
                REFERENCE_RELATIVE=self.profiles.REFERENCE_RELATIVE,REFERENCE_BYTES=self.profiles.REFERENCE_BYTES,
                REFERENCE_SHA256=self.profiles.REFERENCE_SHA)
            hold=self.tight_hold()
            hold.update(schema='cat-export-resource-safety-hold/1',active=False,
                qualificationScope=profile.qualification,sameFilmScope=profile.films,
                gpuEntryWait=deepcopy(subject.GPU_ENTRY_WAIT_POLICY),cyclesConcurrentStatesFactor='0.25',
                originalDepth14Reference=dict(path=str(subject.ROOT/self.profiles.REFERENCE_RELATIVE),
                    bytes=self.profiles.REFERENCE_BYTES,sha256=self.profiles.REFERENCE_SHA))
            hold['workEnvelope']=dict(schema=subject.SCHEMA,stage=subject.STAGE,
                maxJobBytes=11*2**28,maxResidentBytes=7*2**29,maxTimeoutSeconds=300,
                blenderThreads=2,cyclesAllocationLog=True,
                allowedWorkers=[dict(path=subject.WORKER,sha256=hashlib.sha256(source).hexdigest())])
            def envelope(value):
                result=E.WorkEnvelope.from_hold(value);envelopes.append(result);return result
            safety=NS(require_released_hold=lambda:hold,load_work_envelope=envelope)
            class PublishedFile:
                def resolve(self):return subject.ROOT/subject.WORKER
                def read_bytes(self):return source
            def publication_path(value):
                return PublishedFile() if Path(value)==Path(subject.__file__) else Path(value)
            with patch.dict(sys.modules,{'resource_safety':safety,'original_depth14_control':control,
                    'action_export':NS(authorize_metadata_reference=lambda h,o:metadata.append((h,o)))}),\
                 patch.dict('os.environ',{'CYCLES_CONCURRENT_STATES_FACTOR':'0.25'}),\
                 patch.object(subject,'Path',publication_path):
                for arm in ('original','current'):
                    self.assertIs(subject.authorize(depth_arm=arm),hold)
                self.assertEqual(len(metadata),2)
                self.assertTrue(all(pair==(hold,subject.ORACLE) for pair in metadata))
                self.assertTrue(all(env.max_job==11*2**28 and env.max_resident==7*2**29 for env in envelopes))
                for key,value in (('maxJobBytes',5*2**29),('maxResidentBytes',3*2**30)):
                    exact=hold['workEnvelope'][key];hold['workEnvelope'][key]=value;before=len(metadata)
                    with self.subTest(bound=key),self.assertRaises(ValueError):subject.authorize(depth_arm='original')
                    self.assertEqual(len(metadata),before);hold['workEnvelope'][key]=exact

        def test_actual_main_role_receives_selected_budget_and_refuses_wrong_runtime(self):
            nodes=[self.budget_assignment(),*self.main_call_and_check('Cpu1ToGpu2Role.from_start_token')]
            for observed in (11*2**28,6*2**30):
                calls=[];token=object()
                def from_start(value,**kw):
                    calls.append((value,kw));return NS(check_runtime=lambda:dict(job_limit_bytes=observed))
                scope=dict(authority=self.tight_hold(),args=NS(keeper14=False,depth_arm='original',start_token=token),
                    memory_budget=subject.memory_budget,Cpu1ToGpu2Role=NS(from_start_token=from_start),need=subject.need)
                if observed==11*2**28:self.execute(nodes,scope)
                else:
                    with self.assertRaises(RuntimeError):self.execute(nodes,scope)
                self.assertEqual(calls,[(token,dict(max_job_bytes=11*2**28))])

        def test_actual_main_sampler_receives_selected_budget_and_refuses_wrong_job(self):
            nodes=[self.budget_assignment(),*self.main_call_and_check('current_memory_sampler')]
            for observed in (11*2**28,6*2**30):
                calls=[]
                def sampler(**kw):calls.append(kw);return object(),dict(currentJob=dict(jobMemoryLimit=observed))
                scope=dict(authority=self.tight_hold(),args=NS(keeper14=False,depth_arm='current'),
                    memory_budget=subject.memory_budget,current_memory_sampler=sampler,need=subject.need)
                if observed==11*2**28:self.execute(nodes,scope)
                else:
                    with self.assertRaises(RuntimeError):self.execute(nodes,scope)
                self.assertEqual(calls,[dict(max_job_bytes=11*2**28)])


if __name__=='__main__':unittest.main()
