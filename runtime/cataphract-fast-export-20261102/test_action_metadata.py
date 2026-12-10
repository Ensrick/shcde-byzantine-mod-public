"""W-only real action/Writer/metadata lifecycle; native IO is explicitly fake.

Original metadata qualification, header paths and scope restoration run. These
tests establish orchestration only, not native pixels, current RAM fit or speed.
"""
import ast
import builtins
from contextlib import nullcontext
import importlib.util
import json
import os
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace as NS
import unittest
from unittest.mock import patch

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'runtime/cataphract-fast-export-20261102/action_export.py').is_file())
FAST=ROOT/'runtime/cataphract-fast-export-20261102'
sys.path.insert(0,str(FAST))
import action_export as original
from git_batch_reader import GitBatchReader
import metadata_option
import test_action_export as actions
import test_action_shadow_preflight as preflight
import test_metadata_option as metadata_tests
import test_adaptive_action as adaptive

DIRECTORY=Path(__file__).resolve().parent
if DIRECTORY not in (FAST,ROOT/'_work/cataphract-fast-export-20261102/adaptive_metadata_source'):
    raise RuntimeError('Unrecognized candidate test location')
subject=ModuleType('candidate_metadata_action');subject.__file__=str(FAST/'action_export.py')
sys.modules[subject.__name__]=subject
exec(compile((DIRECTORY/'action_export.py').read_bytes(),subject.__file__,'exec'),subject.__dict__)


