"""Actual action lifecycle/Writer/phase integration with explicit fake native IO.

No Blender, GPU, shadow child, original bank or installed game is opened. The
source authority callback and renderer/service are substitutes; two tests use
the actual PhaseExporter/codec/spool and canonical frozen Writer unchanged.
"""
import ast
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import action_export as subject
import test_phase_export as native

writer_tree=ast.parse(native.FROZEN.read_bytes())
writer_node=next(node for node in writer_tree.body if isinstance(node,ast.ClassDef) and node.name=='Writer')
namespace=dict(struct=struct,hashlib=hashlib,sha=subject.sha)
exec(compile(ast.Module(body=[writer_node],type_ignores=[]),str(native.FROZEN),'exec'),namespace)
Writer=namespace['Writer']
CATALOG=subject.read(subject.FROZEN/'inputs.json')
KEYS=(*native.KEYS,*native.SHADOWS)


class FinitePhase:
    """Small substitute for native rendering; real canonical Writer remains."""
    def __init__(self,capture,writers,shadow,directory):
        self.capture,self.writers=capture,writers
    def export_phase(self,phase,frame):
        self.capture.snapshot(frame);records=[]
        for key,writer in self.writers.items():
            for face in range(8):
                packet=(b'CSH1' if key.startswith('shadow_') else b'CLY1')+struct.pack('<3I',phase,frame,face)
                writer.add(phase*8+face,packet)
                records.append(dict(key=key,face=face,bytes=len(packet),sha256=hashlib.sha256(packet).hexdigest()))
            writer.flush()
        return dict(phase=phase,source_frame=frame,render_packets=592,shadow_packets=48,
                    writers_flushed=True,records=records,spool_sha256='0'*64)


