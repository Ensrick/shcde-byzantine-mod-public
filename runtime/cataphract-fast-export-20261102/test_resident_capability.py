"""Authored resident capability/closed-prefix controls, no native process.

The real frozen Writer/index/prefix reader and shared proof authority execute.
Capture, rendering, source-origin and OS-retirement evidence are explicit
fixtures. No provisional/live receipt is treated as parent-closed credit.
"""
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'runtime/cataphract-fast-export-20261102/action_pilot.py').is_file())
FAST=ROOT/'runtime/cataphract-fast-export-20261102'
sys.path.insert(0,str(FAST))
import test_action_pilot as fixtures
import test_action_export as actions
import action_export as driver

subject=fixtures.load('action_pilot',HERE/'action_pilot.py',FAST/'action_pilot.py')
fixtures.subject=subject


class ResidentCapabilityTests(unittest.TestCase):
    def setUp(self):
        self.base=fixtures.Tests('test_existing_foreign_renderer_guard_remains_active')
        self.base.setUp();self.addCleanup(self.base.doCleanups)

    def window(self,maximum=2):return subject.ResidentWindow('mace_rest',maximum)

    def source(self,path,ref):
        if Path(path)==ROOT/'test-only-authority':return dict(bytes=1,sha256='0'*64)
        return dict(path=str(path),source_ref=ref,bytes=Path(path).stat().st_size,sha256=driver.sha(path))

    def closed(self,*,done=2,maximum=2,yielded=False):
        entry=actions.Tests('test_original_checkpoint_without_verified_copy_manifest_refuses');entry.setUp()
        self.addCleanup(entry.doCleanups);entry.bank=self.base.bank
        entry.provenance=dict(source_ref='a'*40,source_files={'test-only-authority':dict(bytes=1,sha256='0'*64)})
        exporter=entry.exporter();exporter.run(done);attempt=exporter.attempt;folder=self.base.bank/'mace_rest'
        window=self.window(maximum);policy_path=attempt/'POLICY.json';policy=driver.read(policy_path)
        policy['resident_window']=window.record;driver.save(policy_path,policy);policy_pin=driver.pin(policy_path)
        progress=driver.read(folder/'progress.json');rows=[]
        for phase in range(done):
            path=attempt/('PHASE_'+str(phase).zfill(6)+'.json')
            driver.save(path,dict(schema='cat-fast-resident-phase-provisional/1',phase_complete=True,
                phase_end=phase+1,source_frame=entry.item['frames'][phase],policy=policy_pin,
                prefixes=driver.prefix_state(folder,tuple(progress['prefixes']),(phase+1)*8),
                caller_resources_closed=False,parent_completion_proof_required=True))
            rows.append(driver.pin(path))
        end_path=attempt/'END.json';end=driver.read(end_path)
        end.update(policy=policy_pin,resident_window=window.record,requested_window_complete=done==maximum,
                   provisional_phases=rows,parent_completion_proof_required=True)
        if yielded:end['yielded_for_memory']=True
        driver.save(end_path,end);progress.update(fast_policy=policy_pin,fast_completion=driver.pin(end_path))
        driver.save(folder/'progress.json',progress)
        cap=dict(source_ref='a'*40,bank=str(self.base.bank),action='mace_rest',max_phases=maximum,
            resident_window=window.record,bank_proof=dict(mode='fresh',phase_begin=0,phase_end=maximum))
        cap['sha256']=hashlib.sha256(json.dumps(cap,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        report=dict(schema='cat-fast-pilot-supervision/1',pid=123,exitCode=0,ownedJobCloseCompleted=True,
            error=None,cleanupErrors=[],state='EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED',reason=None,
            bankWriter=True,workerRuntime='blender',blenderThreads=2,hardJobCommitLimitBytes=subject.ADAPTIVE_EXPORT_JOB_BYTES,
            workEnvelope=dict(stage='adaptive-export-phase'),bankCapabilityBeforeStart=cap,
            startToken=dict(bankCapabilitySha256=cap['sha256']),
            argv=['blender','--python',str(subject.WORKER),'--','--source-ref','a'*40,'--bank',str(self.base.bank),
                '--action','mace_rest','--max-phases',str(maximum),'--out',str(attempt),
                '--cooperative-memory','--resident-phase-commits'],
            sources=[driver.pin(p)for p in (subject.WORKER,FAST/'supervise.py')])
        if yielded:
            ack=dict(session='b'*32,pid=123,checkpoint=driver.pin(folder/'progress.json'),
                cleanup_report=dict(complete=True,remaining_owned_resources=0,errors=[]))
            driver.save(entry.outputs/'MEMORY_QUIESCED.json',ack)
            report.update(state='YIELDED_FOR_MEMORY',reason='adaptive-memory-yield',adaptiveYielded=True,
                adaptiveMemory=dict(session='b'*32,acknowledgment=ack,
                    acknowledgmentSha256=driver.sha(entry.outputs/'MEMORY_QUIESCED.json')))
        sup=entry.outputs/'SUPERVISION.json';driver.save(sup,report)
        return NS(entry=entry,attempt=attempt,folder=folder,window=window,sup=sup,report=report,progress=progress)

    def mint(self,f,name='CLOSED.json'):
        return subject.ClosedFastCheckpoint.mint(self.base.root/name,bank=self.base.bank,action='mace_rest',
            source_ref='a'*40,supervision=f.sup,verify_source=self.source,resident_window=f.window)

    def load(self,proof,window):
        return subject.ClosedFastCheckpoint.load(proof,bank=self.base.bank,action='mace_rest',source_ref='a'*40,
            verify_source=self.source,resident_window=window)

    def test_default_still_onephase_cooperative_and_resident_window_exact_bounded(self):
        ordinary=self.base.capability();self.assertIsNone(ordinary.resident_window)
        self.assertNotIn('--resident-phase-commits',ordinary.args)
        with self.assertRaisesRegex(ValueError,'exactly one phase'):
            self.base.capability(cooperative_memory=True,max_phases=2)
        cap=self.base.capability(cooperative_memory=True,max_phases=2,resident_window=self.window())
        self.assertEqual(cap.args[-2:],('--cooperative-memory','--resident-phase-commits'))
        self.assertEqual(cap.resident_window.record,dict(action='mace_rest',maxPhases=2))
        self.assertEqual(self.window(driver.COUNTS['mace_rest']).max_phases,driver.COUNTS['mace_rest'])
        for value in (0,True,driver.COUNTS['mace_rest']+1):
            with self.subTest(value=value),self.assertRaises(ValueError):self.window(value)
        with self.assertRaises(ValueError):self.base.capability(max_phases=2,resident_window=self.window())
        with self.assertRaises(ValueError):
            self.base.capability(cooperative_memory=True,max_phases=True,resident_window=self.window(1))

    def test_resident_hold_window_and_canonical_arguments_are_rechecked(self):
        window=self.window();window.authorize(dict(residentWindow=window.record))
        self.assertEqual(window.authorize(dict(residentWindow=self.window(3).record)),self.window(3))
        for value in (None,dict(action='mace_rest',maxPhases=1),dict(action='lance_walk',maxPhases=2)):
            with self.subTest(value=value),self.assertRaises(ValueError):window.authorize(dict(residentWindow=value))
        with self.assertRaises(ValueError):self.window(1).authorize(dict(residentWindow=dict(action='mace_rest',maxPhases=True)))
        with self.assertRaises(ValueError):window.authorize(dict(residentWindow=dict(window.record,extra=True)))
        cap=self.base.capability(cooperative_memory=True,max_phases=2,resident_window=window)
        envelope=NS(profile=NS(schema='cat-adaptive-export-phase-work-envelope/1'),validate_pilot=lambda *a,**k:None)
        with patch.object(subject.resource_safety,'require_released_hold',return_value=dict(residentWindow=window.record)),\
             patch.object(subject.resource_safety,'load_work_envelope',return_value=envelope):
            body=cap.validate(self.base.run,subject.WORKER,cap.args,subject.ADAPTIVE_EXPORT_JOB_BYTES,30.)
            self.assertEqual(body['resident_window'],window.record)
            cap.resident_window=self.window(3)
            with self.assertRaises(ValueError):cap.validate(self.base.run,subject.WORKER,cap.args,subject.ADAPTIVE_EXPORT_JOB_BYTES,30.)
        self.assertEqual(self.base.boundary.spawned,0)

    def test_true_two_phase_end_mints_only_after_process_and_job_closure(self):
        f=self.closed();proof=self.mint(f);value=self.load(proof,f.window)
        self.assertEqual((value.done,value.mode),(2,'resident-closed-window'))
        body=driver.pinned(proof);end=driver.pinned(body['completion'])
        self.assertEqual((end['phase_begin'],end['phase_end']),(0,2))
        self.assertEqual(body['resident_window'],f.window.record)
        self.assertEqual(value.prefixes,f.progress['prefixes'])
        with self.assertRaisesRegex(ValueError,'resident proof acceptance'):self.load(proof,None)
        with self.assertRaises(ValueError):self.load(proof,self.window(1))
        self.assertEqual(self.load(proof,self.window(3)).done,2)

    def test_provisional_receipts_cannot_replace_missing_end_or_os_closure(self):
        f=self.closed();original=driver.read(f.sup)
        for i,changes in enumerate((dict(ownedJobCloseCompleted=False),dict(exitCode=None),
                                   dict(state='STOPPED_BY_GUARD',reason='adaptive-critical: pressure'))):
            driver.save(f.sup,dict(original,**changes))
            with self.subTest(changes=changes),self.assertRaises(ValueError):self.mint(f,str(i)+'.json')
            self.assertFalse((self.base.root/(str(i)+'.json')).exists())
        driver.save(f.sup,original);(f.attempt/'END.json').unlink()
        with self.assertRaises(OSError):self.mint(f)
        self.assertFalse((self.base.root/'CLOSED.json').exists())

    def test_partial_window_cannot_claim_natural_completion_without_yield_ack(self):
        f=self.closed(done=1,maximum=2,yielded=False)
        with self.assertRaisesRegex(ValueError,'whole requested window'):self.mint(f)
        self.assertFalse((self.base.root/'CLOSED.json').exists())

    def test_positive_yield_credits_only_closed_prefix_and_writer_alone_trims_tails(self):
        f=self.closed(done=1,maximum=2,yielded=True)
        data=next(f.folder.glob('*.bin.partial'));index=data.with_name(data.name[:-len('.bin.partial')]+'.idx.partial')
        with data.open('ab')as stream:stream.write(b'partial phase2 payload')
        with index.open('ab')as stream:stream.write(b'partial phase2 index')
        before=(data.read_bytes(),index.read_bytes());proof=self.mint(f);sealed=self.load(proof,f.window)
        self.assertEqual(sealed.done,1);self.assertEqual((data.read_bytes(),index.read_bytes()),before)
        key=data.name[:-len('.bin.partial')];writer=actions.Writer(f.folder,key,8);writer.close()
        self.assertEqual(data.stat().st_size,sealed.prefixes[key]['data_bytes']);self.assertEqual(index.stat().st_size,8*44)
        ack=driver.read(f.entry.outputs/'MEMORY_QUIESCED.json');ack['checkpoint']=None
        driver.save(f.entry.outputs/'MEMORY_QUIESCED.json',ack)
        with self.assertRaisesRegex(ValueError,'cleanup acknowledgment'):self.load(proof,f.window)

    def test_changed_begin_or_provisional_packet_prefix_refuses_without_credit(self):
        f=self.closed();original=driver.read(f.attempt/'END.json')
        changed=dict(original,phase_begin=1,requested_window_complete=False);driver.save(f.attempt/'END.json',changed)
        progress=driver.read(f.folder/'progress.json');progress['fast_completion']=driver.pin(f.attempt/'END.json')
        driver.save(f.folder/'progress.json',progress)
        with self.assertRaisesRegex(ValueError,'preSTART capability'):self.mint(f)
        driver.save(f.attempt/'END.json',original)
        record=original['provisional_phases'][0];row=driver.pinned(record)
        key=next(iter(row['prefixes']));row['prefixes'][key]['data_bytes']+=1;driver.save(record['path'],row)
        original['provisional_phases'][0]=driver.pin(record['path']);driver.save(f.attempt/'END.json',original)
        progress['fast_completion']=driver.pin(f.attempt/'END.json');driver.save(f.folder/'progress.json',progress)
        with self.assertRaisesRegex(ValueError,'provisional observation'):self.mint(f)
        self.assertFalse((self.base.root/'CLOSED.json').exists())


if __name__=='__main__':unittest.main()
