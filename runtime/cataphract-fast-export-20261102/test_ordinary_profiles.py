"""Actual closed descriptors and sequence loop, with explicit OS boundaries.

No process, native API, GPU, renderer or HOLD is used. Pure record/path checks
and actual owner sequencing/close-first finally execute on disposable files.
Existing lease/Supervisor/Root suites retain their admission and cleanup cases;
these controls cannot establish real native membership or image quality.
"""
import argparse
import ast
from copy import deepcopy
import importlib.util
import hashlib
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

parser=argparse.ArgumentParser()
parser.add_argument('--postimages',type=Path,required=True)
parser.add_argument('--canonical-fast',type=Path,required=True)
parser.add_argument('--depth-control',type=Path,required=True)
parser.add_argument('--keeper-control',type=Path,required=True)
ARGS,REST=parser.parse_known_args()
POST=ARGS.postimages.resolve();FAST=ARGS.canonical_fast.resolve()
sys.path[:0]=[str(POST),str(FAST)]
import ordinary_profiles as P
import ordinary_resident_owner as O
import ordinary_resident_lease as L


class Descriptors(unittest.TestCase):
    def test_real_worker_control_exports_share_the_actual_closed_contract(self):
        for path,profile in ((ARGS.depth_control,P.ORIGINAL_DEPTH14),(ARGS.keeper_control,P.KEEPER14)):
            name='control_contract_'+profile.name.replace('-','_')
            spec=importlib.util.spec_from_file_location(name,path)
            module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
            self.assertTrue(P.exact(module.QUALIFICATION_SCOPE,profile.qualification))
            self.assertTrue(P.exact(module.SAME_FILM_SCOPE,profile.films))
            if profile is P.ORIGINAL_DEPTH14:
                self.assertIs(module._PROFILE,profile)
            self.assertEqual(module.REFERENCE_RELATIVE,P.REFERENCE_RELATIVE)
            self.assertEqual(module.REFERENCE_BYTES,P.REFERENCE_BYTES)
            self.assertEqual(module.REFERENCE_SHA256,P.REFERENCE_SHA)

    def test_default_contract_is_unchanged_and_immutable(self):
        self.assertEqual(P.RESIDENT2.selection,L.SELECTION)
        self.assertEqual(P.RESIDENT2.cli,'--ordinary-resident2')
        self.assertEqual(P.RESIDENT2.scope_schema,'cat-ordinary-resident2-scope/1')
        self.assertEqual(P.RESIDENT2.protocol('ready'),'cat-ordinary-resident-ready/1')
        self.assertEqual(P.RESIDENT2.arms,('single',))
        self.assertEqual((P.RESIDENT2.output_cap,P.RESIDENT2.control_cap),(2**30,16*2**20))
        record=P.KEEPER14.films;record['labels'][0]='foreign'
        self.assertEqual(P.KEEPER14.films['labels'][0],'C_A')
        with self.assertRaises(AttributeError):P.KEEPER14.name='foreign'

    def test_only_known_typed_selections_and_cli_are_accepted(self):
        for profile in P.PROFILES:
            scope=dict(schema=profile.scope_schema,selection=profile.selection)
            self.assertIs(P.profile_for_scope(scope),profile)
            self.assertIs(P.profile_for_cli(profile.cli),profile)
            changed=deepcopy(scope);changed['selection']['extra']=True
            with self.assertRaises(RuntimeError):P.profile_for_scope(changed)
        for value in ('--ordinary-unknown',None):
            with self.assertRaises(RuntimeError):P.profile_for_cli(value)
        scope=dict(schema=P.ORIGINAL_DEPTH14.scope_schema,selection=P.ORIGINAL_DEPTH14.selection)
        scope['selection']['renderJobs']=4.0
        with self.assertRaises(RuntimeError):P.profile_for_scope(scope)

    def hold(self,profile):
        root=Path('C:/exact-repository')
        scope=dict(schema=profile.scope_schema,selection=profile.selection,sourceRef='f'*40,owner={'pinned':'owner'})
        selected='keeper14' if profile is P.KEEPER14 else 'originalDepth14'
        hold=dict(ordinaryDiagnosticOwner=scope['owner'],qualificationScope=profile.qualification,
                  sameFilmScope=profile.films,cyclesConcurrentStatesFactor='0.25')
        hold[selected]=True
        hold[selected+'Reference']=dict(path=str(root/P.REFERENCE_RELATIVE),bytes=P.REFERENCE_BYTES,sha256=P.REFERENCE_SHA)
        return root,scope,hold

    def test_named_diagnostic_holds_refuse_mixed_raw_resident_and_quality_scope(self):
        for profile in (P.KEEPER14,P.ORIGINAL_DEPTH14):
            root,scope,hold=self.hold(profile);profile.validate_hold(hold,scope,root)
            for key,value in (('rawA0Authority',{}),('rawFloatOwner',{}),('residentWindow',{}),
                              ('ordinaryResidentOwner',{}),('originalFacingGroups',True),('actionReadback',True)):
                with self.subTest(profile=profile.name,key=key),self.assertRaises(RuntimeError):
                    profile.validate_hold({**hold,key:value},scope,root)
            changed=deepcopy(hold);changed['qualificationScope']['qualityCredit']=True
            with self.assertRaises(RuntimeError):profile.validate_hold(changed,scope,root)
            changed=deepcopy(hold);changed['sameFilmScope']['samples']=63
            with self.assertRaises(RuntimeError):profile.validate_hold(changed,scope,root)
            changed=deepcopy(hold);changed['keeper14' if profile is P.ORIGINAL_DEPTH14 else 'originalDepth14']=True
            with self.assertRaises(RuntimeError):profile.validate_hold(changed,scope,root)

    def test_exact_arm_argv_never_relabels_a_diagnostic_as_resident_or_raw(self):
        paths=dict(out=Path('C:/numeric'),scratch=Path('C:/scratch'),python=Path(sys.executable))
        for arm in P.ORIGINAL_DEPTH14.arms:
            args=P.ORIGINAL_DEPTH14.worker_args(paths,'f'*40,arm)
            self.assertEqual(args[-2:],('--depth-arm',arm))
            self.assertEqual(len(args),8)
            self.assertNotIn('--ordinary-resident2',args)
        self.assertEqual(P.KEEPER14.worker_args(paths,'f'*40)[-1],'--keeper14')
        with self.assertRaises(RuntimeError):P.ORIGINAL_DEPTH14.worker_args(paths,'f'*40,'unknown')

    def test_both_distinct_native_scratch_roots_are_counted_with_owner_once(self):
        profile=P.ORIGINAL_DEPTH14;root=Path('C:/repo');run=root/'_work/cataphract-fast-export-20261102/fresh'
        paths=dict(python=Path(sys.executable))
        for arm,stamp in (('original','20261201T010101Z'),('current','20261201T010102Z')):
            pilot=profile.arm_root(run,arm)/('actor_same_film_'+stamp)
            paths[arm+'Out']=pilot/'numeric';paths[arm+'Scratch']=pilot/'scratch'
        roots=profile.allocation_roots(run,paths,root)
        self.assertEqual(roots[0],run);self.assertEqual(len(set(roots)),3)
        self.assertEqual(roots[1].name,'actor_same_film_20261201T010101Z')
        self.assertEqual(roots[2].name,'actor_same_film_20261201T010102Z')
        self.assertTrue(all('fast_pilot_scratch' in str(value) for value in roots[1:]))
        self.assertEqual((profile.output_cap,profile.control_cap),(96*2**20,4*2**20))

    def test_native_scratch_resolution_cannot_escape_c_volume_accounting(self):
        root=Path('C:/exact-repository');work=root/'_work/cataphract-fast-export-20261102';run=work/'fresh'
        pilot=run/'actor_same_film_20261201T010101Z'
        paths=dict(out=pilot/'numeric',scratch=pilot/'scratch',python=Path(sys.executable).resolve())
        native=P.KEEPER14.native_scratch_parent(paths,root);real=Path.resolve
        def redirected(path,*args,**kwargs):return Path('D:/redirected') if path==native else real(path,*args,**kwargs)
        with patch.object(Path,'resolve',redirected),self.assertRaisesRegex(RuntimeError,'unredirected'):
            P.KEEPER14.validate_paths(paths,run,root,work,Path(sys.executable).resolve(),fresh=True)

    def test_allocation_rechecks_the_native_scratch_root_itself(self):
        with tempfile.TemporaryDirectory(prefix='ordinary-root-resolution-') as temporary:
            owner=object.__new__(O.OrdinaryResidentOwner);owner.profile=P.KEEPER14
            owner.run=Path(temporary).resolve()/'run';owner.run.mkdir()
            pilot=owner.run/'actor_same_film_20261201T010101Z'
            owner.paths=dict(out=pilot/'numeric',scratch=pilot/'scratch',python=Path(sys.executable))
            native=P.KEEPER14.native_scratch_parent(owner.paths,O.ROOT);real=Path.resolve
            def redirected(path,*args,**kwargs):return Path('D:/redirected') if path==native else real(path,*args,**kwargs)
            with patch.object(Path,'resolve',redirected),self.assertRaisesRegex(RuntimeError,'resolution changed'):
                owner.allocation()

    def closed(self):
        renderer=dict(pid=12,creationFileTime=123)
        row=dict(proofHandlesClosed=True,processHandleSignalled=True,jobMembersAbsent=True,
            exactMemberExits=[dict(identity=renderer,identityExact=True,signaled=True,exitCode=0)],
            emptyJobSnapshot=dict(querySucceeded=True,win32Error=0,assigned=0,count=0,decodedTruncated=False,decodedPids=[]))
        return renderer,row

    def test_only_positively_retired_renderer_and_full_empty_admit_next_arm(self):
        renderer,row=self.closed();P.ORIGINAL_DEPTH14.validate_retirement(row,renderer)
        for key in ('proofHandlesClosed','processHandleSignalled','jobMembersAbsent'):
            with self.subTest(key=key),self.assertRaises(RuntimeError):
                P.ORIGINAL_DEPTH14.validate_retirement({**row,key:False},renderer)
        changed=deepcopy(row);changed['exactMemberExits']=[]
        with self.assertRaises(RuntimeError):P.ORIGINAL_DEPTH14.validate_retirement(changed,renderer)
        for key,value in (('querySucceeded',False),('win32Error',5),('count',1),('assigned',1),('decodedTruncated',True),('decodedPids',[99])):
            changed=deepcopy(row);changed['emptyJobSnapshot'][key]=value
            with self.subTest(key=key),self.assertRaises(RuntimeError):P.ORIGINAL_DEPTH14.validate_retirement(changed,renderer)

    def test_exact_archived_renderer_exit_is_valid_but_pid_only_or_unknown_is_not(self):
        renderer,row=self.closed();row['exactMemberExits']=[]
        row['retiredBeforeJobClose']=dict(exactPriorMembership=True,positiveTerminalIdentityAndExit=True,
            checkedProofHandlesClosed=True,records=[[12,123,0]])
        P.ORIGINAL_DEPTH14.validate_retirement(row,renderer)
        for record in ([12,124,0],[12,123,1],[99,123,0]):
            changed=deepcopy(row);changed['retiredBeforeJobClose']['records']=[record]
            with self.assertRaises(RuntimeError):P.ORIGINAL_DEPTH14.validate_retirement(changed,renderer)


