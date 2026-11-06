"""Authored synthetic packet/file controls; no actual bank decode or C# launch."""
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import sys
import tempfile
from types import ModuleType,SimpleNamespace as NS
import unittest
from unittest.mock import patch
import zlib

import numpy as np
from action_pilot import ResidentWindow
_candidate=Path(__file__).resolve().with_name('actual_phase_quality.py')
_spec=importlib.util.spec_from_file_location('actual_phase_quality',_candidate)
subject=importlib.util.module_from_spec(_spec);sys.modules[_spec.name]=subject;_spec.loader.exec_module(subject)


def cly(*,alpha=.5,team=.25,depth=1000,origin=0):
    raw=struct.pack('<5eH',.1,.2,.3,alpha,team,depth)
    stream=zlib.compressobj(1,zlib.DEFLATED,-15);body=stream.compress(raw)+stream.flush()
    return struct.pack('<4s6H',b'CLY1',1,1,origin,0,2,0)+body


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)

    def overlay(self):
        return subject.ActualPhaseOverlay(NS(coverage={},bookend=lambda:None),np)

    def test_streaming_actual_decoder_checks_exact_alpha_team_origin_but_reports_depth(self):
        overlay=self.overlay();overlay.raw=dict(rawOriginExtentChanges=0,rawAlphaChanges=0,rawTeamChanges=0,
            rawDepthChanges=0,maximumRawDepthMillimetres=0)
        overlay.raw_pair(cly(),cly(depth=1001))
        self.assertEqual((overlay.raw['rawAlphaChanges'],overlay.raw['rawTeamChanges'],overlay.raw['rawDepthChanges']),(0,0,1))
        self.assertEqual(overlay.raw['maximumRawDepthMillimetres'],1)
        overlay.raw_pair(cly(),cly(alpha=.6));overlay.raw_pair(cly(),cly(team=.3));overlay.raw_pair(cly(),cly(origin=1))
        self.assertEqual((overlay.raw['rawAlphaChanges'],overlay.raw['rawTeamChanges'],overlay.raw['rawOriginExtentChanges']),(1,1,1))

    def test_stored_native_validity_refuses_covered_missing_depth_and_nonfinite(self):
        for packet in (cly(depth=65535),cly(alpha=2.),cly(team=float('nan'))):
            overlay=self.overlay();overlay.raw=dict(rawOriginExtentChanges=0,rawAlphaChanges=0,rawTeamChanges=0,
                rawDepthChanges=0,maximumRawDepthMillimetres=0)
            with self.assertRaisesRegex(ValueError,'validity'):overlay.raw_pair(cly(),packet)

    def test_stored_validity_retains_exact_existing_decoder_boundary(self):
        overlay=self.overlay();overlay.raw=dict(rawOriginExtentChanges=0,rawAlphaChanges=0,rawTeamChanges=0,
            rawDepthChanges=0,maximumRawDepthMillimetres=0)
        # NativeLayer.Read permits a valid camera depth of zero and its
        # existing alpha1.001/team-premult+.002 float32 boundary.
        packet=cly(alpha=1.0009765625,team=1.0029296875,depth=0)
        overlay.raw_pair(packet,packet)
        self.assertEqual(overlay.raw['rawAlphaChanges'],0)
        with self.assertRaisesRegex(ValueError,'validity'):
            overlay.raw_pair(packet,cly(alpha=1,team=1.00390625,depth=0))

    def test_no_packet_or_decode_before_successful_parent_closed_case(self):
        def refuse(*args,**kwargs):raise ValueError('Actual actor is not closed')
        recipe=NS(coverage={},closed_inputs=refuse)
        with patch.object(subject,'decode',side_effect=AssertionError('No decode')):
            with self.assertRaisesRegex(ValueError,'not closed'):subject.ActualPhaseOverlay(recipe,np).load()

    def test_exact_hold_recipe_binding_and_mutable_nested_pin_bookend(self):
        fake_pin=dict(path=str(self.root/'proof.json'),bytes=2,sha256='a'*64)
        value=dict(schema='cat-actual-phase-quality-case/1',recipeId=subject.CASE_ID,action='lance_walk',phase=0,
            sourceRef='b'*40,candidateBank=str(self.root/'bank'),latestClosedProof=fake_pin,phase0ClosedProof=fake_pin)
        raw=json.dumps(value).encode();digest=hashlib.sha256(raw).hexdigest()
        folder=self.root/'quality_recipes';folder.mkdir();path=folder/(subject.CASE_ID+'-'+digest+'.json');path.write_bytes(raw)
        hold=dict(active=False,qualityCase=dict(recipeId=subject.CASE_ID,sha256=digest))
        with patch.object(subject,'WORK',self.root):case=subject.ActualPhaseCase.from_hold(hold)
        case.bookend();case.latest_pin['bytes']=3
        with self.assertRaisesRegex(ValueError,'values changed'):case.bookend()
        for bad in (dict(hold,active=True),dict(hold,qualityCase=dict(recipeId='phase592-phase96',sha256=digest))):
            with patch.object(subject,'WORK',self.root),self.assertRaises(ValueError):subject.ActualPhaseCase.from_hold(bad)

    def test_selected_first_phase_requires_its_own_exact_exit_source_guard(self):
        item=dict(action='lance_walk',phases=128,frames=list(range(128)))
        end=dict(complete=True,cleanup_errors=[],source_ref='a'*40,action='lance_walk',
            phase_begin=0,phase_end=1,policy={'pin':'selected'},source_guard_after={'guard':True,'source':item})
        subject.phase0_exit(end,item,'a'*40,{'pin':'selected'},'guard')
        for delta in ({'source_guard_after':{}},{'source_guard_after':{'guard':True,'source':{'action':'mace_walk'}}},
                      {'source_ref':'b'*40},{'action':'mace_walk'},{'phase_begin':False},{'phase_end':2},
                      {'complete':False},{'cleanup_errors':['fault']},{'policy':{'pin':'later'}}):
            with self.subTest(delta=delta),self.assertRaisesRegex(ValueError,'phase0'):
                subject.phase0_exit(dict(end,**delta),item,'a'*40,{'pin':'selected'},'guard')

    def resident_fixture(self):
        temporary=tempfile.TemporaryDirectory(prefix='phase0-resident-qa-',dir=subject.WORK)
        self.addCleanup(temporary.cleanup);root=Path(temporary.name);bank=root/'bank';folder=bank/'lance_walk'
        folder.mkdir(parents=True);first=root/'first';first.mkdir();later=root/'later';later.mkdir()
        def save(path,value):
            path.write_text(json.dumps(value),encoding='utf8');return subject.pin(path)
        progress=dict(phases_done=1,prefixes={'core':dict(slots=8)},source_frame=0)
        snapshot=save(root/'first.progress.json',progress)
        live=save(folder/'progress.json',dict(progress,phases_done=3,source_frame=2))
        window=ResidentWindow('lance_walk',2);selected=dict(path=str(root/'FIRST.json'),bytes=10,sha256='a'*64)
        case=NS(bank_root=bank,source_ref='b'*40,phase_pin=selected,latest_pin={'later':True})
        body=dict(progress_snapshot=snapshot,policy={'selected':'policy'},prefixes=progress['prefixes'],
            supervision=dict(path=str(root/'SUPERVISION.json')))
        recipe={'selected':'recipe'}
        policy=dict(resident_window=window.record,recipe=recipe,
            resume=save(first/'RESUME.json',dict(progress=None,recipe=recipe)))
        phase=save(first/'PHASE_000000.json',dict(schema='cat-fast-resident-phase-provisional/1',phase_complete=True,
            phase_end=1,source_frame=0,policy=body['policy'],prefixes=body['prefixes'],
            caller_resources_closed=False,parent_completion_proof_required=True))
        end=dict(resident_window=window.record,requested_window_complete=False,provisional_phases=[phase],yielded_for_memory=True)
        cap=dict(resident_window=window.record,max_phases=2,action='lance_walk',bank=str(bank),source_ref=case.source_ref,
            bank_proof=dict(mode='fresh',phase_begin=0,phase_end=2))
        cap['sha256']=hashlib.sha256(json.dumps(cap,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        old_live=dict(snapshot,path=str(folder/'progress.json'))
        ack=dict(session='c'*32,pid=123,checkpoint=old_live,
            cleanup_report=dict(complete=True,remaining_owned_resources=0,errors=[]))
        ack_pin=save(root/'MEMORY_QUIESCED.json',ack)
        report=dict(state='YIELDED_FOR_MEMORY',pid=123,bankCapabilityBeforeStart=cap,
            startToken=dict(bankCapabilitySha256=cap['sha256']),
            adaptiveMemory=dict(session='c'*32,acknowledgment=ack,acknowledgmentSha256=ack_pin['sha256']))
        resumed=save(later/'RESUME.json',dict(progress=old_live))
        previous=save(later/'PREVIOUS_PROGRESS.json',progress)
        latest=NS(done=3,supervision=dict(bankCapabilityBeforeStart=dict(bank_proof=dict(parent_closed_proof=selected))),
            progress=dict(fast_policy=save(later/'POLICY.json',dict(resume=resumed)),
                fast_completion=save(later/'END.json',dict(phase_begin=1,parent_closed_progress_before=previous))))
        return NS(case=case,latest=latest,body=body,progress=progress,policy=policy,end=end,report=report,
                  attempt=first,window=window,root=root,live=live,save=save,ack=ack)

    def validate_resident(self,value):
        return subject.resident_phase0_inputs(value.case,value.latest,value.body,value.progress,value.policy,
            value.end,value.report,value.attempt,value.window)

    def test_historical_first_phase_ack_and_one_hop_resume_use_immutable_prefix(self):
        value=self.resident_fixture();rows=self.validate_resident(value)
        self.assertEqual(len(rows),5)
        self.assertNotEqual(value.live['sha256'],value.body['progress_snapshot']['sha256'])
        value.latest.done=1;value.case.latest_pin=value.case.phase_pin
        self.assertEqual(len(self.validate_resident(value)),3)

    def test_resident_first_prefix_refuses_ack_parent_resume_and_provisional_drift(self):
        for change in ('ack','parent','resume','provisional'):
            with self.subTest(change=change):
                value=self.resident_fixture()
                if change=='ack':
                    value.ack['checkpoint']=value.live
                    pin=value.save(value.root/'MEMORY_QUIESCED.json',value.ack)
                    value.report['adaptiveMemory'].update(acknowledgment=value.ack,acknowledgmentSha256=pin['sha256'])
                elif change=='parent':value.latest.supervision['bankCapabilityBeforeStart']['bank_proof']['parent_closed_proof']={'other':True}
                elif change=='resume':
                    pin=value.save(value.root/'later/RESUME.json',dict(progress=value.live))
                    value.latest.progress['fast_policy']=value.save(value.root/'later/POLICY.json',dict(resume=pin))
                else:
                    row=value.end['provisional_phases'][0];phase=subject.pinned(row);phase['source_frame']=96
                    value.end['provisional_phases']=[value.save(Path(row['path']),phase)]
                with self.assertRaises(ValueError):self.validate_resident(value)

    def test_optional_resident_recipe_ceiling_is_explicit_and_bounded(self):
        fake_pin=dict(path=str(self.root/'proof.json'),bytes=2,sha256='a'*64)
        value=dict(schema='cat-actual-phase-quality-case/1',recipeId=subject.CASE_ID,action='lance_walk',phase=0,
            sourceRef='b'*40,candidateBank=str(self.root/'bank'),latestClosedProof=fake_pin,phase0ClosedProof=fake_pin)
        path=self.root/'case.json'
        with patch.object(subject,'WORK',self.root):
            path.write_text(json.dumps(value));case=subject.ActualPhaseCase.read(path);self.assertIsNone(case.resident_window)
            value['residentWindow']=dict(action='lance_walk',maxPhases=2);path.write_text(json.dumps(value))
            case=subject.ActualPhaseCase.read(path);self.assertEqual(case.resident_window,ResidentWindow('lance_walk',2));case.bookend()
            value['residentWindow']['maxPhases']=3;path.write_text(json.dumps(value))
            with self.assertRaisesRegex(ValueError,'ceiling'):subject.ActualPhaseCase.read(path)

    def zero_predecessor_fixture(self):
        import action_export as driver
        value=self.resident_fixture();zero=value.root/'zero';zero.mkdir();attempt=zero/'worker';attempt.mkdir()
        keys=subject.bank.parts(subject.bank.read_json(subject.bank.FROZEN/'inputs.json'),subject.bank.read_json(subject.bank.EXCEPTIONS))
        empty={key:dict(slots=0,data_bytes=0,index_sha256=hashlib.sha256(b'').hexdigest())for key in keys}
        source_paths=[driver.HERE/name for name in ('action_export.py','supervise.py')]
        sources={path.relative_to(subject.ROOT).as_posix():dict(bytes=path.stat().st_size,sha256=subject.quality.file_sha(path))
            for path in source_paths}
        # Actor inventory and comparator enumeration have different real order;
        # retain exact policy-to-policy order, while checking the same80 names.
        value.policy.update(schema='cat-fast-action-policy/1',source_ref=value.case.source_ref,source_files=sources,keys=list(reversed(keys)),
            frozen_recipe={'same':'frozen'},representation='pbr2x',compression_level=1,
            source_guard_before={driver.GUARD:True,'source':{'action':'lance_walk'}},qualified_metadata_reference=dict(enabled=True))
        before=dict(value.policy);before['resume']=value.save(attempt/'RESUME.json',
            dict(progress=None,recipe=value.policy['recipe'],prefixes=empty))
        before_pin=value.save(attempt/'POLICY.json',before)
        end=dict(complete=False,yielded_for_memory=True,cleanup_errors=[],phase_begin=0,phase_end=0,
            provisional_phases=[],source_ref=value.case.source_ref,action='lance_walk',resident_window=value.window.record,
            qualified_metadata_images=dict(preserved=True),final_source_witness=dict(schema='cat-fast-action-source-witness/1',
                complete=True,construction_verified=True,source_ref=value.case.source_ref,stage='final-close',source_files=sources))
        end_pin=value.save(attempt/'END.json',end)
        progress=value.save(zero/'ZERO.progress.json',dict(phases_done=0,prefixes=empty,
            fast_policy=before_pin,fast_completion=end_pin))
        ack=dict(session='d'*32,pid=124,checkpoint=None,cleanup_report=dict(complete=True,remaining_owned_resources=0,errors=[]))
        ack_pin=value.save(zero/'MEMORY_QUIESCED.json',ack)
        cap=dict(source_ref=value.case.source_ref,bank=str(value.case.bank_root),action='lance_walk',resident_window=value.window.record,
            max_phases=2,bank_proof=dict(mode='fresh',phase_begin=0,phase_end=2))
        cap['sha256']=hashlib.sha256(json.dumps(cap,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        report=dict(schema='cat-fast-pilot-supervision/1',state='YIELDED_FOR_MEMORY',reason='adaptive-memory-yield',
            adaptiveYielded=True,pid=124,exitCode=0,ownedJobCloseCompleted=True,error=None,cleanupErrors=[],bankWriter=True,
            workerRuntime='blender',blenderThreads=2,hardJobCommitLimitBytes=6*2**30,
            workEnvelope=dict(stage='adaptive-export-phase'),bankCapabilityBeforeStart=cap,
            startToken=dict(bankCapabilitySha256=cap['sha256']),
            argv=['blender',str(driver.HERE/'action_export.py'),'--source-ref',value.case.source_ref,'--bank',str(value.case.bank_root),
                '--action','lance_walk','--max-phases','2','--out',str(attempt),'--cooperative-memory','--resident-phase-commits'],
            sources=[dict(path=str(path),**sources[path.relative_to(subject.ROOT).as_posix()])for path in source_paths],
            adaptiveMemory=dict(session='d'*32,acknowledgment=ack,acknowledgmentSha256=ack_pin['sha256']))
        sup=value.save(zero/'SUPERVISION.json',report)
        body=dict(schema='cat-fast-parent-closed-checkpoint/1',mode='resident-zero-credit-yield',bank=str(value.case.bank_root),
            action='lance_walk',source_ref=value.case.source_ref,worker_sha256=driver.sha(driver.HERE/'action_export.py'),
            supervision=sup,progress_snapshot=progress,policy=before_pin,completion=end_pin,recipe=value.policy['recipe'],
            prefixes=empty,resident_window=value.window.record)
        proof=value.save(zero/'CLOSED_ZERO_PREFIX.json',body)
        value.report['bankCapabilityBeforeStart']['bank_proof']=dict(mode='parent-closed-fast-checkpoint',
            parent_closed_proof=proof,phase_begin=0,phase_end=2)
        selected_cap=value.report['bankCapabilityBeforeStart'];selected_cap.pop('sha256')
        selected_cap['sha256']=hashlib.sha256(json.dumps(selected_cap,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        value.report['startToken']['bankCapabilitySha256']=selected_cap['sha256']
        value.policy['resume']=value.save(value.attempt/'RESUME.json',dict(progress=None,recipe=value.policy['recipe'],prefixes=empty))
        value.zero=NS(root=zero,body=body,report=report,end=end,before=before,empty=empty,ack=ack,proof=proof)
        return value

    def validate_zero(self,value):
        import action_pilot as authority
        def git_blob(argv,**kwargs):
            self.assertEqual(argv[:4],['git','-C',str(subject.ROOT),'show'])
            ref,relative=argv[4].split(':',1);self.assertEqual(ref,value.case.source_ref)
            return (subject.ROOT/relative).read_bytes().replace(b'\r\n',b'\n')
        # Only Git storage is substituted. Resolve and execute the real
        # action_pilot.committed API, _retired and _sources implementations.
        with patch.object(authority.subprocess,'check_output',side_effect=git_blob), \
             patch.object(authority,'committed',wraps=authority.committed) as verified, \
             patch.object(subject,'decode',side_effect=AssertionError('No payload decode before phase0 proof')):
            result=self.validate_resident(value)
            self.assertGreaterEqual(verified.call_count,2)
            return result

    def test_one_closed_zero_credit_predecessor_still_allows_fresh_phase0(self):
        value=self.zero_predecessor_fixture();records=self.validate_zero(value)
        self.assertIn(value.zero.proof,records);self.assertEqual(len(value.zero.empty),80)
        self.assertTrue(all(row['slots']==row['data_bytes']==0 for row in value.zero.empty.values()))

    def test_zero_predecessor_refuses_false_credit_unclosed_source_or_repeated_ancestry(self):
        for change in ('exit','ack','prefix','source','ancestry','bookend','final-source-subset'):
            with self.subTest(change=change):
                value=self.zero_predecessor_fixture();zero=value.zero
                if change=='exit':
                    zero.report['exitCode']=1;zero.body['supervision']=value.save(zero.root/'SUPERVISION.json',zero.report)
                elif change=='ack':
                    zero.ack['checkpoint']=value.body['progress_snapshot'];pin=value.save(zero.root/'MEMORY_QUIESCED.json',zero.ack)
                    zero.report['adaptiveMemory'].update(acknowledgment=zero.ack,acknowledgmentSha256=pin['sha256'])
                    zero.body['supervision']=value.save(zero.root/'SUPERVISION.json',zero.report)
                elif change=='prefix':next(iter(zero.body['prefixes'].values()))['slots']=1
                elif change=='source':zero.body['source_ref']='e'*40
                elif change in ('bookend','final-source-subset'):
                    if change=='bookend':zero.end['qualified_metadata_images']['preserved']=False
                    else:
                        zero.end['final_source_witness']['source_files']=dict(zero.end['final_source_witness']['source_files'])
                        zero.end['final_source_witness']['source_files'].pop(next(iter(zero.end['final_source_witness']['source_files'])))
                    zero.body['completion']=value.save(zero.root/'worker/END.json',zero.end)
                    snapshot=subject.pinned(zero.body['progress_snapshot']);snapshot['fast_completion']=zero.body['completion']
                    zero.body['progress_snapshot']=value.save(zero.root/'ZERO.progress.json',snapshot)
                else:
                    parent=zero.report['bankCapabilityBeforeStart'];parent['bank_proof']['mode']='parent-closed-fast-checkpoint'
                    parent.pop('sha256');parent['sha256']=hashlib.sha256(json.dumps(parent,sort_keys=True,separators=(',',':')).encode()).hexdigest()
                    zero.report['startToken']['bankCapabilitySha256']=parent['sha256']
                    zero.body['supervision']=value.save(zero.root/'SUPERVISION.json',zero.report)
                proof=value.save(zero.root/'CLOSED_ZERO_PREFIX.json',zero.body)
                value.report['bankCapabilityBeforeStart']['bank_proof']['parent_closed_proof']=proof
                cap=value.report['bankCapabilityBeforeStart'];cap.pop('sha256')
                cap['sha256']=hashlib.sha256(json.dumps(cap,sort_keys=True,separators=(',',':')).encode()).hexdigest()
                value.report['startToken']['bankCapabilitySha256']=cap['sha256']
                with self.assertRaises(ValueError):self.validate_zero(value)

    def test_actual_first8_index_prefix_is_identical_for_partial_and_final_cix(self):
        raw=b''.join(struct.pack('<qI',i*20,20)+hashlib.sha256(bytes([i])).digest()for i in range(16))
        (self.root/'core.idx.partial').write_bytes(raw)
        expected=subject.phase0_prefixes(self.root,['core'],terminal=False,total_slots=16)
        (self.root/'core.bin.idx').write_bytes(struct.pack('<4sI',b'CIX1',16)+raw)
        self.assertEqual(subject.phase0_prefixes(self.root,['core'],terminal=True,total_slots=16),expected)
        self.assertEqual(expected['core'],dict(slots=8,data_bytes=160,index_sha256=hashlib.sha256(raw[:352]).hexdigest()))
        with self.assertRaisesRegex(ValueError,'slot count'):
            subject.phase0_prefixes(self.root,['core'],terminal=True,total_slots=8)

    def test_exact_all80_all8_materialization_keeps_actual_phase0_and_slots0to7(self):
        keys=subject.bank.parts(subject.bank.read_json(subject.bank.FROZEN/'inputs.json'),subject.bank.read_json(subject.bank.EXCEPTIONS))
        left=self.root/'reference';right=self.root/'fresh/lance_walk';left.mkdir();right.mkdir(parents=True)
        for folder in (left,right):
            for name in ('recipe.json','progress.json'):(folder/name).write_text('{}')
            for key in keys:
                for suffix in ('.bin.partial','.idx.partial'):(folder/(key+suffix)).write_bytes(b'')
        calls=[]
        class Reader:
            @staticmethod
            def packet(data,index,slot,*,closed):
                calls.append((slot,closed));return b'CSH1'+bytes(4) if data.name.startswith('shadow_') else cly()
        recipe=NS(coverage={},recipe_path=left/'recipe.json',recipe_sha256=hashlib.sha256(b'{}').hexdigest(),
            latest_pin={},phase_pin={},bank_root=right.parent,bookend=lambda:None,
            closed_inputs=lambda *a,**k:(NS(terminal=False),keys,Reader))
        out=self.root/'out';out.mkdir()
        with patch.object(subject,'REFERENCE',left):
            overlay=subject.ActualPhaseOverlay(recipe,np).load();manifests=overlay.materialize(out);overlay.bookend()
        self.assertEqual(len(calls),1280);self.assertEqual({s for s,c in calls},set(range(8)))
        self.assertFalse(any(c for s,c in calls))
        for path in manifests:
            value=json.loads(path.read_text());self.assertEqual(value['scenarios'],subject.SCENARIOS)
            self.assertEqual(len(value['packets']),640);self.assertEqual({r['phase']for r in value['packets']},{0})
            self.assertEqual({(r['face'],r['part'])for r in value['packets']},{(f,k)for f in range(8)for k in keys})
        self.assertEqual((overlay.raw['color_packet_pairs'],overlay.raw['shadow_packet_pairs']),(592,48))

    def report(self):
        manifests=[]
        for label in ('left','right'):
            path=self.root/(label+'.json');path.write_text('{}');manifests.append(path)
        value=dict(schema='cat-low-memory-comparison/1',synthetic=False,actualProductionDecoderCompositorAndShadow=True,
            productionSourceCommit=subject.quality.PRODUCTION_SOURCE,productionSourceHashes=subject.quality.PRODUCTION_HASHES,
            scenarios=subject.SCENARIOS,packetPairs=640,compositions=13248,passed=True,maximumColourByteDifference=1,
            manifests={label:dict(path=str(p),sha256=subject.quality.file_sha(p))for label,p in zip(('left','right'),manifests)})
        value.update({k:0 for k in ('rawOriginExtentChanges','rawAlphaChanges','rawTeamChanges','extentChanges',
            'changedColourAlphaBytes','changedMaskBytes','changedShadowBytes')})
        return value,manifests

    def test_phase0_comparison_uses_unchanged_gates_and_refuses96_relabel(self):
        report,paths=self.report();self.assertTrue(subject.validate_comparison(report,paths))
        for key in ('rawOriginExtentChanges','rawAlphaChanges','rawTeamChanges','extentChanges',
                    'changedColourAlphaBytes','changedMaskBytes','changedShadowBytes'):
            bad=dict(report);bad[key]=1
            with self.subTest(key=key),self.assertRaises(ValueError):subject.validate_comparison(bad,paths)
        bad=dict(report,maximumColourByteDifference=2)
        with self.assertRaises(ValueError):subject.validate_comparison(bad,paths)
        bad=dict(report,scenarios=[dict(subject.SCENARIOS[0],phases=[96])])
        with self.assertRaisesRegex(ValueError,'phase0'):subject.validate_comparison(bad,paths)
        with self.assertRaises(RuntimeError):subject.quality.validate_comparison(report,paths)

    def test_default_unchanged_qualityrun_callback_seam_is_explicit(self):
        candidate=Path(subject.__file__).with_name('composition_quality_probe.py')
        module=ModuleType('phase0_runner_candidate');module.__file__=str(subject.FAST/'composition_quality_probe.py')
        exec(compile(candidate.read_bytes(),str(candidate),'exec'),module.__dict__)
        overlay=NS(recipe=None,coverage={});run=module.QualityRun(overlay,self.root,lambda:None)
        self.assertIs(run.comparison_validator,module.validate_comparison)
        case=NS(coverage={});run=subject.make_run(case,self.root,lambda:None,np=np,permit=lambda:None,runner=module.QualityRun)
        self.assertIs(run.comparison_validator.__self__,run.overlay)
        self.assertEqual(subject.PHASE,0);self.assertEqual(module.PHASE,96)
        module.validate_actual_phase_mode({},False,False)
        module.validate_actual_phase_mode({'actualPhase0BankDiagnostic':True},True,False)
        for hold,actual,ordinary in (({},True,False),({'actualPhase0BankDiagnostic':1},True,False),
                                     ({'actualPhase0BankDiagnostic':True},True,True)):
            with self.assertRaises(RuntimeError):module.validate_actual_phase_mode(hold,actual,ordinary)

    def test_phase0_entry_keeps_authority_start_and_pins_before_case_or_outputs(self):
        candidate=Path(subject.__file__).with_name('composition_quality_probe.py')
        module=ModuleType('phase0_entry_candidate');module.__file__=str(subject.FAST/'composition_quality_probe.py')
        exec(compile(candidate.read_bytes(),str(candidate),'exec'),module.__dict__)
        run=self.root/'composition_quality_20261105T000000Z';run.mkdir();out=run/'numeric'
        args=NS(out=out,source_ref='a'*40,start_token=run/'START',ordinary_baseline=False,actual_phase0_bank=True)
        events=[];hold={'active':False,'actualPhase0BankDiagnostic':True}
        def authority():events.append('authority');return hold
        def source_pins(ref,paths):events.append('pins');return {}
        def case_read(path):events.append('case');return NS(renew=lambda h:events.append('renew'))
        fake_hybrid=ModuleType('hybrid_batch_probe');fake_hybrid.pin_sources=source_pins
        fake_hybrid.current_memory_sampler=lambda:(lambda:{'job_limit_bytes':2**29,'job_peak_commit_bytes':0},{})
        fake_material=ModuleType('material_probe');fake_material.await_start=lambda p:events.append('START')
        fake_run=NS(run=lambda:dict(complete=True,errors=[],cleanup_errors=[]))
        token=dict(pid=module.os.getpid(),supervisorPid=module.os.getppid(),jobCommitLimitBytes=2**29,
            blenderThreads=1,workerRuntime='python')
        with patch.object(module,'WORK',self.root),patch.object(module,'parse_args',return_value=args),\
             patch.object(module,'authorize',side_effect=authority),patch.object(module,'read_json',return_value=token),\
             patch.dict(sys.modules,{'hybrid_batch_probe':fake_hybrid,'material_probe':fake_material}),\
             patch.object(subject,'__file__',str(subject.FAST/'actual_phase_quality.py')),\
             patch.object(subject.ActualPhaseCase,'from_hold',side_effect=case_read),\
             patch.object(subject,'make_run',side_effect=lambda *a,**k:(events.append('run_factory')or fake_run)):
            module.main()
        self.assertLess(events.index('authority'),events.index('START'))
        self.assertLess(events.index('START'),events.index('pins'))
        self.assertLess(events.index('pins'),events.index('case'))
        self.assertLess(events.index('case'),events.index('renew'))
        self.assertLess(events.index('renew'),events.index('run_factory'))
        value=json.loads((out/'COMPOSITION_QUALITY.json').read_text());self.assertTrue(value['actual_phase0_bank'])
        self.assertEqual(value['actual_phase'],0)
        with patch.object(module,'parse_args',return_value=args),\
             patch.object(module,'authorize',side_effect=ValueError('HOLD active')),\
             patch.dict(sys.modules,{'hybrid_batch_probe':fake_hybrid,'material_probe':fake_material}):
            with self.assertRaisesRegex(ValueError,'HOLD active'):module.main()
        self.assertEqual(events.count('START'),1)


if __name__=='__main__':unittest.main()