class Tests(unittest.TestCase):
    recipe=actions.Tests.recipe
    capture=actions.Tests.capture
    client=actions.Tests.client
    writer=actions.Tests.writer
    exporter=actions.Tests.exporter
    folder=actions.Tests.folder
    assert_closed=actions.Tests.assert_closed

    def setUp(self):
        actions.Tests.setUp(self,action_subject=subject)
        value=patch.object(actions,'subject',subject);value.start();self.addCleanup(value.stop)

    def option(self):
        path=metadata_tests.OptionTests.references(self,self.outputs)
        with patch.object(metadata_option.QualifiedMetadata,'from_oracle',return_value=metadata_tests.fixture_catalog()):
            return metadata_option.MetadataOption(path,work_root=self.outputs)

    def active(self,option):
        fixtures=metadata_tests.fixtures
        native=fixtures.fixtures.fixtures.native();Images=fixtures.fixtures.original.Images
        prior=native.sha_image,Images.image
        option.activate(native,Images,decoder=('fixture','build'),identity=lambda:1,
            native_path=native.sha_image.__code__.co_filename,image_path=Images.image.__code__.co_filename)
        return native,Images,prior

    def test_finish_after_original_closed_resources_and_final_inputs_before_credit(self):
        option=self.option();native,Images,prior=self.active(option)
        value=self.exporter();events=[];owner=self
        begin_report=dict(initial_image_count=3,packed_image_count=2,node_binding_trees=4,
            unknown_graphs=[],graph_inventory=dict(nodes=17),packed_payload_bytes_hashed=987654,
            seconds=12.375,scope='fixture once-only constructor inventory')
        class Finalizer(subject.MetadataFinalizer):
            def __call__(self):
                owner.assertEqual(owner.stages[-1],'final-close');owner.assert_closed_resources()
                owner.assertFalse((owner.folder/'progress.json').exists());events.append('metadata.finish')
                return super().__call__()
        class Bookend:
            def begin_bookend(self):
                events.append('images.begin');return begin_report
            def finish_bookend(self):
                owner.assertFalse(owner.captures[0].closed);events.append('images.finish')
                return dict(preserved=True)
        finalizer=Finalizer(option,self.outputs/'QUALIFIED_METADATA.json',images_factory=lambda cap:Bookend())
        value.metadata_finish=finalizer
        result=value.run(1)
        self.assertTrue(result['complete']);self.assertTrue(result['qualified_metadata']['scope']['helpers_restored'])
        self.assertEqual(events,['images.begin','images.finish','metadata.finish'])
        self.assertEqual((native.sha_image,Images.image),prior)
        self.assertEqual(subject.read(self.folder/'progress.json')['phases_done'],1)
        self.assertEqual(subject.MetadataFinalizer.__call__(finalizer),result['qualified_metadata'])
        self.assertEqual(len(option.bookends),2)
        self.assertIs(finalizer.image_begin_report,begin_report)
        self.assertIs(result['qualified_metadata_images_begin'],begin_report)
        self.assertEqual(subject.read(value.attempt/'END.json')['qualified_metadata_images_begin'],begin_report)
        baseline_bank=self.root/'baseline-bank'
        self.assertTrue(self.exporter(bank=baseline_bank).run(1)['complete'])
        baseline_folder=baseline_bank/self.item['action']
        self.assertEqual({p.name:p.read_bytes() for p in self.folder.glob('*.partial')},
                         {p.name:p.read_bytes() for p in baseline_folder.glob('*.partial')})

    def assert_closed_resources(self):
        self.assertTrue(all(c.closed for c in self.captures));self.assertTrue(all(c.closed for c in self.clients))

    def test_constructor_failure_restores_real_scope_without_progress(self):
        option=self.option();native,Images,prior=self.active(option)
        value=self.exporter();value.metadata_finish=subject.MetadataFinalizer(option,self.outputs/'metadata.json')
        value.capture_factory=lambda item:(_ for _ in ()).throw(RuntimeError('capture constructor failed'))
        with self.assertRaisesRegex(RuntimeError,'capture constructor failed'):value.run(1)
        self.assertEqual((native.sha_image,Images.image),prior);self.assertTrue(value.metadata_finish.finished)
        self.assertFalse((self.folder/'progress.json').exists());self.assert_closed()

    def test_changed_original_oracle_restores_helpers_and_withholds_progress(self):
        option=self.option();native,Images,prior=self.active(option)
        value=self.exporter();value.metadata_finish=subject.MetadataFinalizer(option,self.outputs/'metadata.json')
        path=next(iter(option.files));path.write_bytes(path.read_bytes()+b' ')
        with self.assertRaisesRegex(RuntimeError,'qualified_metadata'):value.run(1)
        self.assertEqual((native.sha_image,Images.image),prior)
        end=subject.read(value.attempt/'END.json');self.assertFalse(end['complete'])
        self.assertTrue(end['cleanup_errors']);self.assertFalse((self.folder/'progress.json').exists());self.assert_closed()

    def test_default_does_not_require_metadata_or_change_completion(self):
        with patch.object(metadata_option,'MetadataOption',side_effect=AssertionError('default must stay off')):
            result=self.exporter().run(1)
        self.assertTrue(result['complete']);self.assertNotIn('qualified_metadata',result)
        self.assertNotIn('qualified_metadata_images_begin',result)

    def test_legacy_metadata_without_image_factory_keeps_completion_and_result_shape(self):
        option=self.option();native,Images,prior=self.active(option)
        value=self.exporter();value.metadata_finish=subject.MetadataFinalizer(option,self.outputs/'metadata.json')
        result=value.run(1)
        self.assertTrue(result['complete']);self.assertNotIn('qualified_metadata_images_begin',result)
        self.assertIsNone(result['qualified_metadata_images'])
        self.assertEqual((native.sha_image,Images.image),prior);self.assert_closed()

    def test_image_bookend_failure_restores_helpers_but_withholds_credit(self):
        option=self.option();native,Images,prior=self.active(option)
        begin_report=dict(seconds=4.125,packed_payload_bytes_hashed=1234,graph_inventory=dict(nodes=6))
        manager=NS(begin_bookend=lambda:begin_report,finish_bookend=lambda:dict(preserved=False))
        value=self.exporter();value.metadata_finish=subject.MetadataFinalizer(option,self.outputs/'metadata.json',
            images_factory=lambda cap:manager)
        with self.assertRaisesRegex(RuntimeError,'qualified_metadata_images'):value.run(1)
        self.assertEqual((native.sha_image,Images.image),prior);self.assert_closed()
        self.assertFalse((self.folder/'progress.json').exists())
        end=subject.read(value.attempt/'END.json')
        self.assertFalse(end['complete']);self.assertEqual(end['qualified_metadata_images_begin'],begin_report)

    def test_actual_main_activation_argument_binding_and_primary_cleanup_failure(self):
        main=next(n for n in ast.parse((DIRECTORY/'action_export.py').read_bytes()).body
                  if isinstance(n,ast.FunctionDef) and n.name=='main')
        node=next(n for n in main.body if isinstance(n,ast.Try) and 'driver.run' in ast.unparse(n))
        image_class=object();native=object();calls=[]
        option=NS(activate=lambda *a,**k:calls.append((a,k)))
        def cleanup():calls.append('closed')
        namespace=dict(metadata_option=option,metadata_finish=cleanup,args=NS(max_phases=1),failure=None,
            driver=NS(run=lambda n:dict(complete=True)),sys=sys,Path=Path,FROZEN=subject.FROZEN,
            ROOT=ROOT,identity=lambda:1,bpy=NS(app=NS(version_string='4.4.0',build_hash=b'05377985c527')),need=subject.need)
        modules=dict(loadout=NS(__file__=str(subject.FROZEN/'loadout.py'),n=native),
            hybrid_batch=NS(staged=NS(efficient=NS(speed_capture=NS(cache=NS(Images=image_class))))))
        with patch.dict(sys.modules,modules):
            exec(compile(ast.Module(body=[node],type_ignores=[]),subject.__file__,'exec'),namespace)
        self.assertEqual(calls[0][0],(native,image_class));self.assertEqual(calls[0][1]['decoder'],('4.4.0',b'05377985c527'.hex()))
        self.assertEqual(calls[0][1]['native_path'],ROOT/'art/cataphract/review/relaxed_idle_r109/native.py')
        self.assertEqual(calls[0][1]['image_path'],subject.FROZEN/'image_reuse.py');self.assertEqual(calls[-1],'closed')
        namespace['driver']=NS(run=lambda n:(_ for _ in ()).throw(RuntimeError('primary failure')))
        namespace['metadata_finish']=lambda:(_ for _ in ()).throw(ValueError('cleanup failure'))
        with patch.dict(sys.modules,modules),self.assertRaises(BaseExceptionGroup) as raised:
            exec(compile(ast.Module(body=[node],type_ignores=[]),subject.__file__,'exec'),namespace)
        self.assertEqual([str(e) for e in raised.exception.exceptions],['primary failure','cleanup failure'])

    def test_hit_only_preparation_uses_one_validated_get_and_refuses_discovery(self):
        main=next(n for n in ast.parse((DIRECTORY/'action_export.py').read_bytes()).body
                  if isinstance(n,ast.FunctionDef) and n.name=='main')
        node=next(n for n in main.body if isinstance(n,ast.If) and 'metadata_option is not None' in ast.unparse(n.test)
                  and any(isinstance(x,ast.ImportFrom) and x.module=='view_probe' for x in n.body))
        calls=[];loadout=NS(sf=NS(Matrix=type('Matrix',(),{})))
        metadata=dict(sha256='a'*64,bytes=1,namespace='fixture',dependency_sha256='b'*64,
            dependency_manifest_sha256='c'*64,hit=True)
        def loader(*args,**kwargs):
            calls.append(kwargs);self.assertIn('discovery_context_factory',kwargs)
            with self.assertRaises(RuntimeError):kwargs['discovery_context_factory']()
            return {'refs':{'prepared':(1,2,3)},'donors':{}},dict(metadata)
        namespace=dict(args=NS(action_readback=False),metadata_option=object(),load_prepared=loader,
            cache=self.outputs/'cache',ROOT=ROOT,sys=sys,bpy=NS(data=NS(filepath='',scenes=[])),need=subject.need)
        with patch.dict(sys.modules,{'loadout':loadout}):
            exec(compile(ast.Module(body=[node],type_ignores=[]),subject.__file__,'exec'),namespace)
        self.assertEqual(len(calls),1);self.assertEqual(namespace['preparation']['validated_gets'],1)
        self.assertTrue(namespace['preparation']['cache']['hit'])
        self.assertNotIn('second',namespace['preparation']);self.assertNotIn('same_typed_values',namespace['preparation'])
        metadata['hit']=False
        with patch.dict(sys.modules,{'loadout':loadout}),self.assertRaisesRegex(RuntimeError,'cache hit'):
            exec(compile(ast.Module(body=[node],type_ignores=[]),subject.__file__,'exec'),namespace)