class Sequence(unittest.TestCase):
    def run_sequence(self,*,fail_first=False,exhaust=False):
        temporary=tempfile.TemporaryDirectory(prefix='ordinary-sequence-');self.addCleanup(temporary.cleanup)
        root=Path(temporary.name).resolve();run=root/'run';clock=NS(now=100.)
        owner=object.__new__(O.OrdinaryResidentOwner);owner.profile=P.ORIGINAL_DEPTH14
        owner.run=run;owner.scope_pin={'fixture':'scope'}
        owner.scope=dict(sourceRef='f'*40,executables=[])
        owner.paths={}
        for arm,stamp in (('original','20261201T010101Z'),('current','20261201T010102Z')):
            pilot=owner.profile.arm_root(run,arm)/('actor_same_film_'+stamp)
            owner.paths[arm+'Out']=pilot/'numeric';owner.paths[arm+'Scratch']=pilot/'scratch'
        owner.paths['python']=Path(sys.executable)
        events=[];owner.source_check=lambda:events.append('source');owner.allocation=lambda:0
        job=NS(record=dict(closeAttempted=False),usage=lambda:dict(capBytes=15*2**29,processCapBytes=6*2**30,
            flags=0x2330,affinity=0x5000,priority=0x4000))
        def close():events.append('job-close');job.record['closeAttempted']=True
        job.close=close
        def mask(process,actual,system):actual._obj.value=0x5000;system._obj.value=0xffff;return True
        api=NS(api=NS(GetCurrentProcess=lambda:1,GetProcessAffinityMask=mask))
        class Cancellation:
            def __init__(self,callback):self.callback=callback;self.completed=False;self.error=None
            def close(self):
                if not self.completed:self.callback();self.completed=True
        class Watchdog:
            def __init__(self,cancel,deadline,**kw):self.deadline=deadline;events.append(('whole-deadline',deadline))
            def start(self):pass
            def stop(self):events.append('watchdog-stop');return True
        class Members:
            def __init__(self,*args):events.append('new-members')
            def close(self):events.append('members-close')
            def wait_after_original_close(self):events.append('cancel-wait');return dict(complete=True)
        def arm(api,actual_job,watchdog,members,began,result,name,worker_deadline):
            self.assertIs(actual_job,job);events.append(('arm',name,worker_deadline))
            if fail_first:raise RuntimeError('first arm refusal')
            target=owner.profile.arm_paths(owner.paths,name)['out'].parent
            target.mkdir(parents=True);(target/'SUPERVISION.json').write_text('{}')
            clock.now+=301 if exhaust else 20
            return dict(exactTerminalFixture=True)
        owner._run_arm=arm
        with patch.object(O.time,'perf_counter',side_effect=lambda:clock.now),patch.object(O.native,'Native',return_value=api),\
             patch.object(O.native,'OwnedRunJob',return_value=job),patch.object(O,'host',return_value={}),\
             patch.object(O,'fresh_gpu',return_value=dict(freeMiB=8192)),patch.object(O.shutil,'disk_usage',return_value=NS(free=1000*2**30)),\
             patch.object(O.safety,'OwnedJobCancellation',Cancellation),patch.object(O.safety,'ProgressWatchdog',Watchdog),\
             patch.object(O,'RetainedOuterMembers',Members):
            if fail_first or exhaust:
                with self.assertRaises(RuntimeError):owner.run_once()
                result=O.parsed((run/'RESULT.json').read_bytes())
            else:result=owner.run_once()
        return events,result

    def test_two_sequential_arms_share_original_job_and_one_worker_deadline(self):
        events,result=self.run_sequence()
        self.assertTrue(result['passed'])
        arms=[e for e in events if type(e)is tuple and e[0]=='arm']
        self.assertEqual(arms,[('arm','original',400.),('arm','current',400.)])
        self.assertEqual([e for e in events if type(e)is tuple and e[0]=='whole-deadline'],[('whole-deadline',460.)])
        first=events.index(arms[0]);second=events.index(arms[1])
        self.assertIn('members-close',events[first+1:second])
        self.assertEqual([x['arm'] for x in result['arms']],['original','current'])
        self.assertFalse(result['qualityVerified']);self.assertFalse(result['full45MinuteQualified'])

    def test_first_arm_failure_closes_original_job_and_prevents_second_arm(self):
        events,result=self.run_sequence(fail_first=True)
        self.assertFalse(result['passed']);self.assertIn('job-close',events)
        self.assertEqual([e[1] for e in events if type(e)is tuple and e[0]=='arm'],['original'])
        self.assertLess(events.index('job-close'),events.index('cancel-wait'))

    def test_aggregate_deadline_exhaustion_never_starts_second_arm(self):
        events,result=self.run_sequence(exhaust=True)
        self.assertFalse(result['passed'])
        self.assertEqual([e[1] for e in events if type(e)is tuple and e[0]=='arm'],['original'])
        self.assertIn('Aggregate diagnostic worker budget',result['failure'])

    def test_actual_supervisor_deadline_uses_original_absolute_budget_only_for_diagnostic(self):
        tree=ast.parse((POST/'supervise.py').read_bytes())
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='PilotSupervisor')
        method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='run_pilot')
        start=next(i for i,n in enumerate(method.body) if isinstance(n,ast.Assign)
                   and any(isinstance(t,ast.Name) and t.id=='began' for t in n.targets))
        stop=next(i for i in range(start,len(method.body)) if isinstance(method.body[i],ast.Try))
        code=compile(ast.fix_missing_locations(ast.Module(body=method.body[start:stop],type_ignores=[])),
                     str(POST/'supervise.py'),'exec')
        for profile,now,expected in ((P.RESIDENT2,100.,400.),(P.KEEPER14,120.,400.),
                                     (P.ORIGINAL_DEPTH14,390.,400.)):
            pilot=NS(clock=lambda:now,timeout=300,ordinary_guardian=NS(profile=profile,worker_deadline=400.))
            scope=dict(self=pilot,record={});exec(code,scope)
            self.assertEqual(pilot.deadline,expected)
            self.assertEqual('ordinaryAggregateWorkerDeadline' in scope['record'],profile.diagnostic)