class Tests(unittest.TestCase):
    def setUp(self):
        parent=subject.NATIVE/'action_driver_tests';parent.mkdir(exist_ok=True)
        temporary=tempfile.TemporaryDirectory(dir=parent);self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name).resolve();self.bank=self.root/'bank';self.source=self.root/'protected-source'
        parent=subject.FAST/'action_driver_source/tests';parent.mkdir(parents=True,exist_ok=True)
        temporary=tempfile.TemporaryDirectory(dir=parent);self.addCleanup(temporary.cleanup)
        self.outputs=Path(temporary.name).resolve();self.serial=0
        self.catalog=copy.deepcopy(CATALOG);self.item=subject.catalog_action(self.catalog,'mace_rest')
        self.provenance=dict(source_ref='1'*40,source_files={'test-only-authority':dict(bytes=1,sha256='0'*64)})
        self.captures,self.clients,self.stages=[],[],[]
        self.writer_calls=0
        self.patches=patch.dict(sys.modules,{'hybrid_batch':native.hybrid,'mathutils':NS(Matrix=native.Matrix)})
        self.patches.start();self.addCleanup(self.patches.stop)

    def recipe(self):
        return dict(producer_commit=subject.CORE,action=self.item,input_catalog_sha256='f'*64,
                    recipe_sha256={'synthetic-authority.py':'e'*64})

    def capture(self,item):
        capture=native.Capture()
        capture.verify=lambda:dict(source=item,**{subject.GUARD:True},maximum_snapshot_error_m=0.,
                                   native_canvas=dict(width=8,height=8,pivot_px=[4,4]))
        self.captures.append(capture);return capture

    def client(self):
        client=native.Client();self.clients.append(client);return client

    def writer(self,*args):
        self.writer_calls+=1;return Writer(*args)

    def exporter(self,*,phase_factory=FinitePhase,verify=None,bank=None):
        self.serial+=1
        return subject.ActionExporter(self.catalog,self.item['action'],bank or self.bank,
            self.outputs/('attempt_'+str(self.serial)),self.recipe(),self.provenance,KEYS,
            capture_factory=self.capture,writer_factory=self.writer,shadow_factory=self.client,
            phase_factory=phase_factory,verify_inputs=verify or self.stages.append)

    @property
    def folder(self):return self.bank/self.item['action']

    def progress(self):return subject.read(self.folder/'progress.json')

    def assert_closed(self):
        self.assertTrue(all(c.closed for c in self.captures));self.assertTrue(all(c.closed for c in self.clients))
        self.assertFalse((self.bank/'LOW_MEMORY_WRITER_LOCK.json').exists())

    def test_real_phase_exporter_and_writer_retain_full80streams_and_nonunit_source_frames(self):
        result=self.exporter(phase_factory=native.PhaseExporter).run(2)
        self.assertTrue(result['complete']);self.assertEqual(self.captures[0].snapshots,[0,2])
        progress=self.progress();self.assertEqual(progress['phases_done'],2)
        self.assertEqual(set(progress['prefixes']),set(KEYS))
        self.assertTrue(all(row['slots']==16 for row in progress['prefixes'].values()))
        self.assertEqual(progress['producer_commit'],'1'*40)
        self.assertNotEqual(progress['producer_commit'],subject.CORE)
        self.assertFalse(progress['quality_equivalence_verified']);self.assertFalse(progress['full45minute_qualified'])
        self.assertEqual(self.stages,['before-construction','after-construction','before-close','final-close'])
        self.assert_closed()

    def test_resume_real_phase_exporter_preserves_committed_prefix_and_trims_only_uncheckpointed_tail(self):
        self.exporter(phase_factory=native.PhaseExporter).run(1)
        prefixes={p.name:p.read_bytes() for p in self.folder.glob('*.partial')}
        data=self.folder/(KEYS[0]+'.bin.partial');index=self.folder/(KEYS[0]+'.idx.partial')
        with data.open('ab') as f:f.write(b'uncheckpointed-data')
        with index.open('ab') as f:f.write(b'uncheckpointed-index')
        second=self.exporter(phase_factory=native.PhaseExporter);second.run(1)
        for name,raw in prefixes.items():self.assertEqual((self.folder/name).read_bytes()[:len(raw)],raw)
        self.assertEqual(self.captures[-1].snapshots,[2]);self.assertEqual(self.progress()['phases_done'],2)
        tails=subject.read(second.attempt/'TAILS.json')['tails']
        self.assertEqual(tails[0]['discarded_data_bytes'],len(b'uncheckpointed-data'))
        self.assertEqual(tails[0]['discarded_index_bytes'],len(b'uncheckpointed-index'))
        self.assert_closed()

    def test_phase_two_failure_does_not_publish_phase_one_of_uncommitted_window(self):
        self.exporter().run(1);before=subject.pin(self.folder/'progress.json')
        class FailSecond(FinitePhase):
            def export_phase(instance,phase,frame):
                if phase==2:
                    instance.writers[KEYS[0]].add(phase*8,b'CLY1'+bytes(12))
                    raise RuntimeError('Synthetic second-phase interruption')
                return super().export_phase(phase,frame)
        with self.assertRaisesRegex(RuntimeError,'second-phase interruption'):
            self.exporter(phase_factory=FailSecond).run(2)
        self.assertEqual(subject.pin(self.folder/'progress.json'),before)
        self.exporter().run(1);self.assertEqual(self.progress()['phases_done'],2)
        self.assert_closed()

    def test_written_packet_corruption_refuses_checkpoint(self):
        class Corrupt(FinitePhase):
            def export_phase(instance,phase,frame):
                result=super().export_phase(phase,frame)
                with instance.writers[KEYS[0]].path.open('r+b') as f:f.seek(4);f.write(b'\xff')
                return result
        with self.assertRaisesRegex(RuntimeError,'Written native packet'):
            self.exporter(phase_factory=Corrupt).run(1)
        self.assertFalse((self.folder/'progress.json').exists());self.assert_closed()

    def test_changed_fast_retained_index_refuses_before_opening_writers(self):
        self.exporter().run(1);calls=self.writer_calls
        index=self.folder/(KEYS[0]+'.idx.partial')
        with index.open('r+b') as f:f.seek(12);f.write(bytes(32))
        with self.assertRaisesRegex(RuntimeError,'fingerprint changed'):self.exporter().run(1)
        self.assertEqual(self.writer_calls,calls);self.assertEqual(self.progress()['phases_done'],1)
        self.assert_closed()

    def test_changed_fast_source_authority_refuses_before_writer_mutation(self):
        self.exporter().run(1);before=subject.pin(self.folder/'progress.json');calls=self.writer_calls
        self.provenance=dict(source_ref='2'*40,source_files={'different-source':dict(bytes=2,sha256='a'*64)})
        with self.assertRaisesRegex(RuntimeError,'helper bytes changed'):self.exporter().run(1)
        self.assertEqual(self.writer_calls,calls);self.assertEqual(subject.pin(self.folder/'progress.json'),before)
        self.assert_closed()

    def test_capture_factory_cannot_mutate_canonical_source_frame_authority(self):
        exporter=self.exporter()
        def changed_capture(item):
            item['frames'][0]=99
            return self.capture(item)
        exporter.capture_factory=changed_capture
        with self.assertRaisesRegex(RuntimeError,'source/pose preservation failed'):exporter.run(1)
        self.assertEqual(exporter.item['frames'][0],0)
        self.assertEqual(self.writer_calls,0);self.assertFalse((self.folder/'progress.json').exists())
        self.assert_closed()

    def test_protected_metadata_pin_failure_releases_owned_lock_and_allows_retry(self):
        self.bank.mkdir();protected=self.bank/'execution_policy_ledger.json'
        protected.write_bytes(b'protected original ledger\n');before=protected.read_bytes()
        original_pin=subject.pin;failure=OSError('Synthetic protected metadata read failure')
        def unreadable(path):
            if Path(path)==protected:raise failure
            return original_pin(path)
        exporter=self.exporter()
        with patch.object(subject,'pin',side_effect=unreadable),self.assertRaises(OSError) as caught:
            exporter.run(1)
        self.assertIs(caught.exception,failure)
        self.assertEqual(protected.read_bytes(),before)
        self.assertEqual(self.writer_calls,0);self.assertEqual(self.captures,[]);self.assertEqual(self.clients,[])
        self.assertFalse((self.folder/'progress.json').exists());self.assert_closed()
        end=subject.read(exporter.attempt/'END.json')
        self.assertFalse(end['complete']);self.assertEqual(end['error'],repr(failure))
        self.assertIsInstance(end['cleanup_errors'],list)
        self.assertTrue(self.exporter().run(1)['complete'])
        self.assertEqual(protected.read_bytes(),before);self.assert_closed()

    def test_foreign_lock_is_never_released_or_overwritten(self):
        self.bank.mkdir();lock=self.bank/'LOW_MEMORY_WRITER_LOCK.json';lock.write_bytes(b'foreign-live-owner\n')
        with self.assertRaises(FileExistsError):self.exporter().run(1)
        self.assertEqual(lock.read_bytes(),b'foreign-live-owner\n');self.assertEqual(self.writer_calls,0)

    def test_incomplete_finalization_refuses_before_writer_open(self):
        self.folder.mkdir(parents=True);(self.folder/(KEYS[0]+'.bin')).write_bytes(b'partial finalization')
        with self.assertRaisesRegex(RuntimeError,'Finalized native files'):self.exporter().run(1)
        self.assertEqual(self.writer_calls,0);self.assert_closed()

    def test_guard_or_cleanup_failure_never_publishes_window(self):
        def reject(stage):
            if stage=='before-close':raise RuntimeError('Synthetic source guard failure')
        with self.assertRaisesRegex(RuntimeError,'source guard failure'):self.exporter(verify=reject).run(1)
        self.assertFalse((self.folder/'progress.json').exists());self.assert_closed()

    def test_cleanup_failure_releases_only_owned_lock_and_keeps_prior_checkpoint(self):
        self.exporter().run(1);before=subject.pin(self.folder/'progress.json')
        def client():
            value=self.client()
            def close():value.closed=True;raise RuntimeError('Synthetic cleanup refusal')
            value.close=close;return value
        exporter=self.exporter();exporter.shadow_factory=client
        with self.assertRaisesRegex(RuntimeError,'cleanup/input verification failed'):exporter.run(1)
        self.assertEqual(subject.pin(self.folder/'progress.json'),before);self.assert_closed()

    def seed_original_copy(self,phases):
        source=self.source/self.item['action'];source.mkdir(parents=True)
        writers={key:Writer(source,key,0) for key in KEYS}
        capture=self.capture(self.item);client=self.client();phase=FinitePhase(capture,writers,client,source/'spool')
        for p in range(phases):phase.export_phase(p,self.item['frames'][p])
        for writer in writers.values():writer.close()
        capture.close();client.close()
        subject.save(source/'recipe.json',self.recipe())
        subject.save(source/'progress.json',dict(action=self.item['action'],phases_done=phases,producer_commit=subject.CORE))
        shutil.copytree(source,self.folder)
        copied=dict(schema='cat-fast-verified-prefix-copy/1',source_bank=str(self.source),destination_bank=str(self.bank),
            action=self.item['action'],phases_done=phases,source_progress=subject.pin(source/'progress.json'),
            source_recipe=subject.pin(source/'recipe.json'),prefixes=subject.prefix_state(source,KEYS,phases*8))
        path=self.outputs/'verified-copy.json';subject.save(path,copied)
        self.provenance['original_prefix_copy']=subject.pin(path)

    def test_verified_separate_original_copy_can_close_last_native_phase_without_mutating_source(self):
        self.item=subject.catalog_action(self.catalog,'mace_melee');self.seed_original_copy(35)
        before={p.name:subject.sha(p) for p in (self.source/self.item['action']).iterdir() if p.is_file()}
        with patch.object(subject,'PROTECTED_BANK',self.source):result=self.exporter().run(1)
        self.assertTrue(result['complete']);self.assertEqual(self.progress()['phases_done'],36)
        receipt=subject.read(self.folder/'receipt.json');self.assertEqual(len(receipt['banks']),80)
        self.assertEqual(receipt['status'],'CLOSED_FAST_ACTION_QUALITY_AND_RELEASE_PENDING')
        for row in receipt['banks']:
            data=self.folder/row['file'];self.assertEqual(subject.sha(data),row['sha256'])
            with data.with_name(data.name+'.idx').open('rb') as f:self.assertEqual(struct.unpack('<4sI',f.read(8)),(b'CIX1',288))
        self.assertEqual(before,{p.name:subject.sha(p) for p in (self.source/self.item['action']).iterdir() if p.is_file()})
        self.assert_closed()

    def test_fast_destination_recipe_rejects_actual_old_exporter_recipe_check_and_preserves_original_bytes(self):
        self.seed_original_copy(1)
        original=(self.source/self.item['action']/'recipe.json').read_bytes()
        with patch.object(subject,'PROTECTED_BANK',self.source):self.exporter().run(1)
        wrapped=subject.read(self.folder/'recipe.json')
        self.assertEqual(wrapped['schema'],'cat-fast-destination-recipe/1')
        self.assertEqual(Path(wrapped['frozen_recipe']['path']).read_bytes(),original)
        self.assertEqual(wrapped['frozen_recipe']['sha256'],hashlib.sha256(original).hexdigest())
        # Execute the actual old production recipe assertion, without loading
        # its renderer or importing any source asset modules.
        main=next(n for n in writer_tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
        check=next(n for n in main.body if isinstance(n,ast.If) and isinstance(n.test,ast.Call)
                   and isinstance(n.test.func,ast.Attribute) and n.test.func.attr=='exists'
                   and any(isinstance(x,ast.Constant) and x.value=='recipe.json' for x in ast.walk(n.test)))
        with self.assertRaisesRegex(AssertionError,'Changed producer cannot resume old packets'):
            exec(compile(ast.Module(body=[check],type_ignores=[]),str(native.FROZEN),'exec'),
                 dict(O=self.folder,n=NS(read=subject.read),frozen=self.recipe()))
        self.assertEqual((self.source/self.item['action']/'recipe.json').read_bytes(),original)
        self.assert_closed()

    def test_original_checkpoint_without_verified_copy_manifest_refuses(self):
        self.seed_original_copy(1);self.provenance.pop('original_prefix_copy')
        with self.assertRaisesRegex(RuntimeError,'explicit verified separate copy'):self.exporter().run(1)
        self.assertEqual(self.writer_calls,0);self.assert_closed()

    def test_hardlinked_mutable_partial_is_refused_before_writer_open(self):
        self.exporter().run(1);calls=self.writer_calls
        data=self.folder/(KEYS[0]+'.bin.partial');link=self.root/'shared-link';os.link(data,link)
        with self.assertRaisesRegex(RuntimeError,'hardlinked'):self.exporter().run(1)
        self.assertEqual(self.writer_calls,calls);link.unlink();self.assert_closed()

    def test_original_production_bank_is_read_only_even_with_native_prefix_recipe(self):
        with self.assertRaisesRegex(RuntimeError,'original233-pose bank is read-only'):
            self.exporter(bank=subject.PROTECTED_BANK)
        self.assertEqual(self.writer_calls,0)

    def test_scratch_never_writes_into_protected_original_bank(self):
        with self.assertRaisesRegex(RuntimeError,'scratch outside protected banks'):
            subject.validate_scratch(subject.PROTECTED_BANK/'new-scratch',self.bank)
        self.assertEqual(subject.validate_scratch(self.root/'fresh-scratch',self.bank),self.root/'fresh-scratch')

    def test_action_folder_resolving_outside_selected_bank_is_refused(self):
        # Explicit filesystem-resolution seam; no junction privilege is needed.
        resolve=Path.resolve
        alias=self.bank/self.item['action']
        def escaped(path,*args,**kwargs):
            return self.source if path==alias else resolve(path,*args,**kwargs)
        with patch.object(Path,'resolve',new=escaped),self.assertRaisesRegex(RuntimeError,'Action folder must resolve'):
            self.exporter()
        self.assertEqual(self.writer_calls,0)

    def test_canonical_catalog_and_finite_window_refuse_case_or_phase_cuts(self):
        broken=copy.deepcopy(self.catalog);broken['actions'][0]['frames'].pop()
        with self.assertRaisesRegex(RuntimeError,'ordered frozen source frames'):
            subject.catalog_action(broken,self.item['action'])
        for count in [0,5,True,None]:
            with self.subTest(count=count),self.assertRaisesRegex(RuntimeError,'Finite action-bounded resident or original1..4-phase'):
                self.exporter().run(count)
        self.assertFalse(self.bank.exists())

    def test_cli_start_gate_precedes_asset_import_or_driver_construction(self):
        args=[]
        for key in ('start-token','bank','out','scratch','cache','dll','build-manifest','python'):
            args+=['--'+key,str(self.outputs/key)]
        args+=['--source-ref','1'*40,'--action','mace_rest','--max-phases','1']
        gate=NS(await_start=lambda path:(_ for _ in ()).throw(RuntimeError('Synthetic START withheld')))
        with patch.dict(sys.modules,{'material_probe':gate}),patch.object(subject,'ActionExporter') as action, \
             self.assertRaisesRegex(RuntimeError,'START withheld'):
            subject.main(args)
        action.assert_not_called()
        self.assertFalse(self.bank.exists())


if __name__=='__main__':unittest.main()