class MainTests(preflight.ShadowPreflightTests):
    # Run the maintained actual-main fake START/pre-actor boundary against W.
    def setUp(self):
        super().setUp(action_subject=subject)
        value=patch.object(preflight,'subject',subject);value.start();self.addCleanup(value.stop)

    def main(self):
        # Maintained fake preflight boundary, accepting the current real
        # authority's explicit action_readback keyword as well.
        owner=self;original_import=builtins.__import__
        class Client:
            @staticmethod
            def preflight_runtime(*args,**kwargs):
                owner.events.append('runtime');owner.preflight_args=args
                if owner.runtime_error is not None:raise owner.runtime_error
                return owner.proof
        def imported(name,*args,**kwargs):
            if name=='bpy':self.events.append('asset-import');raise preflight.AssetBoundary()
            return original_import(name,*args,**kwargs)
        def pin_sources(ref,paths):self.events.append('source-pins');self.paths.extend(paths);return {}
        def execution(*args, committed_reader):
            self.assertIs(committed_reader, GitBatchReader)
            self.events.append('execution')
            return NS()
        token=self.outputs/'start-token'
        constructor=metadata_option.MetadataOption
        def metadata_constructor(reference,*,work_root):
            # Preserve/observe the real main caller's canonical contract, then
            # inject only this test's already-admitted output authority.
            self.assertEqual(Path(work_root),subject.ROOT/'_work')
            return constructor(reference,work_root=self.fixture_output.work_root)
        metadata_boundary=(patch.object(metadata_option,'MetadataOption',new=metadata_constructor)
                           if self.fixture_output is not None else nullcontext())
        modules=dict(material_probe=NS(await_start=lambda path:self.events.append('START')),
            pressure_gate=NS(PressureGate=NS(from_start=lambda path:NS(token=token)),
                _read=lambda path:({'jobCommitLimitBytes':subject.ADAPTIVE_JOB_BYTES},'fake-start')),
            hybrid_batch_probe=NS(pin_sources=pin_sources,source_paths=lambda:[]),
            execution_inputs=NS(ExecutionInputs=execution),shadow_client=NS(ShadowClient=Client))
        with patch.dict(sys.modules,modules),patch.object(builtins,'__import__',imported),metadata_boundary, \
             patch.object(subject,'authorize_cooperative_memory',side_effect=lambda **kwargs:self.events.append('authority')):
            subject.main(self.cli())

    def test_invalid_oracle_refuses_before_runtime_or_actor(self):
        self.runtime_error=AssertionError('Invalid oracle must refuse before runtime')
        cli=self.cli
        self.cli=lambda:cli()+['--metadata-oracle',str(self.outputs/'missing'/'ORACLE.json')]
        with self.assertRaises(FileNotFoundError):self.main()
        self.assertNotIn('runtime',self.events);self.assertNotIn('asset-import',self.events)
        self.assertFalse((self.outputs/'out').exists())

    def test_prior_metadata_receipt_is_preserved_before_runtime_or_actor(self):
        oracle=metadata_tests.OptionTests.references(self,self.outputs)
        path=self.outputs/'QUALIFIED_METADATA.json';path.write_bytes(b'previous metadata proof')
        cli=self.cli;self.cli=lambda:cli()+['--metadata-oracle',str(oracle)]
        with patch.object(metadata_option.QualifiedMetadata,'from_oracle',return_value=metadata_tests.fixture_catalog()), \
             self.assertRaisesRegex(RuntimeError,'preserve prior proof'):
            self.main()
        self.assertEqual(path.read_bytes(),b'previous metadata proof')
        self.assertNotIn('runtime',self.events);self.assertNotIn('asset-import',self.events)
        self.assertFalse((self.outputs/'out').exists())