class SupervisorRole(unittest.TestCase):
    def authority(self,profile=None,arm='single',*,contexts=30):
        tree=ast.parse((POST/'supervise.py').read_bytes())
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='PilotSupervisor')
        method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_validate_adaptive_authority')
        root=FAST.parents[1]
        paths=dict(out=Path('C:/numeric'),scratch=Path('C:/scratch'),python=Path(sys.executable))
        if profile is None:
            hold=dict(sameFilmScope=dict(action='lance_walk',phase=0,target='shield_20__face_5',
                maximumContexts=contexts,renderJobs=3,labels=['A','B','A2'],samples=64,scale=2))
            guardian=None;args=('--source-ref','f'*40,'--out','C:/numeric','--scratch','C:/scratch')
        else:
            _,scope,hold=Descriptors().hold(profile)
            # The production method's repository root is an explicit fixture
            # boundary; the same typed reference must match that root exactly.
            selected='keeper14' if profile is P.KEEPER14 else 'originalDepth14'
            hold[selected+'Reference']['path']=str(root/P.REFERENCE_RELATIVE)
            guardian=NS(profile=profile,scope=scope,arm=arm,worker_deadline=400.)
            if len(profile.arms)>1:
                scope['paths']=dict(python=paths['python'])
                for label in profile.arms:
                    scope['paths'][label+'Out']=paths['out'];scope['paths'][label+'Scratch']=paths['scratch']
            else:scope['paths']=paths
            args=profile.worker_args(paths,'f'*40,arm)
        hold['cyclesConcurrentStatesFactor']='0.25'
        hold['adaptiveMemory']=dict(enabled=True,policySha256=hashlib.sha256((FAST/'adaptive_memory.py').read_bytes()).hexdigest(),
            pressureGateSha256=hashlib.sha256((FAST/'pressure_gate.py').read_bytes()).hexdigest())
        pilot=NS(worker=root/P.WORKER,budget=6*2**30,resident=(3 if profile is None and contexts==8 else 4)*2**30,
            timeout=300,blender_threads=2,cycles_allocation_log=True,bank_capability=None,ordinary_guardian=guardian,
            args=args,physical_prestart_credit=False,raw_a0_authority=None,_adaptive_source_identity=None,_adaptive_policy=object())
        authority=NS(profile=NS(schema='cat-adaptive-same-film-control-work-envelope/1'),
            workers={P.WORKER:'f'*64},worker_runtime='blender')
        scope=dict(ROOT=root,GIB=2**30,ADAPTIVE_WORKER='unused',ADAPTIVE_EXPORT_WORKER='unused',
            ADAPTIVE_SAME_FILM_WORKER=P.WORKER,ADAPTIVE_EXPORT_BOOTSTRAP_BYTES=256*2**20,
            ADAPTIVE_BOOTSTRAP_BYTES=64*2**20,ADAPTIVE_EXPORT_CLEANUP_GRACE_SECONDS=60.,
            ADAPTIVE_CLEANUP_GRACE_SECONDS=3.,ADAPTIVE_POLICY_PATH=FAST/'adaptive_memory.py',
            PRESSURE_GATE_PATH=FAST/'pressure_gate.py',JOB_PRIVATE_PATH=FAST/'job_private_commit.py',
            MAX_WORKER_SOURCE_BYTES=256*1024,hashlib=hashlib)
        code=compile(ast.fix_missing_locations(ast.Module(body=[method],type_ignores=[])),str(POST/'supervise.py'),'exec')
        exec(code,scope)
        return scope['_validate_adaptive_authority'],pilot,hold,authority

    def test_actual_legacy_same_film_contract_remains_accepted(self):
        for contexts in (8,30):
            check,pilot,hold,authority=self.authority(contexts=contexts)
            check(pilot,hold,authority,'f'*64)
            self.assertTrue(pilot._adaptive_same_film);self.assertIsNone(pilot._raw_initial_request)

    def test_actual_named_roles_accept_only_their_exact_arm_argv(self):
        for profile,arm in ((P.KEEPER14,'single'),(P.ORIGINAL_DEPTH14,'original'),(P.ORIGINAL_DEPTH14,'current')):
            check,pilot,hold,authority=self.authority(profile,arm)
            check(pilot,hold,authority,'f'*64)
            self.assertTrue(pilot._adaptive_same_film);self.assertIsNone(pilot._raw_initial_request)
            pilot.args=pilot.args+('--raw-float-witness-spec','foreign')
            with self.assertRaises(ValueError):check(pilot,hold,authority,'f'*64)

    def test_actual_named_hold_without_retained_lease_refuses(self):
        check,pilot,hold,authority=self.authority(P.KEEPER14)
        pilot.ordinary_guardian=None
        with self.assertRaisesRegex(ValueError,'retained parent lease'):check(pilot,hold,authority,'f'*64)


if __name__=='__main__':unittest.main(argv=[sys.argv[0]]+REST)
