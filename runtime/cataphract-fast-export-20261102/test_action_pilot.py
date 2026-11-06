"""Real supervisor/capability control flow; explicit OS/source/native boundaries.

No native actor, Blender, DLL or game is launched. Fake DLL bytes satisfy only
the existing static build receipt checker, never a native ABI/fidelity claim.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import ModuleType
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CODE=globals().get('_DRAFT',HERE)
sys.path.insert(0,str(HERE))


def load(name,path,virtual):
    module=ModuleType(name);module.__file__=str(virtual);sys.modules[name]=module
    exec(compile(path.read_bytes(),str(virtual),'exec'),module.__dict__)
    return module


subject=load('action_pilot',CODE/'action_pilot.py',HERE/'action_pilot.py')
supervisor=load('cat_finite_bank_test_supervisor',CODE/('supervise.candidate.py' if CODE!=HERE else 'supervise.py'),HERE/'supervise.py')
import action_export as driver
import test_supervise as boundary_source


class Tests(unittest.TestCase):
    def setUp(self):
        subject.WORK.mkdir(exist_ok=True)
        temporary=tempfile.TemporaryDirectory(prefix='finite-bank-tests-',dir=subject.WORK)
        self.addCleanup(temporary.cleanup);self.root=Path(temporary.name).resolve();self.run=self.root/'run'
        subject.PILOT_BANKS.mkdir(parents=True,exist_ok=True)
        temporary=tempfile.TemporaryDirectory(prefix='finite-bank-tests-',dir=subject.PILOT_BANKS)
        self.addCleanup(temporary.cleanup);self.bank=Path(temporary.name).resolve()/'bank'
        prepared=subject.WORK/'prepared';prepared.mkdir(exist_ok=True)
        self.cache=prepared/('finite-test-'+self.root.name+'.cpr');self.cache.write_bytes(b'fake preparation authority boundary')
        self.addCleanup(self.cache.unlink)
        build=self.root/'build';build.mkdir();self.dll=build/'shadow_batch.dll';self.dll.write_bytes(b'fake DLL, never loaded')
        native=HERE/'native_shadow'
        self.build=build/'BUILD.json';self.build.write_text(json.dumps(dict(success=True,environment_unchanged=True,
            owner='runtime/cataphract-fast-export-20261102/native_shadow',binary_sha256=hashlib.sha256(self.dll.read_bytes()).hexdigest(),
            source_sha256={n:hashlib.sha256((native/n).read_bytes()).hexdigest() for n in ('batch.c','pillow_polygon.inc','LICENSE.Pillow','build.py')})))
        self.boundary=boundary_source.Boundary(self.root)
        boundary_source.install_released_hold(self,self.root)
        self.source_calls=[]

    def verified_source(self,path,ref):
        self.source_calls.append(path)
        return dict(path=str(path),source_ref=ref,bytes=12,sha256='e'*64)

    def capability(self,**changes):
        options=dict(bank=self.bank,out=self.run/'numeric',scratch=subject.PILOT_SCRATCH/self.root.name/'scratch',cache=self.cache,
            dll=self.dll,build_manifest=self.build,python=sys.executable,source_ref='a'*40,action='mace_rest',max_phases=1,
            verify_source=self.verified_source)
        options.update(changes)
        return subject.FiniteBankCapability(self.run,**options)

    def pilot(self,capability=None,**changes):
        capability=capability or self.capability()
        b=self.boundary
        options=dict(job_gib=5.25,timeout=30.,probe=b,windows=b,job_factory=b.job,spawn=b.spawn,
            clock=lambda:b.now,sleep=b.sleep,pin=lambda path:dict(path=str(path)),bank_capability=capability)
        options.update(changes)
        return supervisor.PilotSupervisor(self.run,subject.WORKER,capability.args,**options)

    def test_exact_capability_reuses_real_job_start_order_and_records_bank_writer_evidence(self):
        capability=self.capability();result=self.pilot(capability).run_pilot()
        self.assertEqual(self.boundary.events,['configured','assigned','affinity','started'])
        self.assertTrue(result['bankWriter']);self.assertFalse(result['installed'])
        self.assertEqual(result['hardJobCommitLimitBytes'],subject.MAX_JOB_BYTES)
        self.assertEqual(result['reserveBytes'],8*supervisor.GIB)
        self.assertEqual(result['bankCapabilityBeforeStart']['bank_proof']['mode'],'fresh')
        self.assertEqual(result['startToken']['bankCapabilitySha256'],result['bankCapabilityBeforeStart']['sha256'])
        self.assertEqual(result['argv'][result['argv'].index('--')+1:-2],list(capability.args))
        self.assertEqual(result['state'],'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED')
        self.assertTrue({'material_probe.py','hybrid_batch_probe.py'}.issubset(
            {Path(row['path']).name for row in result['bankCapabilityBeforeStart']['sources']}))
        self.assertFalse(self.bank.exists())  # Fake worker never wrote native art.

    def test_action_readback_is_default_off_and_canonical_finite_lance_only(self):
        ordinary=self.capability();self.assertNotIn('--action-readback',ordinary.args)
        direct=self.capability(action='lance_walk',action_readback=True)
        self.assertEqual(direct.args[-1],'--action-readback')
        for changes in (dict(action_readback=True),dict(action_readback=1),dict(action_readback=None)):
            with self.subTest(changes=changes),self.assertRaisesRegex(ValueError,'finite lance_walk gate'):
                self.capability(**changes)
        for capability,args in ((direct,direct.args[:-1]),(ordinary,ordinary.args+('--action-readback',))):
            with self.assertRaisesRegex(ValueError,'canonical arguments'):
                capability.validate(self.run,subject.WORKER,args,subject.MAX_JOB_BYTES,30.)
        self.assertEqual(self.boundary.spawned,0)

    def test_action_readback_capability_pins_exact_existing_scope_helpers(self):
        direct=self.capability(action='lance_walk',action_readback=True)
        proof=direct.validate(self.run,subject.WORKER,direct.args,subject.MAX_JOB_BYTES,30.)
        self.assertTrue({'action_export_readback.py','action_readback.py','pool_readback.py',
            'cycles_readback.py','image_residency.py','view_probe.py','phase_export.py'}.issubset(
            {Path(row['path']).name for row in proof['sources']}))
        self.assertFalse(proof['quality_equivalence_verified'] or proof['full45minute_qualified'])

    def test_default_supervisor_still_refuses_all_bank_arguments_without_capability(self):
        for args in (['--bank',str(self.bank)],['--bank='+str(self.bank)],['--producer','a'*40]):
            with self.subTest(args=args),self.assertRaisesRegex(ValueError,'production bank arguments are forbidden'):
                supervisor.PilotSupervisor(self.run,subject.WORKER,args)
        self.assertEqual(self.boundary.spawned,0)

    def test_default_route_rejects_bank_worker_even_with_argparse_bank_abbreviation(self):
        for args in ([],['--ba',str(self.bank)],['--ban',str(self.bank)],['--ba='+str(self.bank)]):
            with self.subTest(args=args),self.assertRaisesRegex(ValueError,'explicit reviewed capability'):
                supervisor.PilotSupervisor(self.run,subject.WORKER,args)
        self.assertEqual(self.boundary.spawned,0)

    def test_forged_object_or_mutated_canonical_args_refuse_before_any_process(self):
        cap=self.capability()
        with self.assertRaisesRegex(ValueError,'reviewed finite bank capability'):
            supervisor.PilotSupervisor(self.run,subject.WORKER,cap.args,bank_capability=object())
        with self.assertRaisesRegex(ValueError,'canonical arguments'):
            supervisor.PilotSupervisor(self.run,subject.WORKER,(*cap.args,'--max-phases','128'),bank_capability=cap,job_gib=5.25)
        with self.assertRaisesRegex(ValueError,'exact action_export worker'):
            supervisor.PilotSupervisor(self.run,HERE/'view_probe.py',cap.args,bank_capability=cap,job_gib=5.25)
        self.assertEqual(self.boundary.spawned,0)

    def test_finite_phase_budget_timeout_and_source_identity_are_strict(self):
        for count in (0,5,True,None):
            with self.subTest(count=count),self.assertRaisesRegex(ValueError,'explicit1..4-phase'):
                self.capability(max_phases=count)
        for change in (dict(job_gib=5.5),dict(timeout=601),dict(job_gib=float('nan'))):
            with self.subTest(change=change),self.assertRaises(ValueError):self.pilot(**change)
        for ref in ('short','g'*40):
            with self.subTest(ref=ref),self.assertRaisesRegex(ValueError,'committed source'):self.capability(source_ref=ref)
        self.assertEqual(self.boundary.spawned,0)

    def test_protected_or_nonpilot_bank_existing_unknown_files_and_output_alias_refuse(self):
        for bank in (driver.PROTECTED_BANK,subject.NATIVE/'other-work'):
            with self.subTest(bank=bank),self.assertRaisesRegex(ValueError,'isolated fast_pilot_banks'):
                self.pilot(self.capability(bank=bank))
        self.bank.mkdir();(self.bank/'unrelated.txt').write_text('uncommitted work')
        with self.assertRaisesRegex(ValueError,'verified-copy manifest'):self.pilot()
        self.assertEqual((self.bank/'unrelated.txt').read_text(),'uncommitted work')
        self.assertEqual(self.boundary.spawned,0)

    def test_protected_scratch_and_nondedicated_native_scratch_refuse_before_process(self):
        with self.assertRaisesRegex(RuntimeError,'scratch outside protected banks'):
            self.pilot(self.capability(scratch=driver.PROTECTED_BANK/'new-scratch'))
        with self.assertRaisesRegex(ValueError,'Dedicated fresh pilot scratch'):
            self.pilot(self.capability(scratch=subject.NATIVE/'other-scratch'))
        self.assertEqual(self.boundary.spawned,0)

    def test_input_drift_after_admission_refuses_before_popen(self):
        cap=self.capability();pilot=self.pilot(cap)
        original=self.boundary.job
        def changed_job(budget):
            job=original(budget);self.cache.write_bytes(b'changed input');return job
        pilot.job_factory=changed_job
        result=pilot.run_pilot()
        self.assertEqual(result['state'],'FAILED');self.assertEqual(self.boundary.spawned,0)
        self.assertFalse((self.run/'START').exists());self.assertTrue(self.boundary.closed)

    def test_destination_drift_after_spawn_refuses_start_and_cleans_only_owned_child(self):
        cap=self.capability();pilot=self.pilot(cap)
        original=self.boundary.affinity
        def changed_destination(handle,mask):
            result=original(handle,mask);self.bank.mkdir();(self.bank/'foreign.txt').write_text('keep');return result
        self.boundary.k.SetProcessAffinityMask=changed_destination
        result=pilot.run_pilot()
        self.assertEqual(result['state'],'FAILED');self.assertFalse(result['startedTokenIssued'])
        self.assertTrue(self.boundary.closed);self.assertEqual(self.boundary.spawned,1)
        self.assertEqual((self.bank/'foreign.txt').read_text(),'keep')

    def test_existing_foreign_renderer_guard_remains_active(self):
        self.boundary.busy=True
        result=self.pilot().run_pilot()
        self.assertEqual(result['reason'],'game-or-other-renderer');self.assertEqual(self.boundary.spawned,0)

    def test_each_memory_floor_stops_owned_zero_exit_with_capability(self):
        for field in ('availablePhysical','processAvailableCommit','systemAvailableCommit'):
            with self.subTest(field=field):
                entry=Tests('test_existing_foreign_renderer_guard_remains_active');entry.setUp()
                self.addCleanup(entry.doCleanups);entry.boundary.low=field
                result=entry.pilot().run_pilot()
                self.assertEqual((result['state'],result['reason'],result['exitCode']),
                                 ('STOPPED_BY_GUARD','memory-reserve',0))
                self.assertTrue(result['bankWriter']);self.assertTrue(entry.boundary.closed)

    def test_actual_source_checker_refuses_uncommitted_blob_before_any_native_launch(self):
        with patch.object(subject.subprocess,'check_output',return_value=b'wrong committed bytes'), \
             self.assertRaisesRegex(ValueError,'Uncommitted finite pilot source'):
            subject.committed(subject.WORKER,'a'*40)
        self.assertEqual(self.boundary.spawned,0)

    def test_verified_separate_copy_is_read_only_and_binds_selected_window(self):
        import test_action_export as fixture
        source=fixture.Tests('test_original_checkpoint_without_verified_copy_manifest_refuses');source.setUp()
        self.addCleanup(source.doCleanups)
        source.bank=self.bank;source.seed_original_copy(1)
        manifest=Path(source.provenance['original_prefix_copy']['path'])
        before={p.name:driver.sha(p) for p in (source.source/'mace_rest').iterdir()}
        with patch.object(driver,'PROTECTED_BANK',source.source):
            cap=self.capability(prefix_copy_manifest=manifest)
            proof=cap.validate(self.run,subject.WORKER,cap.args,subject.MAX_JOB_BYTES,30.)
            self.assertEqual(proof['bank_proof']['mode'],'verified-separate-copy')
            self.assertEqual((proof['bank_proof']['phase_begin'],proof['bank_proof']['phase_end']),(1,2))
        self.assertEqual(before,{p.name:driver.sha(p) for p in (source.source/'mace_rest').iterdir()})

    def test_copied_action_domain_change_after_spawn_withholds_start_and_preserves_unknown_file(self):
        import test_action_export as fixture
        source=fixture.Tests('test_original_checkpoint_without_verified_copy_manifest_refuses');source.setUp()
        self.addCleanup(source.doCleanups);source.bank=self.bank;source.seed_original_copy(1)
        manifest=Path(source.provenance['original_prefix_copy']['path'])
        original=self.boundary.affinity;unknown=self.bank/'mace_rest/unrelated.txt'
        def changed_domain(handle,mask):
            value=original(handle,mask);unknown.write_text('uncommitted data');return value
        self.boundary.k.SetProcessAffinityMask=changed_domain
        with patch.object(driver,'PROTECTED_BANK',source.source):
            result=self.pilot(self.capability(prefix_copy_manifest=manifest)).run_pilot()
        self.assertEqual(result['state'],'FAILED');self.assertFalse(result['startedTokenIssued'])
        self.assertTrue(self.boundary.closed);self.assertEqual(unknown.read_text(),'uncommitted data')

    def test_cli_exposes_no_worker_or_bulk_argument_escape_and_defaults_to_safe_bounds(self):
        args=[]
        options=dict(run_root=self.run,bank=self.bank,out=self.run/'numeric',scratch=self.bank.parent/'scratch',
            cache=self.cache,dll=self.dll,build_manifest=self.build,python=sys.executable)
        for name,value in options.items():args+=['--'+name.replace('_','-'),str(value)]
        args+=['--source-ref','a'*40,'--action','mace_rest','--max-phases','1']
        import types
        calls=[]
        class Pilot:
            def __init__(self,*args,**kwargs):calls.append((args,kwargs))
            def run_pilot(self):return dict(state='EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED',reason=None,bankWriter=True)
        with patch.dict(sys.modules,{'supervise':types.SimpleNamespace(PilotSupervisor=Pilot)}),patch('builtins.print'):
            self.assertEqual(subject.main(args),0)
        self.assertEqual(calls[0][1]['job_gib'],5.25);self.assertEqual(calls[0][1]['timeout'],600.)
        self.assertIsInstance(calls[0][1]['bank_capability'],subject.FiniteBankCapability)


class ClosedCheckpointTests(unittest.TestCase):
    setUp=Tests.setUp
    verified_source=Tests.verified_source

    def closed_fixture(self,*,zero=False,terminal=False):
        import test_action_export as fixture
        entry=fixture.Tests('test_original_checkpoint_without_verified_copy_manifest_refuses');entry.setUp()
        self.addCleanup(entry.doCleanups);entry.bank=self.bank
        entry.provenance=dict(source_ref='a'*40,source_files={'test-only-authority':dict(bytes=1,sha256='0'*64)})
        exporter=entry.exporter();exporter.run(1);attempt=exporter.attempt
        if terminal:
            for _ in range(1,entry.item['phases']):
                exporter=entry.exporter();exporter.run(1)
            attempt=exporter.attempt
        def verify_source(path,ref):
            if Path(path)==ROOT/'test-only-authority':return dict(bytes=1,sha256='0'*64)
            return dict(path=str(path),source_ref=ref,bytes=Path(path).stat().st_size,sha256=driver.sha(path))
        report=dict(schema='cat-fast-pilot-supervision/1',pid=123,exitCode=0,ownedJobCloseCompleted=True,
            error=None,cleanupErrors=[],state='EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED',reason=None,
            bankWriter=True,workerRuntime='blender',blenderThreads=2,hardJobCommitLimitBytes=subject.ADAPTIVE_EXPORT_JOB_BYTES,
            workEnvelope=dict(stage='adaptive-export-phase'),
            argv=['blender','--python',str(subject.WORKER),'--','--source-ref','a'*40,'--bank',str(self.bank),
                '--action','mace_rest','--max-phases','1','--out',str(attempt),'--cooperative-memory'],
            sources=[driver.pin(p) for p in (subject.WORKER,HERE/'supervise.py')])
        if zero:
            (self.bank/'mace_rest/progress.json').unlink()
            end=driver.read(attempt/'END.json');end.update(complete=False,yielded_for_memory=True,phase_begin=0,phase_end=0)
            driver.save(attempt/'END.json',end)
            ack=dict(session='b'*32,pid=123,checkpoint=None,
                cleanup_report=dict(complete=True,remaining_owned_resources=0,errors=[]))
            driver.save(entry.outputs/'MEMORY_QUIESCED.json',ack)
            report.update(state='YIELDED_FOR_MEMORY',reason='adaptive-memory-yield',adaptiveYielded=True,
                adaptiveMemory=dict(session='b'*32,acknowledgment=ack,
                    acknowledgmentSha256=driver.sha(entry.outputs/'MEMORY_QUIESCED.json')))
        supervision=entry.outputs/'SUPERVISION.json';driver.save(supervision,report)
        return entry,supervision,verify_source

    def mint(self,supervision,verify_source,*,zero=False,name='CLOSED.json'):
        factory=subject.ClosedFastCheckpoint.mint_yield if zero else subject.ClosedFastCheckpoint.mint
        return factory(self.root/name,bank=self.bank,action='mace_rest',source_ref='a'*40,
            supervision=supervision,verify_source=verify_source)

    def load(self,proof,verify_source):
        return subject.ClosedFastCheckpoint.load(proof,bank=self.bank,action='mace_rest',source_ref='a'*40,
            verify_source=verify_source)

    def test_closed_snapshot_load_is_read_only_and_real_writer_owns_tail_trimming(self):
        entry,sup,verify=self.closed_fixture();proof=self.mint(sup,verify)
        sealed=self.load(proof,verify);self.assertEqual((sealed.done,sealed.terminal),(1,False))
        data=next((self.bank/'mace_rest').glob('*.bin.partial'))
        with data.open('ab') as f:f.write(b'uncheckpointed append tail')
        before=data.read_bytes();self.assertEqual(self.load(proof,verify).done,1);self.assertEqual(data.read_bytes(),before)
        import test_action_export as fixture
        writer=fixture.Writer(data.parent,data.name[:-len('.bin.partial')],8)
        writer.close();self.assertEqual(data.read_bytes(),before[:-len(b'uncheckpointed append tail')])

    def test_mutable_progress_drift_refuses_but_prior_snapshot_is_preserved(self):
        entry,sup,verify=self.closed_fixture();proof=self.mint(sup,verify)
        body=driver.read(proof['path']);snapshot=Path(body['progress_snapshot']['path']);before=snapshot.read_bytes()
        live=self.bank/'mace_rest/progress.json';progress=driver.read(live);progress['source_frame']=999;driver.save(live,progress)
        with self.assertRaisesRegex(ValueError,'Live progress differs'):self.load(proof,verify)
        self.assertEqual(snapshot.read_bytes(),before)

    def test_live_progress_cannot_serve_as_its_own_immutable_snapshot(self):
        entry,sup,verify=self.closed_fixture();proof=self.mint(sup,verify)
        body=driver.read(proof['path']);body['progress_snapshot']=driver.pin(self.bank/'mace_rest/progress.json')
        forged=self.root/'ALIASED.json';driver.save(forged,body)
        with self.assertRaisesRegex(ValueError,'immutable progress snapshot'):self.load(driver.pin(forged),verify)

    def test_critical_missing_job_exit_ack_and_bare_boolean_claims_cannot_mint(self):
        entry,sup,verify=self.closed_fixture();original=driver.read(sup)
        for index,changes in enumerate((dict(ownedJobCloseCompleted=False),dict(exitCode=None),dict(exitCode=True),
                dict(state='STOPPED_BY_GUARD',reason='adaptive-critical: pressure'),dict(cleanupErrors=['failed']))):
            driver.save(sup,dict(original,**changes))
            with self.subTest(changes=changes),self.assertRaises(ValueError):self.mint(sup,verify,name=str(index)+'.json')
        driver.save(sup,dict(process_exited=True,job_closed=True))
        with self.assertRaises(ValueError):self.mint(sup,verify)

    def test_changed_prefix_source_or_unknown_lock_is_never_recovered(self):
        entry,sup,verify=self.closed_fixture();proof=self.mint(sup,verify)
        lock=self.bank/'LOW_MEMORY_WRITER_LOCK.json';lock.write_bytes(b'foreign owner')
        with self.assertRaisesRegex(ValueError,'lock'):self.load(proof,verify)
        self.assertEqual(lock.read_bytes(),b'foreign owner');lock.unlink()  # Only this test's own fixture.
        data=next((self.bank/'mace_rest').glob('*.bin.partial'));raw=data.read_bytes();data.write_bytes(b'X'+raw[1:])
        with self.assertRaisesRegex(ValueError,'digest or magic'):self.load(proof,verify)
        data.write_bytes(raw)
        with self.assertRaisesRegex(ValueError,'source bytes changed'):
            self.load(proof,lambda path,ref:dict(bytes=0,sha256='f'*64))

    def test_zero_credit_yield_requires_ack_no_live_progress_and_preserves_known_tails(self):
        entry,sup,verify=self.closed_fixture(zero=True);proof=self.mint(sup,verify,zero=True)
        sealed=self.load(proof,verify);self.assertEqual((sealed.done,sealed.terminal,sealed.mode),(0,False,'zero-credit-yield'))
        self.assertTrue(all(row['slots']==0 and row['data_bytes']==0 for row in sealed.prefixes.values()))
        data=next((self.bank/'mace_rest').glob('*.bin.partial'));before=data.read_bytes()
        self.load(proof,verify);self.assertEqual(data.read_bytes(),before)
        (self.bank/'mace_rest/progress.json').write_text('{}')
        with self.assertRaisesRegex(ValueError,'no progress'):self.load(proof,verify)

    def test_zero_credit_ack_or_natural_completion_cannot_be_interchanged(self):
        entry,sup,verify=self.closed_fixture(zero=True)
        with self.assertRaises(ValueError):self.mint(sup,verify)
        ack=entry.outputs/'MEMORY_QUIESCED.json';ack.write_text('{}')
        with self.assertRaisesRegex(ValueError,'acknowledgment'):self.mint(sup,verify,zero=True)

    def test_cooperative_arguments_are_explicit_and_only_one_phase(self):
        cap=Tests.capability(self,cooperative_memory=True)
        self.assertTrue(cap.cooperative_memory);self.assertEqual(cap.maximum,1)
        self.assertEqual(cap.args[-1],'--cooperative-memory')
        self.assertIsNone(cap.closed_checkpoint_proof)
        for changes in (dict(cooperative_memory=1),dict(cooperative_memory=True,max_phases=2),
                dict(closed_checkpoint_proof=self.root/'bare.json')):
            with self.subTest(changes=changes),self.assertRaises(ValueError):Tests.capability(self,**changes)

    def test_terminal_real_cix_is_loadable_but_never_resumable(self):
        import test_action_export as fixture
        entry,sup,verify=self.closed_fixture();folder=self.bank/'mace_rest';done=entry.item['phases']
        progress=driver.read(folder/'progress.json');keys=tuple(progress['prefixes'])
        # Real canonical Writer finalization; synthetic packet bytes remain the
        # explicit renderer substitute, not a rendering or source-pose proof.
        for key in keys:
            writer=fixture.Writer(folder,key,8)
            for slot in range(8,done*8):writer.add(slot,(b'CSH1' if key.startswith('shadow_') else b'CLY1')+bytes(12))
            writer.flush();writer.close()
        prefixes=driver.prefix_state(folder,keys,done*8,strict=True)
        for key in keys:fixture.Writer(folder,key,done*8).finish(done*8)
        completion_path=Path(progress['fast_completion']['path']);completion=driver.read(completion_path)
        completion.update(phase_begin=done-1,phase_end=done);driver.save(completion_path,completion)
        progress.update(complete=True,phases_done=done,source_frame=entry.item['frames'][-1],
            prefixes=prefixes,fast_completion=driver.pin(completion_path));driver.save(folder/'progress.json',progress)
        driver.save(folder/'receipt.json',dict(partial=False,fast_policy=progress['fast_policy'],fast_completion=progress['fast_completion']))
        proof=self.mint(sup,verify);sealed=self.load(proof,verify)
        self.assertTrue(sealed.terminal);self.assertEqual(sealed.done,done)
        cap=Tests.capability(self,cooperative_memory=True,closed_checkpoint_proof=proof,verify_source=verify)
        with self.assertRaisesRegex(ValueError,'Terminal action'):cap._bank(driver,entry.item)


if __name__=='__main__':unittest.main()