class AuthorityTests(unittest.TestCase):
    cli=adaptive.AdaptiveTests.cli

    def setUp(self):
        actions.Tests.setUp(self,action_subject=subject)
        self.oracle=metadata_tests.OptionTests.references(self,self.outputs)
        self.hold,self.calls,self.safety=adaptive.AdaptiveTests.factor_authority(self)
        self.pins=dict(metadataOracle=subject.pin(self.oracle),metadataResult=subject.pin(self.oracle.with_name('RESULT.json')))

    def test_exact_pins_bind_both_references_without_environment_or_hold_mutation(self):
        self.hold.update(self.pins);before=json.loads(json.dumps(self.hold))
        with patch.dict(os.environ,{'CYCLES_CONCURRENT_STATES_FACTOR':'0.25'}), \
             patch.dict(sys.modules,resource_safety=self.safety):
            environment=dict(os.environ)
            subject.authorize_cooperative_memory(metadata_oracle=self.oracle)
            self.assertEqual(dict(os.environ),environment)
        self.assertEqual(self.hold,before);self.assertEqual(len(self.calls),1)

    def test_missing_or_mismatched_mode_and_strict_pin_fields_refuse_before_START(self):
        cases=[(None,self.pins),(self.oracle,{}),(self.oracle,dict(metadataOracle=self.pins['metadataOracle'])),
               (None,dict(metadataOracle=None))]
        for field,value in (('path',str(self.oracle.with_name('wrong.json'))),('bytes',True),
                            ('bytes',16*1024**2+1),('sha256','0'*64),('extra',True)):
            row=dict(self.pins['metadataOracle']);row[field]=value
            cases.append((self.oracle,dict(self.pins,metadataOracle=row)))
        for selected,pins in cases:
            with self.subTest(selected=selected,pins=pins):
                self.hold.pop('metadataOracle',None);self.hold.pop('metadataResult',None);self.hold.update(pins)
                args=self.cli()+([] if selected is None else ['--metadata-oracle',str(selected)])
                with patch.dict(os.environ,{'CYCLES_CONCURRENT_STATES_FACTOR':'0.25'}), \
                     patch.dict(sys.modules,resource_safety=self.safety,
                         material_probe=NS(await_start=lambda path:self.fail('START must not run'))):
                    with self.assertRaisesRegex(RuntimeError,'metadata|Metadata'):subject.main(args)
        self.assertEqual(self.calls,[]);self.assertFalse(self.bank.exists())

    def test_both_pins_renew_after_START_before_pressure_gate_or_assets(self):
        for name in ('ORACLE.json','RESULT.json'):
            with self.subTest(name=name):
                path=self.oracle.with_name(name);raw=path.read_bytes();before=path.stat()
                self.hold.update(self.pins);self.calls.clear()
                def started(token):
                    path.write_bytes(raw.replace(b'"a"',b'"b"',1) if b'"a"' in raw else raw[:-1]+b' ')
                    os.utime(path,ns=(before.st_atime_ns,before.st_mtime_ns))
                with patch.dict(os.environ,{'CYCLES_CONCURRENT_STATES_FACTOR':'0.25'}), \
                     patch.dict(sys.modules,resource_safety=self.safety,material_probe=NS(await_start=started)):
                    with self.assertRaisesRegex(RuntimeError,'Metadata HOLD input'):subject.main(
                        self.cli()+['--metadata-oracle',str(self.oracle)])
                self.assertEqual(len(self.calls),1);self.assertFalse(self.bank.exists());path.write_bytes(raw)


if __name__=='__main__':unittest.main()
