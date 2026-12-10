"""Actual ordinary lease methods with explicit Win32/envelope/peer doubles.

No Native constructor, subprocess, GPU reader, renderer or Job is used. Pins,
descriptors, requests and acknowledgements use real bounded temporary files.
The canonical Supervisor class is used solely as bind_pilot's exact nominal
type, allocated without its constructor; supervisor integration has its own
source-executing fixture. This suite cannot qualify native identity/membership,
the genuine WorkEnvelope parser, immutable Git closure or graphics quality.
"""
import argparse
from copy import deepcopy
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

PARSER = argparse.ArgumentParser()
PARSER.add_argument('--postimages', required=True, type=Path)
PARSER.add_argument('--canonical-fast', required=True, type=Path)
ARGS, REST = PARSER.parse_known_args()
FAST = ARGS.canonical_fast.resolve()
POST = ARGS.postimages.resolve()
sys.path.insert(0,str(FAST))
# Explicitly load the new pure dependency without changing canonical module
# imports: the real Supervisor's relative-identity assertions remain intact.
_profile_spec=importlib.util.spec_from_file_location('ordinary_profiles',ARGS.postimages.resolve()/'ordinary_profiles.py')
_profile_module=importlib.util.module_from_spec(_profile_spec);sys.modules[_profile_spec.name]=_profile_module
_profile_spec.loader.exec_module(_profile_module)
spec = importlib.util.spec_from_file_location('ordinary_resident_lease', POST/'ordinary_resident_lease.py')
LEASE = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = LEASE
spec.loader.exec_module(LEASE)
import supervise
from action_pilot import FiniteBankCapability, ResidentWindow
import raw_float_mode

