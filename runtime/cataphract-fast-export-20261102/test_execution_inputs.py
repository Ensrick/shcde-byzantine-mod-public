"""Execution closure gates with owned tiny files; no Blender or art loading."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

from git_batch_reader import GitBatchReader

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
REF='a7c1d4a49af4a419922886d77060a448502e52bf'


def load(name,file):
    spec=importlib.util.spec_from_file_location(name,HERE/file)
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module
    spec.loader.exec_module(module);return module


subject=load('execution_inputs_tested','execution_inputs.py')
worker=load('execution_inventory_wiring','shield_inventory.py')


class InputTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory(prefix='execution inputs ')
        self.root=Path(self.directory.name);self.blobs={};self.reads=[]
        for item in subject.INPUTS:
            raw=('owned '+item.path+'\n').encode();self.write(item.path,raw);self.blobs[item.path]=raw
    def tearDown(self):self.directory.cleanup()
    def write(self,name,data):
        path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    def blob(self,root,ref,path):
        self.assertEqual(root,self.root.resolve());self.assertEqual(ref,REF)
        self.reads.append(path);return self.blobs[path]
    def capture(self,action='lance_walk'):
        return subject.ExecutionInputs(self.root,REF,action,blob_reader=self.blob)

    def test_exact11_explicit_inputs_and_action_scopes(self):
        self.assertEqual(len(subject.INPUTS),11)
        self.assertEqual(len({i.path for i in subject.INPUTS}),11)
        walk=self.capture();death=self.capture('mace_death')
        for receipt,excluded in [(walk.receipt(),'shared_shield_drop_r72/scene_receipt.json'),
                                 (death.receipt(),'shield_forearm_fit_r105/fit_c_receipt.json')]:
            self.assertEqual(len(receipt['files']),10)
            self.assertTrue(receipt['excluded'][0]['path'].endswith(excluded))
            self.assertFalse(any(row['path'].endswith(excluded) for row in receipt['files']))
        self.assertEqual(sum(i.purpose=='render-helper-import' for i in subject.INPUTS),4)
        self.assertEqual(sum(i.purpose.startswith('late-constructor') for i in subject.INPUTS),2)

    def test_crlf_canonical_match_raw_and_normalized_hashes_and_owned_receipts(self):
        path=subject.INPUTS[0].path;self.write(path,self.blobs[path].replace(b'\n',b'\r\n'))
        manifest=self.capture();row=manifest.receipt()['files'][0]
        self.assertNotEqual(row['raw_sha256'],row['normalized_sha256'])
        self.assertEqual(row['normalized_sha256'],row['committed_normalized_sha256'])
        self.assertEqual(manifest.verify('after_constructor')['files'][0]['raw_sha256'],row['raw_sha256'])
        receipt=manifest.receipt();receipt['files'][0]['bytes']=0
        self.assertNotEqual(manifest.receipt()['files'][0]['bytes'],0)
        self.assertFalse(manifest.receipt()['prepared_reference_cache_changed'])
        self.assertFalse(manifest.receipt()['existing_action_library_guards_changed'])

    def test_missing_dirty_and_changed_between_bookends_refuse_with_path(self):
        path=subject.INPUTS[0].path
        self.write(path,b'dirty semantic content')
        with self.assertRaisesRegex(subject.ExecutionInputError,'differs from committed.*shield_exception'):
            self.capture()
        self.write(path,self.blobs[path]);manifest=self.capture();(self.root/path).unlink()
        with self.assertRaisesRegex(subject.ExecutionInputError,'unavailable.*shield_exception'):
            manifest.verify('after_constructor')
        self.assertEqual(manifest.receipt()['last_failure']['stage'],'after_constructor')
        self.write(path,self.blobs[path]);manifest=self.capture()
        self.write(path,self.blobs[path].replace(b'\n',b'\r\n'))
        with self.assertRaisesRegex(subject.ExecutionInputError,'changed since pre-import'):
            manifest.verify('final_bookend')
        failure=manifest.receipt()['last_failure']
        self.assertNotEqual(failure['expected']['raw_sha256'],failure['observed']['raw_sha256'])
        self.assertEqual(failure['expected']['normalized_sha256'],failure['observed']['normalized_sha256'])

    def test_missing_excluded_dependency_not_consumed_on_wrong_action(self):
        death=next(i for i in subject.INPUTS if i.scope=='death-only');(self.root/death.path).unlink()
        self.capture('lance_walk')
        with self.assertRaisesRegex(subject.ExecutionInputError,'unavailable'):
            self.capture('lance_death')

    def test_paths_refs_scopes_and_size_limits(self):
        for path in ('../escape','/absolute','C:/absolute','a\\b','a/./b','a//b','a/../b','bad\x00path'):
            with self.subTest(path=path),self.assertRaises(ValueError):subject.logical_path(path)
        self.assertEqual(subject.logical_path('a custom folder/owned.json'),'a custom folder/owned.json')
        for ref in ('HEAD','a'*39,'a'*40+'; echo unsafe',None):
            with self.assertRaises(ValueError):subject.ExecutionInputs(self.root,ref,'lance_walk',blob_reader=self.blob)
        with self.assertRaises(ValueError):self.capture('../death')
        with self.assertRaises(ValueError):subject.Input('safe.json','unknown')
        path=subject.INPUTS[0].path;self.write(path,b'x'*(subject.MAX_FILE_BYTES+1))
        with self.assertRaisesRegex(subject.ExecutionInputError,'byte bound'):self.capture()

    def test_stable_read_refuses_concurrent_stat_change_and_bookend_population(self):
        path=self.root/subject.INPUTS[0].path;real=Path.stat;calls=[0]
        def stat(p,*args,**kwargs):
            value=real(p,*args,**kwargs)
            if p==path:
                calls[0]+=1
                if calls[0]==2:return NS(st_size=value.st_size,st_mtime_ns=value.st_mtime_ns+1,st_ino=value.st_ino)
            return value
        with patch.object(Path,'stat',stat):
            with self.assertRaisesRegex(subject.ExecutionInputError,'changed during read'):self.capture()
        manifest=self.capture()
        for i in range(8):manifest.verify('bounded'+str(i))
        with self.assertRaisesRegex(subject.ExecutionInputError,'population'):manifest.verify('ninth')

    def test_git_immutable_blob_bound_and_missing_commit_message(self):
        with patch.object(subprocess,'check_output',side_effect=[str(subject.MAX_FILE_BYTES+1).encode()]) as call:
            with self.assertRaisesRegex(subject.ExecutionInputError,'Committed.*byte bound'):
                subject.git_blob(self.root,REF,'safe.json')
            self.assertEqual(call.call_count,1)
        failure=subprocess.CalledProcessError(128,['git'],stderr=b'missing')
        with patch.object(subprocess,'check_output',side_effect=failure):
            with self.assertRaisesRegex(subject.ExecutionInputError,'missing from committed.*safe.json'):
                subject.git_blob(self.root,REF,'safe.json')


class WiringTests(unittest.TestCase):
    def test_actual11_small_inputs_match_committed_source_without_loading_assets(self):
        source_ref=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()
        legacy=subject.ExecutionInputs(ROOT,source_ref,'lance_walk',blob_reader=subject.git_blob)
        with patch.object(subprocess,'Popen',wraps=subprocess.Popen) as process:
            manifest=subject.ExecutionInputs(ROOT,source_ref,'lance_walk',committed_reader=GitBatchReader)
        self.assertEqual([call.args[0][-1] for call in process.call_args_list],['--batch-check','--batch'])
        self.assertEqual(manifest.receipt()['files'],legacy.receipt()['files'])
        self.assertEqual(len(manifest.receipt()['files']),10)
        self.assertLess(sum(r['bytes'] for r in manifest.receipt()['files']),300_000)
        manifest.verify('offline_source_control')

    def test_manifest_precedes_bpy_selective_and_default_cache_path_stays_same(self):
        tree=ast.parse((HERE/'shield_inventory.py').read_text())
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
        calls=[n for n in ast.walk(main) if isinstance(n,ast.Call)]
        gate=next(n.lineno for n in calls if ast.unparse(n.func)=='ExecutionInputs')
        own_pin=next(n.lineno for n in calls if ast.unparse(n.func)=='subprocess.check_output')
        self.assertGreater(gate,own_pin)
        for n in ast.walk(main):
            if isinstance(n,ast.Import) and any(v.name in ('bpy','selective') for v in n.names):
                self.assertLess(gate,n.lineno)
        defaults=[ast.unparse(k.value) for n in calls for k in n.keywords if k.arg=='default']
        self.assertIn("ROOT / '_work/cataphract-fast-export-20261102/prepared/references.cpr'",defaults)

    def test_actual_prepared_reference_fingerprint_stays_identical(self):
        fixture=load('execution_refs_fixture','test_source_refs.py')
        case=fixture.DependencyTests('test_cold_then_hit_verifies_manifest_and_discovers_only_once');case.setUp()
        protected={name:(HERE/name).read_bytes() for name in ('source_refs.py','prepared_refs.py')}
        try:
            _,first=case.load();blobs={}
            for item in subject.INPUTS:
                raw=('execution '+item.path+'\n').encode();case.write(case.root/item.path,raw);blobs[item.path]=raw
            manifest=subject.ExecutionInputs(case.root,REF,'lance_walk',blob_reader=lambda r,s,p:blobs[p])
            manifest.verify('after_constructor')
            _,second=case.load()
            self.assertTrue(second['hit']);self.assertEqual(case.calls,1)
            self.assertEqual(first['dependency_sha256'],second['dependency_sha256'])
            self.assertEqual(protected,{name:(HERE/name).read_bytes() for name in protected})
        finally:case.tearDown()

    def test_constructor_execution_bookends_and_failure_context_preserve_primary(self):
        events=[]
        execution=NS(verify=lambda stage:events.append(stage),receipt=lambda:{'events':list(events)})
        context={'source_ref':'pinned'};capture=object()
        def construct():events.append('construct');return capture
        with tempfile.TemporaryDirectory() as root:
            self.assertIs(worker.construct_with_execution(root,execution,construct,context),capture)
            self.assertEqual(events,['construct','after_constructor'])
            self.assertEqual(context['execution_inputs']['events'],events)
        error=ValueError('primary constructor error')
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(ValueError) as caught:
                worker.construct_with_execution(root,execution,lambda:(_ for _ in ()).throw(error),context)
            self.assertIs(caught.exception,error)
            report=json.loads((Path(root)/'FAILURE.json').read_text())
            self.assertEqual(report['stage'],'constructor')
            self.assertEqual(report['source_context']['execution_inputs']['events'][-1],'constructor_error')

    def test_post_constructor_mismatch_records_actual_original_guard_and_bootstrap_errors(self):
        events=[]
        def verify(stage):
            events.append(stage)
            if stage=='after_constructor':raise ValueError('input changed')
        execution=NS(verify=verify,receipt=lambda:{'events':list(events)})
        capture=NS(verify=lambda:events.append('original_guard') or {'all_original_checks':True})
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaisesRegex(ValueError,'input changed'):
                worker.construct_with_execution(root,execution,lambda:capture,{})
            report=json.loads((Path(root)/'FAILURE.json').read_text())
            self.assertEqual(report['original_source_guard']['status'],'executed')
            self.assertTrue(report['original_source_guard']['result']['all_original_checks'])
        execution=NS(verify=lambda s:events.append(s),receipt=lambda:{'events':list(events)})
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaisesRegex(ImportError,'missing bootstrap helper'):
                worker.execution_attempt(root,execution,
                    lambda:(_ for _ in ()).throw(ImportError('missing bootstrap helper')),{},'bootstrap')
            report=json.loads((Path(root)/'FAILURE.json').read_text())
            self.assertEqual(report['stage'],'bootstrap')
            self.assertEqual(report['original_source_guard']['status'],'unavailable_no_completed_capture')
            self.assertIn('bootstrap_error',events)

    def test_preimport_primary_error_survives_failure_receipt_io_error(self):
        work=ROOT/'_work/cataphract-fast-export-20261102/execution-inputs-source'
        work.mkdir(parents=True,exist_ok=True)
        primary=ValueError('dirty execution input')
        fake_assembly=NS(await_budget=lambda p:4*1024**3,committed_sources=lambda ref:{})
        fake_execution=NS(ExecutionInputs=lambda *a:(_ for _ in ()).throw(primary))
        saved_path=list(sys.path)
        try:
            with tempfile.TemporaryDirectory(dir=work) as root:
                argv=['blender','--','--start-token',str(Path(root)/'token'),'--source-ref',REF,
                    '--out',str(Path(root)/'out'),'--scratch',str(ROOT/'_work/cataphract-full-variants-20261028/execution-inputs-unused')]
                def canonical(argv,**kwargs):
                    path=argv[-1].split(':',1)[1]
                    return (ROOT/path).read_bytes().replace(b'\r\n',b'\n')
                with patch.dict(sys.modules,assembly_probe=fake_assembly,execution_inputs=fake_execution),\
                        patch.object(sys,'argv',argv),patch.object(worker.subprocess,'check_output',canonical),\
                        patch.object(worker,'write_bounded',side_effect=OSError('receipt write failed')):
                    with self.assertRaises(ValueError) as caught:worker.main()
                self.assertIs(caught.exception,primary)
                self.assertTrue(any('receipt write failed' in note for note in primary.__notes__))
        finally:sys.path[:]=saved_path


if __name__=='__main__':unittest.main()
