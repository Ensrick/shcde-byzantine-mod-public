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
import json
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
parser.add_argument('--operational-template',type=Path)
ARGS,REST=parser.parse_known_args()
POST=ARGS.postimages.resolve();FAST=ARGS.canonical_fast.resolve()
sys.path[:0]=[str(POST),str(FAST)]
import ordinary_profiles as P
import ordinary_resident_owner as O
import ordinary_resident_lease as L


class Descriptors(unittest.TestCase):
    def test_resident3_is_a_fixed_additive_bank_profile(self):
        profile = P.RESIDENT3
        self.assertIs(P.profile_for_cli('--ordinary-resident3'), profile)
        self.assertFalse(profile.diagnostic)
        self.assertEqual(profile.resident_window, dict(action='lance_walk', maxPhases=3))
        self.assertEqual(profile.limits, P.RESIDENT2.limits)
        self.assertEqual(profile.worker, P.RESIDENT2.worker)
        self.assertEqual(profile.arms, P.RESIDENT2.arms)
        self.assertEqual(profile.output_cap, P.RESIDENT2.output_cap)
        self.assertEqual(profile.control_cap, P.RESIDENT2.control_cap)
        self.assertEqual(P.RESIDENT2.resident_window, dict(action='lance_walk', maxPhases=2))
        for schema, selection in ((P.RESIDENT2.scope_schema, profile.selection),
                                  (profile.scope_schema, P.RESIDENT2.selection)):
            with self.subTest(schema=schema), self.assertRaises(RuntimeError):
                P.profile_for_scope(dict(schema=schema, selection=selection))
        with self.assertRaises(RuntimeError):
            _ = P.ORIGINAL_DEPTH14.resident_window

    def test_tight3_named_preset_preserves_standard_defaults_and_exact_film_contract(self):
        tight=P.ORIGINAL_DEPTH14_TIGHT3
        self.assertIs(P.profile_for_cli('--ordinary-original-depth14-tight3'),tight)
        self.assertIs(P.profile_for_scope(dict(schema='cat-ordinary-original-depth14-tight3-scope/1',
            selection=tight.selection)),tight)
        self.assertTrue(tight.tight_memory)
        self.assertEqual(tight.selection['memoryPreset'],'tight3')
        self.assertEqual(tight.arms,('original','current'))
        self.assertEqual(tight.qualification,P.ORIGINAL_DEPTH14.qualification)
        self.assertEqual(tight.films,P.ORIGINAL_DEPTH14.films)
        expected=dict(L.LIMITS,innerJobBytes=11*2**28,outerJobBytes=3*2**30,
            outerProcessBytes=11*2**28,startupPhysicalBytes=31*2**28,startupCommitBytes=29*2**28)
        self.assertEqual(tight.limits,expected)
        self.assertEqual(tight.resident_bytes,7*2**29)
        changed=tight.limits;changed['outerJobBytes']=6*2**30
        self.assertEqual(tight.limits,expected)
        for profile in (P.RESIDENT2,P.KEEPER14,P.ORIGINAL_DEPTH14):
            with self.subTest(profile=profile.name):
                self.assertFalse(profile.tight_memory)
                self.assertEqual(profile.limits,L.LIMITS)
        self.assertFalse(tight.qualification['qualityCredit'])
        self.assertFalse(tight.qualification['fullPhase'])

    def test_tight3_actual_job_validators_require_selected_caps_and_unchanged_ownership_flags(self):
        tight=P.ORIGINAL_DEPTH14_TIGHT3
        inner=dict(limitBytes=11*2**28,flags=0x2230,affinity=0x5000,priorityClass=0x4000)
        outer=dict(capBytes=3*2**30,processCapBytes=11*2**28,flags=0x2330,affinity=0x5000,priority=0x4000)
        L.inner_limits(inner,limits=tight.limits);L.outer_limits(outer,limits=tight.limits)
        for validator,row,key,value in ((L.inner_limits,inner,'limitBytes',6*2**30),
                (L.outer_limits,outer,'capBytes',15*2**29),
                (L.outer_limits,outer,'processCapBytes',6*2**30),
                (L.inner_limits,inner,'flags',0x2a30),(L.outer_limits,outer,'flags',0x2b30),
                (L.inner_limits,inner,'affinity',3),(L.outer_limits,outer,'priority',0x20)):
            with self.subTest(key=key,value=value),self.assertRaises(RuntimeError):
                validator({**row,key:value},limits=tight.limits)
        with self.assertRaises(RuntimeError):L.inner_limits(inner)
        with self.assertRaises(RuntimeError):L.outer_limits(outer)

    def test_tight3_actual_host_admission_is_separate_from_unchanged_live_floor(self):
        tight=P.ORIGINAL_DEPTH14_TIGHT3
        for admission,physical,commit in ((True,31*2**28,29*2**28),(False,4*2**30,4*2**30)):
            row=dict(measuredAt=10.,querySeconds=.1,osProcessCount=120,
                availablePhysical=physical,processAvailableCommit=commit,systemAvailableCommit=commit)
            with patch.object(O.time,'perf_counter',return_value=10.):
                self.assertIs(O.host(NS(sample=lambda owned:row),admission=admission,limits=tight.limits),row)
                for key in ('availablePhysical','processAvailableCommit','systemAvailableCommit'):
                    changed={**row,key:row[key]-1}
                    with self.subTest(admission=admission,key=key),self.assertRaises(RuntimeError):
                        O.host(NS(sample=lambda owned:changed),admission=admission,limits=tight.limits)
                if admission:
                    with self.assertRaises(RuntimeError):O.host(NS(sample=lambda owned:row),admission=True)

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
        scope=dict(schema=profile.scope_schema,selection=profile.selection,sourceRef='f'*40,
                   owner={'schema':profile.owner_schema,'pinned':'owner'})
        selected='keeper14' if profile is P.KEEPER14 else 'originalDepth14'
        hold=dict(ordinaryDiagnosticOwner=scope['owner'],qualificationScope=profile.qualification,
                  sameFilmScope=profile.films,cyclesConcurrentStatesFactor='0.25')
        hold[selected]=True
        hold[selected+'Reference']=dict(path=str(root/P.REFERENCE_RELATIVE),bytes=P.REFERENCE_BYTES,sha256=P.REFERENCE_SHA)
        if profile.tight_memory:
            scope.update(limits=profile.limits,memoryPreset=profile.memory_preset)
            hold['ordinaryMemoryPreset']=profile.memory_preset
        return root,scope,hold

    def test_tight3_scope_and_hold_must_both_bind_the_exact_closed_memory_record(self):
        tight=P.ORIGINAL_DEPTH14_TIGHT3;root,scope,hold=self.hold(tight)
        tight.validate_hold(hold,scope,root)
        for owner,key in ((scope,'memoryPreset'),(hold,'ordinaryMemoryPreset')):
            saved=owner.pop(key)
            with self.subTest(missing=key),self.assertRaises(RuntimeError):tight.validate_hold(hold,scope,root)
            owner[key]=saved
            owner[key]={**saved,'extra':True}
            with self.subTest(unknown=key),self.assertRaises(RuntimeError):tight.validate_hold(hold,scope,root)
            owner[key]=saved
        for profile in (P.KEEPER14,P.ORIGINAL_DEPTH14):
            standard_root,standard_scope,standard_hold=self.hold(profile)
            standard_hold['ordinaryMemoryPreset']=tight.memory_preset
            with self.subTest(profile=profile.name),self.assertRaises(RuntimeError):
                profile.validate_hold(standard_hold,standard_scope,standard_root)

    def idle(self):
        root,scope,hold=self.hold(P.ORIGINAL_DEPTH14)
        selected=dict(schema='cat-owned-gpu-scheduling/1',priorityClass=0,helperSha256='a'*64)
        scope.update(gpuScheduling=deepcopy(selected),gpuEntryWait=deepcopy(P.IDLE_GPU_ENTRY_WAIT_POLICY),
            sourcePins=[dict(path='C:/exact/gpu_process_priority.py',sha256='a'*64,bytes=1)])
        hold.update(gpuScheduling=deepcopy(selected),gpuEntryWait=deepcopy(P.IDLE_GPU_ENTRY_WAIT_POLICY))
        return root,scope,hold

    def test_explicit_idle_is_paired_detached_and_does_not_change_budgets_or_films(self):
        root,scope,hold=self.idle();before=deepcopy((P.ORIGINAL_DEPTH14.limits,P.ORIGINAL_DEPTH14.films))
        selected=P.selected_gpu_scheduling(hold,scope);P.ORIGINAL_DEPTH14.validate_hold(hold,scope,root)
        selected['priorityClass']=1
        self.assertEqual(hold['gpuScheduling']['priorityClass'],0)
        self.assertEqual(before,(P.ORIGINAL_DEPTH14.limits,P.ORIGINAL_DEPTH14.films))
        self.assertIsNone(P.selected_gpu_scheduling({}))
        self.assertIsNone(P.selected_gpu_scheduling(dict(gpuScheduling=dict(priorityClass=1))))

    def test_absent_gpu_mode_does_not_decode_optional_json(self):
        with patch.object(P.json,'loads',side_effect=AssertionError('Dormant GPU mode decoded optional JSON')):
            self.assertIsNone(P.selected_gpu_scheduling({}))
            self.assertIsNone(P.selected_gpu_scheduling(dict(gpuScheduling=dict(priorityClass=1))))

    def test_idle_partial_unknown_or_mismatched_authority_refuses(self):
        for owner,key in (('hold','gpuScheduling'),('scope','gpuScheduling'),('hold','gpuEntryWait'),('scope','gpuEntryWait')):
            _,scope,hold=self.idle();{'scope':scope,'hold':hold}[owner].pop(key)
            with self.subTest(owner=owner,key=key),self.assertRaises(RuntimeError):P.selected_gpu_scheduling(hold,scope)
        for key,value in (('priorityClass',False),('priorityClass',1),('helperSha256','b'*64),('extra',True)):
            _,scope,hold=self.idle();hold['gpuScheduling'][key]=value
            with self.subTest(key=key,value=value),self.assertRaises(RuntimeError):P.selected_gpu_scheduling(hold,scope)
        _,scope,hold=self.idle();hold['gpuEntryWait']['minimumFreeMiB']=2048
        with self.assertRaises(RuntimeError):P.selected_gpu_scheduling(hold,scope)
        _,scope,hold=self.idle();scope['sourcePins']*=2
        with self.assertRaises(RuntimeError):P.selected_gpu_scheduling(hold,scope)

    def test_idle_refuses_raw_keeper_tight_and_nonordinary_roles(self):
        for key,value in (('rawFloatOwner',{}),('keeper14',True),('ordinaryResidentOwner',{}),
                          ('ordinaryMemoryPreset',P.ORIGINAL_DEPTH14_TIGHT3.memory_preset),('originalDepth14',False)):
            _,scope,hold=self.idle();hold[key]=value
            with self.subTest(key=key),self.assertRaises(RuntimeError):P.selected_gpu_scheduling(hold,scope)
        for profile in (P.KEEPER14,P.ORIGINAL_DEPTH14_TIGHT3,P.RESIDENT2):
            _,scope,hold=self.idle();scope['schema']=profile.scope_schema;scope['selection']=profile.selection
            with self.subTest(profile=profile.name),self.assertRaises(RuntimeError):P.selected_gpu_scheduling(hold,scope)

    def test_priority_observation_requires_fresh_same_creation_identity_and_scope(self):
        _,scope,hold=self.idle();selected=hold['gpuScheduling'];renderer=dict(pid=40,creationFileTime=80)
        scope_pin=dict(path='C:/scope',sha256='f'*64,bytes=5)
        proof=dict(schema='cat-owned-process-gpu-priority/1',pid=40,identity=dict(pid=40,creation_filetime=80,live=True),
            priority_class=0,scope=scope_pin,measuredAt=10.)
        bundle=dict(selection=selected,proof=proof)
        self.assertIs(P.validate_gpu_scheduling_proof(bundle,selected,renderer,scope_pin,10.5),bundle)
        for mutation in (lambda x:x['proof'].update(priority_class=1),lambda x:x['proof']['identity'].update(creation_filetime=81),
                         lambda x:x['proof'].update(measuredAt=8.),lambda x:x['proof'].update(measuredAt=11.),
                         lambda x:x['proof'].update(scope={}),lambda x:x['selection'].update(helperSha256='b'*64)):
            changed=deepcopy(bundle);mutation(changed)
            with self.subTest(changed=changed),self.assertRaises(RuntimeError):
                P.validate_gpu_scheduling_proof(changed,selected,renderer,scope_pin,10.5)

    @unittest.skipIf(ARGS.operational_template is None,'Retained operational proposal is an explicitly supplied fixture')
    def test_actual_standard_template_optin_uses_real_stage_and_envelope_without_release(self):
        # An in-memory proposal from the actual retained operational template,
        # not another handwritten envelope. No source/Git qualification or
        # launch authority is inferred for these uncommitted postimages.
        template=json.loads(ARGS.operational_template.read_bytes())
        scope=deepcopy(template['scopeTemplate']);hold=deepcopy(template['holdReplacementFieldsTemplate'])
        baseline=deepcopy((scope['selection'],scope['limits'],hold['qualificationScope'],hold['sameFilmScope']))
        actor=ARGS.operational_template.parents[1]/'ordinary-idle-source-1/actor/postimages/actor_same_film_probe.py'
        helper=POST/'gpu_process_priority.py'
        def source(path):
            raw=path.read_bytes();return dict(path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        actor_row,helper_row=source(actor),source(helper)
        scope['sourcePins']=[row for row in scope['sourcePins'] if Path(row['path']).name not in
            ('actor_same_film_probe.py','gpu_process_priority.py')]+[actor_row,helper_row]
        selected=dict(schema='cat-owned-gpu-scheduling/1',priorityClass=0,helperSha256=helper_row['sha256'])
        for record in (scope,hold):record.update(gpuScheduling=deepcopy(selected),gpuEntryWait=deepcopy(P.IDLE_GPU_ENTRY_WAIT_POLICY))
        hold['workEnvelope']['allowedWorkers'][0]['sha256']=actor_row['sha256']
        P.ORIGINAL_DEPTH14.validate_hold(hold,scope,FAST.parents[1])
        self.assertEqual(P.selected_gpu_scheduling(hold,scope),selected)
        from work_envelope import WorkEnvelope,WorkEnvelopeError
        envelope=WorkEnvelope.from_hold(hold)
        self.assertTrue(envelope.validate_pilot(P.WORKER,actor_row['sha256'],budget=scope['limits']['innerJobBytes'],
            resident=P.ORIGINAL_DEPTH14.resident_bytes,timeout=300,blender_threads=2,cycles_allocation_log=True))
        self.assertEqual(baseline,(scope['selection'],scope['limits'],hold['qualificationScope'],hold['sameFilmScope']))
        stale=deepcopy(hold);stale['workEnvelope']['schema']='cat-adaptive-export-phase-work-envelope/1'
        with self.assertRaises(WorkEnvelopeError):WorkEnvelope.from_hold(stale)

    def test_actor_memory_selector_requires_explicit_tight_marker_and_exact_depth_arm(self):
        self.assertIsNone(P.memory_profile_for_actor({},depth_arm='original'))
        tight=P.ORIGINAL_DEPTH14_TIGHT3;_,_,hold=self.hold(tight)
        for arm in ('original','current'):
            self.assertIs(P.memory_profile_for_actor(hold,depth_arm=arm),tight)
        for arm in (None,'single','unknown'):
            with self.subTest(arm=arm),self.assertRaises(RuntimeError):P.memory_profile_for_actor(hold,depth_arm=arm)
        for owner in (None,{},dict(schema='cat-ordinary-resident-owner/1')):
            changed=deepcopy(hold);changed['ordinaryDiagnosticOwner']=owner
            with self.subTest(owner=owner),self.assertRaises(RuntimeError):
                P.memory_profile_for_actor(changed,depth_arm='original')
        changed=deepcopy(hold);changed['ordinaryMemoryPreset']={**tight.memory_preset,'extra':True}
        with self.assertRaises(RuntimeError):P.memory_profile_for_actor(changed,depth_arm='original')
        for key,value in (('outerJobBytes',float(3*2**30)),('startupPhysicalBytes',True),
                          ('innerJobBytes',6*2**30)):
            changed=deepcopy(hold);changed['ordinaryMemoryPreset']['limits'][key]=value
            with self.subTest(budget=key,value=value),self.assertRaises(RuntimeError):
                P.memory_profile_for_actor(changed,depth_arm='original')
        for key,value in (('keeper14',True),('residentWindow',{}),('rawFloatWitness',{})):
            with self.subTest(mixed=key),self.assertRaises(RuntimeError):
                P.memory_profile_for_actor({**hold,key:value},depth_arm='original')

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


    def single_profiles(self):
        names=('ORIGINAL_DEPTH14_ORIGINAL_ONLY','ORIGINAL_DEPTH14_CURRENT_ONLY')
        self.assertTrue(all(hasattr(P,name) for name in names),
            'SINGLE-ARM-01: both explicitly named closed standard diagnostic arms are required')
        return tuple(getattr(P,name) for name in names)

    def single_hold(self,profile):
        root,scope,hold=self.hold(profile)
        hold['originalDepth14Arm']=profile.arms[0]
        return root,scope,hold

    def test_fixed_single_arm_profiles_keep_two_films_and_all_standard_limits(self):
        for profile,arm,labels in zip(self.single_profiles(),('original','current'),(['O','O2'],['C','C2'])):
            with self.subTest(arm=arm):
                self.assertEqual(profile.name,'original-depth14-'+arm+'-only')
                self.assertIs(P.profile_for_cli('--ordinary-'+profile.name),profile)
                self.assertIs(P.profile_for_scope(dict(schema=profile.scope_schema,selection=profile.selection)),profile)
                self.assertEqual(profile.arms,(arm,))
                self.assertEqual(profile.selection,dict(workload='original-depth14',renderJobs=2,arms=[arm]))
                self.assertEqual(profile.limits,L.LIMITS)
                self.assertEqual(profile.resident_bytes,4*2**30)
                self.assertFalse(profile.tight_memory)
                self.assertEqual(profile.qualification,{**P.ORIGINAL_DEPTH14.qualification,
                    'schema':'cat-original-depth14-arm-control/1','renderJobs':2,'arm':arm})
                self.assertEqual(profile.films,{**P.ORIGINAL_DEPTH14.films,
                    'renderJobs':2,'labels':labels,'processArms':[arm]})
                self.assertEqual((profile.films['sharedWorkerSeconds'],profile.films['sharedWholeSeconds']),(300,360))
                self.assertFalse(profile.qualification['qualityCredit'])
                self.assertFalse(profile.qualification['fullPhase'])
        self.assertEqual(P.ORIGINAL_DEPTH14.arms,('original','current'))
        self.assertEqual(P.ORIGINAL_DEPTH14.selection,dict(workload='original-depth14',renderJobs=4,arms=['original','current']))
        self.assertEqual(P.ORIGINAL_DEPTH14.films['labels'],['O','O2','C','C2'])
        self.assertEqual(P.RESIDENT2.selection,L.SELECTION)

    def test_single_arm_selection_is_exact_and_detached(self):
        for profile in self.single_profiles():
            original=deepcopy(profile.selection)
            changed=profile.selection;changed['arms'].append('foreign')
            self.assertEqual(profile.selection,original)
            for key,value in (('renderJobs',4),('renderJobs',2.0),('arms',['original','current']),('arms',profile.arms[0])):
                scope=dict(schema=profile.scope_schema,selection=deepcopy(original))
                scope['selection'][key]=value
                with self.subTest(profile=profile.name,key=key,value=value),self.assertRaises(RuntimeError):
                    P.profile_for_scope(scope)
            with self.assertRaises(RuntimeError):P.profile_for_scope(dict(
                schema=P.ORIGINAL_DEPTH14.scope_schema,selection=original))

    def test_single_arm_hold_requires_its_explicit_marker_and_refuses_mixed_roles(self):
        for profile in self.single_profiles():
            root,scope,hold=self.single_hold(profile);profile.validate_hold(hold,scope,root)
            for value in (None,True,'single','current' if profile.arms[0]=='original' else 'original'):
                changed=deepcopy(hold);changed['originalDepth14Arm']=value
                with self.subTest(profile=profile.name,marker=value),self.assertRaises(RuntimeError):
                    profile.validate_hold(changed,scope,root)
            changed=deepcopy(hold);changed.pop('originalDepth14Arm')
            with self.assertRaises(RuntimeError):profile.validate_hold(changed,scope,root)
            for key,value in (('keeper14',True),('ordinaryResidentOwner',{}),('residentWindow',{}),
                    ('rawFloatOwner',{}),('ordinaryMemoryPreset',P.ORIGINAL_DEPTH14_TIGHT3.memory_preset)):
                changed=deepcopy(hold);changed[key]=value
                with self.subTest(profile=profile.name,key=key),self.assertRaises(RuntimeError):
                    profile.validate_hold(changed,scope,root)
        for profile in (P.KEEPER14,P.ORIGINAL_DEPTH14,P.ORIGINAL_DEPTH14_TIGHT3):
            root,scope,hold=self.hold(profile);profile.validate_hold(hold,scope,root)
            hold['originalDepth14Arm']='original'
            with self.subTest(profile=profile.name),self.assertRaises(RuntimeError):profile.validate_hold(hold,scope,root)

    def test_single_arm_idle_is_optional_exact_and_does_not_change_work_or_caps(self):
        for profile in self.single_profiles():
            root,scope,hold=self.single_hold(profile)
            self.assertIsNone(P.selected_gpu_scheduling(hold,scope))
            before=deepcopy((profile.selection,profile.films,profile.limits))
            selected=dict(schema='cat-owned-gpu-scheduling/1',priorityClass=0,helperSha256='a'*64)
            scope.update(gpuScheduling=deepcopy(selected),gpuEntryWait=deepcopy(P.IDLE_GPU_ENTRY_WAIT_POLICY),
                sourcePins=[dict(path='C:/exact/gpu_process_priority.py',sha256='a'*64,bytes=1)])
            hold.update(gpuScheduling=deepcopy(selected),gpuEntryWait=deepcopy(P.IDLE_GPU_ENTRY_WAIT_POLICY))
            profile.validate_hold(hold,scope,root)
            self.assertEqual(P.selected_gpu_scheduling(hold,scope),selected)
            self.assertEqual(before,(profile.selection,profile.films,profile.limits))
            for owner,key in (('hold','gpuEntryWait'),('scope','gpuScheduling')):
                left,right=deepcopy(hold),deepcopy(scope)
                {'hold':left,'scope':right}[owner].pop(key)
                with self.subTest(profile=profile.name,owner=owner,key=key),self.assertRaises(RuntimeError):
                    P.selected_gpu_scheduling(left,right)

    def test_single_arm_actor_selector_keeps_legacy_scope_and_requires_exact_new_marker(self):
        for arm in ('original','current'):
            self.assertIs(P.depth_profile_for_actor({},arm),P.ORIGINAL_DEPTH14)
        for profile in self.single_profiles():
            arm=profile.arms[0];root,scope,hold=self.single_hold(profile)
            self.assertIs(P.depth_profile_for_actor(hold,arm),profile)
            other='current' if arm=='original' else 'original'
            with self.assertRaises(RuntimeError):P.depth_profile_for_actor(hold,other)
            for mutate in (lambda x:x.update(originalDepth14Arm=True),
                    lambda x:x.update(originalDepth14Arm='foreign'),lambda x:x.pop('ordinaryDiagnosticOwner'),
                    lambda x:x['qualificationScope'].update(renderJobs=4),
                    lambda x:x['sameFilmScope'].update(labels=['O','O2','C','C2']),
                    lambda x:x.update(rawFloatOwner={}),lambda x:x.update(keeper14=True),
                    lambda x:x.update(ordinaryResidentOwner={}),
                    lambda x:x.update(ordinaryMemoryPreset=P.ORIGINAL_DEPTH14_TIGHT3.memory_preset)):
                changed=deepcopy(hold);mutate(changed)
                with self.subTest(profile=profile.name,changed=changed),self.assertRaises(RuntimeError):
                    P.depth_profile_for_actor(changed,arm)
        for arm in (None,'single','foreign'):
            with self.subTest(arm=arm),self.assertRaises(RuntimeError):P.depth_profile_for_actor({},arm)

    def test_single_arm_generic_paths_and_native_scratch_are_counted_once(self):
        for profile in self.single_profiles():
            arm=profile.arms[0];root=Path('C:/exact-repository')
            work=root/'_work/cataphract-fast-export-20261102';run=work/('fresh-'+arm)
            pilot=run/'actor_same_film_20261201T010101Z'
            paths=dict(out=pilot/'numeric',scratch=pilot/'scratch',python=Path(sys.executable).resolve())
            self.assertEqual(profile.arm_root(run,arm),run)
            self.assertEqual(profile.arm_paths(paths,arm),paths)
            self.assertEqual(profile.validate_paths(paths,run,root,work,paths['python'],fresh=True),paths)
            roots=profile.allocation_roots(run,paths,root)
            self.assertEqual(roots,(run,profile.native_scratch_parent(paths,root)))
            self.assertEqual(len(set(roots)),2)
            self.assertEqual(profile.worker_args(paths,'f'*40,arm)[-2:],('--depth-arm',arm))
            other='current' if arm=='original' else 'original'
            with self.assertRaises(RuntimeError):profile.arm_paths(paths,other)
            with self.assertRaises(RuntimeError):profile.worker_args(paths,'f'*40,other)
            with self.assertRaises(RuntimeError):profile.validate_paths(dict(paths,originalOut=paths['out']),
                run,root,work,paths['python'],fresh=True)



class Sequence(unittest.TestCase):
    def run_sequence(self,*,fail_first=False,exhaust=False,profile=None,oom=False):
        temporary=tempfile.TemporaryDirectory(prefix='ordinary-sequence-');self.addCleanup(temporary.cleanup)
        root=Path(temporary.name).resolve();run=root/'run';clock=NS(now=100.)
        owner=object.__new__(O.OrdinaryResidentOwner);owner.profile=profile or P.ORIGINAL_DEPTH14
        owner.run=run;owner.scope_pin={'fixture':'scope'}
        owner.scope=dict(sourceRef='f'*40,executables=[])
        owner.paths={}
        if len(owner.profile.arms)==1:
            pilot=owner.profile.arm_root(run,owner.profile.arms[0])/'actor_same_film_20261201T010101Z'
            owner.paths.update(out=pilot/'numeric',scratch=pilot/'scratch')
        else:
            for arm,stamp in (('original','20261201T010101Z'),('current','20261201T010102Z')):
                pilot=owner.profile.arm_root(run,arm)/('actor_same_film_'+stamp)
                owner.paths[arm+'Out']=pilot/'numeric';owner.paths[arm+'Scratch']=pilot/'scratch'
        owner.paths['python']=Path(sys.executable)
        events=[];owner.source_check=lambda:events.append('source');owner.allocation=lambda:0
        limits=owner.profile.limits
        job=NS(record=dict(closeAttempted=False),usage=lambda:dict(capBytes=limits['outerJobBytes'],processCapBytes=limits['outerProcessBytes'],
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
            if oom:raise MemoryError('controlled tight3 memory cap failure')
            if fail_first:raise RuntimeError('first arm refusal')
            target=owner.profile.arm_paths(owner.paths,name)['out'].parent
            target.mkdir(parents=True);(target/'SUPERVISION.json').write_text('{}')
            if getattr(owner.profile,'split_arm',None)is not None:
                numeric=target/'numeric';numeric.mkdir()
                (numeric/'ACTOR_SAME_FILM.json').write_text('{"fixture":true}')
            clock.now+=301 if exhaust else 20
            return dict(exactTerminalFixture=True)
        owner._run_arm=arm
        def create_job(api,selected):
            events.append(('job-limits',selected.job_bytes,selected.process_bytes,selected.cpu_count))
            return job
        with patch.object(O.time,'perf_counter',side_effect=lambda:clock.now),patch.object(O.native,'Native',return_value=api),\
             patch.object(O.native,'OwnedRunJob',side_effect=create_job),patch.object(O,'host',return_value={}),\
             patch.object(O,'fresh_gpu',return_value=dict(freeMiB=8192)),patch.object(O.shutil,'disk_usage',return_value=NS(free=1000*2**30)),\
             patch.object(O.safety,'OwnedJobCancellation',Cancellation),patch.object(O.safety,'ProgressWatchdog',Watchdog),\
             patch.object(O,'RetainedOuterMembers',Members):
            if fail_first or exhaust or oom:
                with self.assertRaises(MemoryError if oom else RuntimeError):owner.run_once()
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
        self.assertTrue(all('actor'not in row for row in result['arms']))
        self.assertFalse(result['qualityVerified']);self.assertFalse(result['full45MinuteQualified'])

    def test_first_arm_failure_closes_original_job_and_prevents_second_arm(self):
        events,result=self.run_sequence(fail_first=True)
        self.assertFalse(result['passed']);self.assertIn('job-close',events)
        self.assertEqual([e[1] for e in events if type(e)is tuple and e[0]=='arm'],['original'])
        self.assertLess(events.index('job-close'),events.index('cancel-wait'))

    def test_tight3_actual_sequence_uses_selected_caps_and_original_aggregate_deadlines(self):
        events,result=self.run_sequence(profile=P.ORIGINAL_DEPTH14_TIGHT3)
        self.assertTrue(result['passed'])
        self.assertEqual([e for e in events if type(e)is tuple and e[0]=='job-limits'],
                         [('job-limits',3*2**30,11*2**28,2)])
        self.assertEqual([e for e in events if type(e)is tuple and e[0]=='arm'],
                         [('arm','original',400.),('arm','current',400.)])
        self.assertEqual([e for e in events if type(e)is tuple and e[0]=='whole-deadline'],
                         [('whole-deadline',460.)])
        self.assertEqual(result['limits'],P.ORIGINAL_DEPTH14_TIGHT3.limits)
        self.assertFalse(result['qualityVerified']);self.assertFalse(result['full45MinuteQualified'])

    def test_tight3_memory_failure_closes_original_job_with_no_second_arm_or_retry(self):
        events,result=self.run_sequence(profile=P.ORIGINAL_DEPTH14_TIGHT3,oom=True)
        self.assertFalse(result['passed'])
        self.assertIn('controlled tight3 memory cap failure',result['failure'])
        self.assertEqual([e for e in events if type(e)is tuple and e[0]=='job-limits'],
                         [('job-limits',3*2**30,11*2**28,2)])
        self.assertEqual([e[1] for e in events if type(e)is tuple and e[0]=='arm'],['original'])
        self.assertEqual(events.count('job-close'),1)
        self.assertLess(events.index('job-close'),events.index('cancel-wait'))
        self.assertTrue(result['outerJobCloseCompleted'])
        self.assertTrue(result['cancelledRetainedRoster']['complete'])
        self.assertFalse(result.get('qualityVerified',False))
        self.assertFalse(result.get('full45MinuteQualified',False))

    def test_tight3_aggregate_exhaustion_cannot_refresh_budget_for_second_arm(self):
        events,result=self.run_sequence(profile=P.ORIGINAL_DEPTH14_TIGHT3,exhaust=True)
        self.assertFalse(result['passed'])
        self.assertEqual([e[1] for e in events if type(e)is tuple and e[0]=='arm'],['original'])
        self.assertIn('Aggregate diagnostic worker budget',result['failure'])
        self.assertEqual(events.count('job-close'),1)

    def test_aggregate_deadline_exhaustion_never_starts_second_arm(self):
        events,result=self.run_sequence(exhaust=True)
        self.assertFalse(result['passed'])
        self.assertEqual([e[1] for e in events if type(e)is tuple and e[0]=='arm'],['original'])
        self.assertIn('Aggregate diagnostic worker budget',result['failure'])

    def test_actual_supervisor_deadline_uses_original_absolute_budget_only_for_diagnostic(self):
        tree=ast.parse((FAST/'supervise.py').read_bytes())
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='PilotSupervisor')
        method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='run_pilot')
        start=next(i for i,n in enumerate(method.body) if isinstance(n,ast.Assign)
                   and any(isinstance(t,ast.Name) and t.id=='began' for t in n.targets))
        stop=next(i for i in range(start,len(method.body)) if isinstance(method.body[i],ast.Try))
        code=compile(ast.fix_missing_locations(ast.Module(body=method.body[start:stop],type_ignores=[])),
                     str(FAST/'supervise.py'),'exec')
        for profile,now,expected in ((P.RESIDENT2,100.,400.),(P.KEEPER14,120.,400.),
                                     (P.ORIGINAL_DEPTH14,390.,400.),(P.ORIGINAL_DEPTH14_TIGHT3,390.,400.),
                                     (P.ORIGINAL_DEPTH14_ORIGINAL_ONLY,390.,400.),(P.ORIGINAL_DEPTH14_CURRENT_ONLY,390.,400.)):
            pilot=NS(clock=lambda:now,timeout=300,ordinary_guardian=NS(profile=profile,worker_deadline=400.))
            scope=dict(self=pilot,record={});exec(code,scope)
            self.assertEqual(pilot.deadline,expected)
            self.assertEqual('ordinaryAggregateWorkerDeadline' in scope['record'],profile.diagnostic)


    def test_single_arm_uses_one_original_job_standard_caps_and_original_absolute_deadlines(self):
        for profile in (P.ORIGINAL_DEPTH14_ORIGINAL_ONLY,P.ORIGINAL_DEPTH14_CURRENT_ONLY):
            with self.subTest(profile=profile.name):
                events,result=self.run_sequence(profile=profile)
                self.assertTrue(result['passed'])
                self.assertEqual([event for event in events if type(event)is tuple and event[0]=='arm'],
                    [('arm',profile.arms[0],400.)])
                self.assertEqual([event for event in events if type(event)is tuple and event[0]=='whole-deadline'],
                    [('whole-deadline',460.)])
                self.assertEqual([event for event in events if type(event)is tuple and event[0]=='job-limits'],
                    [('job-limits',15*2**29,6*2**30,2)])
                self.assertEqual([row['arm'] for row in result['arms']],list(profile.arms))
                actor=result['arms'][0]['actor'];actual=Path(actor['path'])
                self.assertEqual(actual.name,'ACTOR_SAME_FILM.json')
                self.assertEqual(actual.parent.name,'numeric')
                self.assertEqual(actual.read_bytes(),b'{"fixture":true}')
                self.assertEqual(actor['bytes'],len(actual.read_bytes()))
                self.assertEqual(actor['sha256'],hashlib.sha256(actual.read_bytes()).hexdigest())
                self.assertEqual(result['limits'],L.LIMITS)
                self.assertEqual(events.count('new-members'),1)
                self.assertEqual(events.count('members-close'),1)
                self.assertEqual(events.count('job-close'),1)
                self.assertFalse(result['qualityVerified']);self.assertFalse(result['full45MinuteQualified'])

    def test_single_arm_failure_closes_original_job_without_another_arm_or_retry(self):
        for profile in (P.ORIGINAL_DEPTH14_ORIGINAL_ONLY,P.ORIGINAL_DEPTH14_CURRENT_ONLY):
            with self.subTest(profile=profile.name):
                events,result=self.run_sequence(profile=profile,fail_first=True)
                self.assertFalse(result['passed'])
                self.assertEqual([event[1] for event in events if type(event)is tuple and event[0]=='arm'],list(profile.arms))
                self.assertEqual(events.count('job-close'),1)
                self.assertLess(events.index('job-close'),events.index('cancel-wait'))
                self.assertTrue(result['outerJobCloseCompleted'])
                self.assertTrue(result['cancelledRetainedRoster']['complete'])



class SupervisorRole(unittest.TestCase):
    def authority(self,profile=None,arm='single',*,contexts=30):
        tree=ast.parse((FAST/'supervise.py').read_bytes())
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
        pilot=NS(worker=root/P.WORKER,budget=6*2**30 if profile is None else profile.limits['innerJobBytes'],
            resident=(3 if contexts==8 else 4)*2**30 if profile is None else profile.resident_bytes,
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
        code=compile(ast.fix_missing_locations(ast.Module(body=[method],type_ignores=[])),str(FAST/'supervise.py'),'exec')
        exec(code,scope)
        return scope['_validate_adaptive_authority'],pilot,hold,authority

    def test_actual_legacy_same_film_contract_remains_accepted(self):
        for contexts in (8,30):
            check,pilot,hold,authority=self.authority(contexts=contexts)
            check(pilot,hold,authority,'f'*64)
            self.assertTrue(pilot._adaptive_same_film);self.assertIsNone(pilot._raw_initial_request)

    def test_actual_named_roles_accept_only_their_exact_arm_argv(self):
        for profile,arm in ((P.KEEPER14,'single'),(P.ORIGINAL_DEPTH14,'original'),(P.ORIGINAL_DEPTH14,'current'),
                            (P.ORIGINAL_DEPTH14_TIGHT3,'original'),(P.ORIGINAL_DEPTH14_TIGHT3,'current')):
            check,pilot,hold,authority=self.authority(profile,arm)
            check(pilot,hold,authority,'f'*64)
            self.assertTrue(pilot._adaptive_same_film);self.assertIsNone(pilot._raw_initial_request)
            pilot.args=pilot.args+('--raw-float-witness-spec','foreign')
            with self.assertRaises(ValueError):check(pilot,hold,authority,'f'*64)

    def test_actual_named_hold_without_retained_lease_refuses(self):
        check,pilot,hold,authority=self.authority(P.KEEPER14)
        pilot.ordinary_guardian=None
        with self.assertRaisesRegex(ValueError,'retained parent lease'):check(pilot,hold,authority,'f'*64)

    def test_actual_tight_supervisor_refuses_standard_or_arbitrary_caps_and_resident_estimates(self):
        for budget,resident in ((6*2**30,7*2**29),(11*2**28,4*2**30),
                                (3*2**30,7*2**29),(11*2**28,3*2**30)):
            check,pilot,hold,authority=self.authority(P.ORIGINAL_DEPTH14_TIGHT3,'original')
            pilot.budget=budget;pilot.resident=resident
            with self.subTest(budget=budget,resident=resident),self.assertRaises(ValueError):
                check(pilot,hold,authority,'f'*64)


    def test_single_arm_supervisor_requires_exact_role_marker_and_current_argv(self):
        for profile in (P.ORIGINAL_DEPTH14_ORIGINAL_ONLY,P.ORIGINAL_DEPTH14_CURRENT_ONLY):
            arm=profile.arms[0]
            check,pilot,hold,authority=self.authority(profile,arm)
            hold['originalDepth14Arm']=arm
            check(pilot,hold,authority,'f'*64)
            self.assertTrue(pilot._adaptive_same_film);self.assertIsNone(pilot._raw_initial_request)
            pilot.args=pilot.args[:-1]+('current' if arm=='original' else 'original',)
            with self.subTest(profile=profile.name,defect='argv'),self.assertRaises((ValueError,RuntimeError)):
                check(pilot,hold,authority,'f'*64)
            check,pilot,hold,authority=self.authority(profile,arm)
            with self.subTest(profile=profile.name,defect='missing-marker'),self.assertRaises((ValueError,RuntimeError)):
                check(pilot,hold,authority,'f'*64)



if __name__=='__main__':unittest.main(argv=[sys.argv[0]]+REST)