GIB = 2**30
INNER = dict(limitBytes=6*GIB, flags=0x2230, affinity=0x5000, priorityClass=0x4000)
OUTER = dict(capBytes=15*GIB//2, processCapBytes=6*GIB, flags=0x2330, affinity=0x5000, priority=0x4000)
REAL_PUBLISH = LEASE.publish


class Clock:
    def __init__(self): self.now = 100.
    def perf_counter(self): return self.now
    def sleep(self, seconds): self.now += seconds


class WindowsBoundary:
    """Values returned by process APIs, not an alternate lease implementation."""
    def __init__(self, renderer_path):
        self.api = NS(GetCurrentProcess=lambda:1)
        self.ids = {1:dict(pid=os.getpid(),creationFileTime=111),
                    2:dict(pid=os.getppid(),creationFileTime=222),
                    3:dict(pid=424242,creationFileTime=333)}
        self.images = {1:str(Path(sys.executable).resolve()),2:str(Path(sys.executable).resolve()),3:str(renderer_path)}
        self.members = {(1,None):True,(3,99):True}
        self.proof_closed = False; self.parent_exit = None
    def identity(self, handle): return deepcopy(self.ids[handle])
    def process_image(self, handle):
        return dict(identity=self.identity(handle),path=self.images[handle],queryFlags=0,
                    reportedCharacters=len(self.images[handle]))
    def member(self, handle, job): return self.members.get((handle,job),False)
    def open_proof(self, identity):
        if identity != self.ids[2]: raise RuntimeError('controlled process creation mismatch')
        def close(): self.proof_closed = True
        return NS(handle=2,poll=lambda:self.parent_exit,close=close)
    def replace_owned_snapshot(self, pending, target):
        # Deliberate filesystem boundary: native ReplaceFileW itself is qualified
        # separately. The lease's real pending/pin/publication code still runs.
        Path(pending).replace(target)


class LeaseTests(unittest.TestCase):
    def test_resident3_requires_its_own_scope_hold_and_exact_capability(self):
        previous = self.pilot()
        profile = sys.modules['ordinary_profiles'].profile_for_cli('--ordinary-resident3')
        self.assertEqual(profile.limits, LEASE.LIMITS)
        self.assertFalse(profile.diagnostic)
        self.assertEqual(profile.selection, dict(LEASE.SELECTION, maxPhases=3))
        self.scope.update(schema=profile.scope_schema, selection=profile.selection)
        with self.assertRaisesRegex(RuntimeError, 'alternate action policy'):
            LEASE.checked_scope(self.scope, self.safety)
        self.hold['residentWindow']['maxPhases'] = 3
        self.descriptor['selection'] = profile.selection
        self.scope_path.write_text(json.dumps(self.scope), encoding='utf-8')
        self.descriptor['scope'] = LEASE.pin(self.scope_path)
        self.rewrite_descriptor()
        lease = self.lease()
        with self.assertRaisesRegex(RuntimeError, 'resident pilot'):
            lease.bind_pilot(previous)
        for field in ('copy_manifest', 'closed_checkpoint_proof'):
            candidate = self.pilot()
            setattr(candidate.bank_capability, field, self.root/'stale.json')
            with self.subTest(field=field), self.assertRaisesRegex(RuntimeError, 'resident pilot'):
                lease.bind_pilot(candidate)
        current = self.pilot()
        lease.bind_pilot(current)
        self.assertEqual(current.bank_capability.maximum, 3)
        self.assertEqual(current.bank_capability.resident_window.record, self.hold['residentWindow'])
        self.assertIsNone(current.bank_capability.closed_checkpoint_proof)
        self.assertIsNone(current.bank_capability.copy_manifest)

    def test_resident3_rejects_untyped_window_and_extra_diagnostic_role(self):
        profile = sys.modules['ordinary_profiles'].profile_for_cli('--ordinary-resident3')
        self.scope.update(schema=profile.scope_schema, selection=profile.selection)
        for window in (dict(action='lance_walk', maxPhases=3.0), dict(action='mace_walk', maxPhases=3),
                       dict(action='lance_walk', maxPhases=4)):
            self.hold['residentWindow'] = window
            with self.subTest(window=window), self.assertRaisesRegex(RuntimeError, 'alternate action policy'):
                LEASE.checked_scope(self.scope, self.safety)
        self.hold['residentWindow'] = dict(action='lance_walk', maxPhases=3)
        for marker in ('ordinaryDiagnosticOwner','phase1Team','phase2Coverage'):
            with self.subTest(marker=marker), patch.dict(self.hold,{marker:{}}):
                with self.assertRaisesRegex(RuntimeError, 'alternate action policy'):
                    LEASE.checked_scope(self.scope, self.safety)

    def test_default_resident_scope_cannot_inherit_tight_memory_hold_marker(self):
        self.hold['ordinaryMemoryPreset']=sys.modules['ordinary_profiles'].ORIGINAL_DEPTH14_TIGHT3.memory_preset
        with self.assertRaises(RuntimeError):LEASE.checked_scope(self.scope,self.safety)

    def test_tight3_real_nominal_pilot_binding_requires_selected_inner_and_resident_budget(self):
        # Scope authentication and native construction are separate boundaries;
        # this executes bind_pilot on its actual nominal Supervisor type only.
        profile=sys.modules['ordinary_profiles'].ORIGINAL_DEPTH14_TIGHT3
        paths=dict(python=Path(sys.executable).resolve())
        for arm in profile.arms:
            leaf=self.root/arm/'actor_same_film_20261201T010101Z'
            paths[arm+'Out']=leaf/'numeric';paths[arm+'Scratch']=leaf/'scratch'
        for arm in profile.arms:
            for change in (None,'budget','resident','bank','argv'):
                lease=object.__new__(LEASE.OrdinaryResidentLease)
                lease.profile=profile;lease.arm=arm;lease._pilot=None;lease.check=lambda:None
                lease.scope=dict(sourceRef='f'*40,paths=paths,
                    owner=dict(supervisor=LEASE.pin(Path(supervise.__file__))))
                selected=profile.arm_paths(paths,arm)
                pilot=object.__new__(supervise.PilotSupervisor)
                values=dict(bank_capability=None,raw_guardian=None,raw_a0_authority=None,
                    _raw_initial_request=None,adaptive_memory=True,budget=11*GIB//4,
                    resident=7*GIB//2,timeout=300,blender_threads=2,cycles_allocation_log=True,
                    run=selected['out'].parent,worker=FAST/Path(profile.worker).name,
                    args=profile.worker_args(selected,'f'*40,arm))
                if change=='budget':values['budget']=6*GIB
                if change=='resident':values['resident']=4*GIB
                if change=='bank':values['bank_capability']=object()
                if change=='argv':values['args']+=('--keeper14',)
                for key,value in values.items():setattr(pilot,key,value)
                if change is None:
                    lease.bind_pilot(pilot);self.assertIs(lease._pilot,pilot)
                else:
                    with self.subTest(arm=arm,change=change),self.assertRaises(RuntimeError):lease.bind_pilot(pilot)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ordinary-lease-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve(); (self.root/'run').mkdir()
        self.renderer = self.root/'renderer.exe'; self.renderer.write_bytes(b'explicit fake image identity\n')
        self.entry = self.root/'entry.py'; self.entry.write_text('# source pin boundary\n')
        self.clock = Clock(); self.api = WindowsBoundary(self.renderer)
        self.scope = dict(schema='cat-ordinary-resident2-scope/1',sourceRef='f'*40,
            selection=deepcopy(LEASE.SELECTION),limits=deepcopy(LEASE.LIMITS),
            owner=dict(schema='cat-ordinary-resident-owner/1',entry=LEASE.pin(self.entry),
                lease=LEASE.pin(POST/'ordinary_resident_lease.py'),supervisor=LEASE.pin(Path(supervise.__file__)),
                native=LEASE.pin(Path(LEASE.native.__file__)),sharedHelpers=LEASE.pin(FAST/'raw_float_a0_entry.py')),
            paths={k:str(v) for k,v in dict(bank=self.root/'bank',out=self.root/'run/worker',scratch=self.root/'scratch',
                cache=self.root/'cache',dll=self.root/'dll',build_manifest=self.root/'manifest',python=Path(sys.executable).resolve()).items()},
            sourcePins=[LEASE.pin(FAST/name) for name in ('action_export.py','adaptive_memory.py','pressure_gate.py','raw_float_mode.py')],
            executables=[LEASE.pin(Path(sys.executable)),LEASE.pin(self.renderer)],
            committedSourcePaths=['runtime/cataphract-fast-export-20261102/action_export.py'])
        by_name = {Path(row['path']).name:row for row in self.scope['sourcePins']}
        self.scope['sourcePins'].append(LEASE.pin(sys.modules['ordinary_profiles'].__file__))
        self.hold = dict(authoritySource='f'*40,runtimeSourceRef='f'*40,actorSourceRef='f'*40,
            originalFacingGroups=True,actionReadback=True,residentWindow=dict(action='lance_walk',maxPhases=2),
            cyclesConcurrentStatesFactor='0.25',ordinaryResidentOwner=deepcopy(self.scope['owner']),
            adaptiveMemory=dict(enabled=True,policySha256=by_name['adaptive_memory.py']['sha256'],
                                pressureGateSha256=by_name['pressure_gate.py']['sha256']))
        self.envelope_calls = []
        def validate(worker, digest, **kwargs):
            self.assertEqual(worker,'runtime/cataphract-fast-export-20261102/action_export.py')
            self.assertEqual(digest,by_name['action_export.py']['sha256'])
            self.assertEqual(kwargs,dict(budget=6*GIB,resident=4*GIB,timeout=300,blender_threads=2,
                                        cycles_allocation_log=True,worker_runtime='blender'))
            self.envelope_calls.append((worker,digest))
        self.safety = NS(require_released_hold=lambda:self.hold,
                         load_work_envelope=lambda hold:NS(validate_pilot=validate))
        self.scope_path = self.root/'SCOPE.json'; REAL_PUBLISH(self.scope_path,self.scope)
        self.descriptor = dict(schema='cat-ordinary-resident-parent/1',nonce='a'*32,sourceRef='f'*40,
            selection=deepcopy(LEASE.SELECTION),limits=deepcopy(LEASE.LIMITS),parent=self.api.identity(2),
            controller=self.api.identity(1),parentImage=self.api.process_image(2),controllerImage=self.api.process_image(1),
            scope=LEASE.pin(self.scope_path))
        self.descriptor_path = self.root/'OWNER.json'; REAL_PUBLISH(self.descriptor_path,self.descriptor)
        self.source_checks = 0; self.pre_ack_change = self.final_ack_change = None
        self.send_pre_ack = self.send_final_ack = True
        self.addCleanup(patch.stopall)
        patch.object(LEASE.native,'Native',return_value=self.api).start()
        patch.object(LEASE,'time',self.clock).start()
        patch.object(LEASE,'publish',side_effect=self.peer_publish).start()

    def source_check(self):
        self.source_checks += 1
        self.assertEqual(LEASE.parsed(LEASE.pinned(LEASE.pin(self.scope_path))),self.scope)

    def peer_publish(self,path,value):
        REAL_PUBLISH(path,value)
        if Path(path).name == 'INNER_READY.json' and self.send_pre_ack:
            ack = dict(schema=LEASE.profile_for_scope(self.scope).protocol('admitted'),nonce=value['nonce'],ready=LEASE.pin(path),
                renderer=value['renderer'],controller=value['controller'],parent=self.descriptor['parent'],
                outerJob=deepcopy(OUTER),fullMembershipRetained=True)
            if 'gpuScheduling' in value:ack['gpuScheduling']=deepcopy(value['gpuScheduling'])
            if self.pre_ack_change: self.pre_ack_change(ack)
            REAL_PUBLISH(self.root/'OUTER_ADMITTED.json',ack)
        if Path(path).name == 'START_REQUEST.json' and self.send_final_ack:
            ack = dict(schema=LEASE.profile_for_scope(self.scope).protocol('start-admitted'),nonce=value['nonce'],request=LEASE.pin(path),
                parent=self.descriptor['parent'],controller=value['controller'],renderer=value['renderer'],
                measuredAt=self.clock.now,gpu=dict(freeMiB=8192),host=dict(availablePhysical=9*GIB,
                    processAvailableCommit=47*GIB//4,systemAvailableCommit=47*GIB//4),outerJob=deepcopy(OUTER))
            if 'gpuScheduling' in value:ack['gpuScheduling']=deepcopy(value['gpuScheduling'])
            if self.final_ack_change: self.final_ack_change(ack)
            REAL_PUBLISH(self.root/'START_ADMITTED.json',ack)

    def lease(self):
        result = LEASE.OrdinaryResidentLease(self.descriptor_path,scope=self.scope,safety=self.safety,source_check=self.source_check)
        self.addCleanup(result.close)
        return result

    def pilot(self):
        if self.scope['schema']==sys.modules['ordinary_profiles'].ORIGINAL_DEPTH14.scope_schema:
            profile=sys.modules['ordinary_profiles'].ORIGINAL_DEPTH14
            paths=profile.arm_paths(self.scope['paths'],'original');p=object.__new__(supervise.PilotSupervisor)
            for key,value in dict(bank_capability=None,raw_guardian=None,raw_a0_authority=None,_raw_initial_request=None,
                    adaptive_memory=True,budget=6*GIB,resident=4*GIB,timeout=300,blender_threads=2,cycles_allocation_log=True,
                    run=paths['out'].parent,worker=FAST/Path(profile.worker).name,
                    args=list(profile.worker_args(paths,'f'*40,'original')),ordinary_guardian=None,_adaptive_started=False,
                    watchdog=NS(check=lambda:None,heartbeat=lambda:None),ordinary_gpu_scheduling_proof=self.idle_bundle).items():setattr(p,key,value)
            return p
        paths = {k:Path(v) for k,v in self.scope['paths'].items()}
        selection = self.scope['selection']
        window = ResidentWindow(selection['action'], selection['maxPhases'])
        cap = FiniteBankCapability(paths['out'].parent,**paths,source_ref='f'*40,action=window.action,max_phases=window.max_phases,
            resident_window=window,action_readback=True,cooperative_memory=True,original_facing_groups=True)
        p = object.__new__(supervise.PilotSupervisor)
        for key,value in dict(bank_capability=cap,raw_guardian=None,raw_a0_authority=None,_raw_initial_request=None,
                adaptive_memory=True,budget=6*GIB,resident=4*GIB,timeout=300,blender_threads=2,cycles_allocation_log=True,
                run=cap.run,worker=FAST/'action_export.py',args=list(cap.args),ordinary_guardian=None,_adaptive_started=False,
                watchdog=NS(check=lambda:None,heartbeat=lambda:None)).items(): setattr(p,key,value)
        return p

    def bound(self):
        lease = self.lease(); pilot = self.pilot(); pilot.ordinary_guardian = lease; lease.bind_pilot(pilot)
        return lease,pilot

    def ready(self):
        lease,pilot = self.bound()
        lease.before_start(NS(pid=424242,_handle=3),NS(handle=99,usage=lambda:deepcopy(INNER)))
        return lease,pilot

    def rewrite_descriptor(self):
        self.descriptor_path.write_text(json.dumps(self.descriptor),encoding='utf-8')

    def select_idle(self):
        profile=sys.modules['ordinary_profiles'].ORIGINAL_DEPTH14
        gpu_path=(POST if (POST/'gpu_process_priority.py').is_file() else FAST)/'gpu_process_priority.py'
        selected=dict(schema='cat-owned-gpu-scheduling/1',priorityClass=0,helperSha256=LEASE.pin(gpu_path)['sha256'])
        self.scope.update(schema=profile.scope_schema,selection=profile.selection,
            gpuScheduling=selected,gpuEntryWait=deepcopy(sys.modules['ordinary_profiles'].IDLE_GPU_ENTRY_WAIT_POLICY))
        self.scope['owner'].update(schema=profile.owner_schema,profile=LEASE.pin(sys.modules['ordinary_profiles'].__file__))
        self.scope['sourcePins']=[row for row in self.scope['sourcePins'] if Path(row['path']).name!='action_export.py']
        self.scope['sourcePins']+=[LEASE.pin(FAST/'actor_same_film_probe.py'),LEASE.pin(gpu_path)]
        self.scope['paths']={'python':str(Path(sys.executable).resolve())}
        for arm in profile.arms:
            self.scope['paths'][arm+'Out']=str(self.root/arm/'numeric')
            self.scope['paths'][arm+'Scratch']=str(self.root/arm/'scratch')
        for key in ('originalFacingGroups','actionReadback','residentWindow','ordinaryResidentOwner'):self.hold.pop(key)
        self.hold.update(ordinaryDiagnosticOwner=deepcopy(self.scope['owner']),originalDepth14=True,
            qualificationScope=profile.qualification,sameFilmScope=profile.films,
            originalDepth14Reference=dict(path=str(Path(LEASE.__file__).resolve().parents[2]/sys.modules['ordinary_profiles'].REFERENCE_RELATIVE),
                bytes=sys.modules['ordinary_profiles'].REFERENCE_BYTES,sha256=sys.modules['ordinary_profiles'].REFERENCE_SHA),
            gpuScheduling=deepcopy(selected),gpuEntryWait=deepcopy(self.scope['gpuEntryWait']))
        self.safety.load_work_envelope=lambda hold:NS(validate_pilot=lambda worker,digest,**kw:self.envelope_calls.append((worker,digest)))
        self.scope_path.write_text(json.dumps(self.scope),encoding='utf8')
        self.descriptor.update(schema=profile.protocol('parent'),selection=profile.selection,
            scope=LEASE.pin(self.scope_path),arm='original',workerDeadline=self.clock.now+300)
        self.rewrite_descriptor()

    def idle_bundle(self):
        return dict(selection=deepcopy(self.hold['gpuScheduling']),proof=dict(schema='cat-owned-process-gpu-priority/1',
            pid=424242,identity=dict(pid=424242,creation_filetime=333,live=True),priority_class=0,
            scope=LEASE.pin(self.scope_path),measuredAt=self.clock.now))

    def test_real_idle_scope_and_prestart_chain_keep_same_renderer_and_cpu_limits(self):
        self.select_idle();self.assertIs(LEASE.checked_scope(self.scope,self.safety),self.hold)
        lease,pilot=self.ready();lease.completed_prestart_validation();lease.authorize_start()
        self.assertEqual(lease.gpu_scheduling_selection(),self.hold['gpuScheduling'])
        self.assertEqual(LEASE.parsed(LEASE.read_regular(self.root/'INNER_READY.json',16384))['gpuScheduling']['proof']['identity'],
            dict(pid=424242,creation_filetime=333,live=True))
        self.assertEqual(LEASE.parsed(LEASE.read_regular(self.root/'START_REQUEST.json',4096))['gpuScheduling']['selection']['priorityClass'],0)
        self.assertEqual(INNER['priorityClass'],0x4000)

    def test_idle_parent_wrong_stale_or_missing_gpu_proof_refuses_before_start(self):
        for mutation in (lambda ack:ack.pop('gpuScheduling'),
                         lambda ack:ack['gpuScheduling']['proof']['identity'].update(creation_filetime=334),
                         lambda ack:ack['gpuScheduling']['proof'].update(priority_class=1),
                         lambda ack:ack['gpuScheduling']['proof'].update(measuredAt=90)):
            with self.subTest(mutation=mutation):
                # Each final admission is one-shot; remove only fixture-owned files.
                for name in ('INNER_READY.json','OUTER_ADMITTED.json','INNER_PULSE.json','START_REQUEST.json','START_ADMITTED.json'):
                    (self.root/name).unlink(missing_ok=True)
                if 'gpuScheduling' not in self.scope:self.select_idle()
                self.final_ack_change=mutation
                lease,pilot=self.ready();lease.completed_prestart_validation()
                with self.assertRaises(RuntimeError):lease.authorize_start()
                self.assertFalse((pilot.run/'START').exists())

    def test_exact_scope_uses_real_pins_and_envelope_contract(self):
        self.assertIs(LEASE.checked_scope(self.scope,self.safety),self.hold)
        self.assertEqual(len(self.envelope_calls),1)

    def test_scope_unknown_role_policy_and_source_pins_refuse(self):
        for change in ('unknown','window','policy','raw','source'):
            with self.subTest(change=change):
                scope,hold = deepcopy(self.scope),deepcopy(self.hold)
                if change == 'unknown': scope['alternateRole'] = True
                if change == 'window': scope['selection']['maxPhases'] = 1
                if change == 'policy': hold['adaptiveMemory']['policySha256'] = '0'*64
                if change == 'raw': hold['rawFloatWitness'] = {}
                if change == 'source': scope['sourcePins'][-1]['sha256'] = '0'*64
                with patch.object(self.safety,'require_released_hold',return_value=hold), self.assertRaises(RuntimeError):
                    LEASE.checked_scope(scope,self.safety)

    def test_real_process_image_binds_creation_and_executable(self):
        self.assertEqual(LEASE.process_image(self.api,1,sys.executable),self.api.process_image(1))
        with self.assertRaises(RuntimeError): LEASE.process_image(self.api,1,self.renderer)
        original = self.api.process_image
        def stale(handle):
            row=original(handle); row['identity']['creationFileTime'] += 1; return row
        with patch.object(self.api,'process_image',side_effect=stale), self.assertRaises(RuntimeError):
            LEASE.process_image(self.api,1,sys.executable)

    def test_constructor_exact_parent_controller_and_scope_bind(self):
        lease = self.lease()
        self.assertEqual(lease.identity,self.api.identity(1)); self.assertGreater(self.source_checks,0)
        self.assertFalse(self.api.proof_closed)

    def test_constructor_parent_pid_creation_image_and_unknown_field_refuse(self):
        base = deepcopy(self.descriptor)
        for change in ('pid','creation','image','unknown'):
            with self.subTest(change=change):
                self.descriptor = deepcopy(base)
                if change == 'pid': self.descriptor['parent']['pid'] += 1
                if change == 'creation': self.descriptor['parent']['creationFileTime'] += 1
                if change == 'image': self.descriptor['parentImage']['path'] = str(self.renderer)
                if change == 'unknown': self.descriptor['borrowRaw'] = True
                self.rewrite_descriptor()
                with self.assertRaises(RuntimeError): self.lease()
        self.assertTrue(self.api.proof_closed)  # Image refusal closes the opened proof.

    def test_bind_exact_capability_paths_and_one_owner(self):
        lease,pilot = self.bound(); self.assertTrue(lease.permit_nested_parent())
        with self.assertRaises(RuntimeError): lease.bind_pilot(pilot)

    def test_bind_wrong_path_budget_or_role_refuses(self):
        for change in ('path','budget','raw','worker'):
            with self.subTest(change=change):
                lease=self.lease(); p=self.pilot(); p.ordinary_guardian=lease
                if change == 'path': p.bank_capability.paths['scratch']=self.root/'other'
                if change == 'budget': p.budget=7*GIB
                if change == 'raw': p.raw_guardian=object()
                if change == 'worker': p.worker=self.root/'other.py'
                with self.assertRaises(RuntimeError): lease.bind_pilot(p)

    def test_stop_or_retired_parent_refuses_live_check(self):
        lease=self.lease(); self.api.parent_exit=0
        with self.assertRaises(RuntimeError): lease.check()
        self.api.parent_exit=None; (self.root/'STOP').write_text('controlled')
        with self.assertRaises(RuntimeError): lease.check()

    def test_real_prestart_handshake_and_validation_are_one_shot(self):
        lease,pilot=self.ready()
        self.assertTrue(lease.ready); self.assertEqual(lease.sequence,1)
        self.assertTrue((self.root/'INNER_PULSE.json').is_file())
        with self.assertRaises(RuntimeError): lease.before_start(NS(pid=424242,_handle=3),NS(handle=99,usage=lambda:INNER))
        lease.completed_prestart_validation(); self.assertEqual(lease.sequence,2)
        with self.assertRaises(RuntimeError): lease.completed_prestart_validation()

    def test_prestart_rejects_changed_outer_caps_before_ready(self):
        lease,pilot=self.bound()
        self.pre_ack_change=lambda ack:ack['outerJob'].update(flags=0x2b30)
        with self.assertRaises(RuntimeError): lease.before_start(NS(pid=424242,_handle=3),NS(handle=99,usage=lambda:INNER))
        self.assertFalse(lease.ready)

    def test_final_start_exact_ack_is_one_shot(self):
        lease,pilot=self.ready(); lease.completed_prestart_validation(); lease.authorize_start()
        request=LEASE.parsed(LEASE.read_regular(self.root/'START_REQUEST.json',4096))
        self.assertEqual(request['sequence'],3)
        self.assertTrue(lease._start_attempted)
        with self.assertRaises(RuntimeError): lease.authorize_start()

    def test_final_start_stale_foreign_or_low_headroom_ack_refuses(self):
        # Fresh leases cannot reuse one-shot rendezvous files. Each subcase uses
        # a new lease session, keeping production refusal state untouched.
        mutations = (lambda ack:ack.update(measuredAt=self.clock.now-1.01),
                     lambda ack:ack.update(nonce='b'*32),
                     lambda ack:ack['gpu'].update(freeMiB=8191),
                     lambda ack:ack['host'].update(availablePhysical=9*GIB-1),
                     lambda ack:ack['host'].update(systemAvailableCommit=47*GIB//4-1),
                     lambda ack:ack['outerJob'].update(affinity=3))
        for index,mutate in enumerate(mutations):
            with self.subTest(index=index):
                # Only generated protocol outputs are reset between independent
                # fake-process sessions; input pins and original assets persist.
                for name in ('INNER_READY.json','OUTER_ADMITTED.json','INNER_PULSE.json','START_REQUEST.json','START_ADMITTED.json'):
                    (self.root/name).unlink(missing_ok=True)
                self.final_ack_change=mutate
                lease,pilot=self.ready(); lease.completed_prestart_validation()
                with self.assertRaises(RuntimeError): lease.authorize_start()
                self.assertTrue(lease._start_attempted)


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0],*REST],verbosity=2)
