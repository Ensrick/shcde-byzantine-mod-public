"""Small named-equivalence and default-OFF worker controls; no Blender."""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def load(name,file):
    spec=importlib.util.spec_from_file_location(name,HERE/file);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m


subject=load('image_metadata_probe_tested','image_metadata_probe.py')
fixtures=load('metadata_probe_fixtures','test_native_image_metadata.py')


def setup():
    native=fixtures.fixtures.fixtures.native();Images=fixtures.fixtures.original.Images
    a,b=fixtures.Image(pointer=1),fixtures.Image(pointer=2);a.name,b.name='A','B'
    cache=Images();cache.image(a);cache.image(b)
    rows={'1':{'name':'A'},'2':{'name':'B'}}
    oracle={'observation':dict(rows=rows,native_keys={str(p):{'native':subject.normalized_key(k)} for p,k in cache.keys.items()},
        canonical_bindings={'cache:1':1,'cache:2':1},source_hashes={'1':{'original_digest':native.sha_image(a)}})}
    reference=dict(source_guard={'original_checks':True},actual_native_bindings=[dict(material='PBR',node='Color',image=1)])
    x,y=fixtures.Image(pointer=101),fixtures.Image(pointer=102);x.name,y.name='A','B'
    actual=Images();material=NS(name='PBR',node_tree=NS(nodes=[]))
    def Full(item,scratch,*,prepared):
        actual.image(x);canonical=actual.image(y)
        material.node_tree.nodes=[NS(type='TEX_IMAGE',name='Color',image=canonical)]
        return NS(images=actual,materials={1:material},verify=lambda:dict(original_checks=True))
    return native,Images,x,y,Full,oracle,reference


class ProbeTests(unittest.TestCase):
    def test_named_keys_canonical_names_source_digests_and_binding_names_ignore_pointer_changes(self):
        native,Images,a,b,Full,oracle,reference=setup();capture=Full(None,None,prepared={})
        result=subject.compare_named(capture,native,[a,b],oracle,reference)
        self.assertTrue(all(result[k] for k in ('keys_exact','canonical_names_exact','source_digests_exact','material_image_names_exact')))
        self.assertEqual(result['key_names'],2);self.assertEqual(result['source_names'],1)

    def test_fast_constructor_and_both_original_guards_stay_inside_scope(self):
        native,Images,a,b,Full,oracle,reference=setup();events=[]
        scope=fixtures.subject.NativeImageMetadataScope(native,Images,fixtures.fixtures.fixtures.subject,
            fixtures.catalog(a),decoder=('fixture','build'),identity=lambda:1)
        def constructor(item,scratch,*,prepared):
            self.assertTrue(scope.active);events.append('constructor')
            capture=Full(item,scratch,prepared=prepared)
            def guard():self.assertTrue(scope.active);events.append('guard');return dict(original_checks=True)
            capture.verify=guard;return capture
        with scope:
            capture,report,error=subject.exercise(constructor,object(),Path('unused'),{},native=native,
                images=lambda:[a,b],oracle=oracle,result=reference,scope=scope,
                comparison_context=lambda:fixtures.fixtures.fixtures.controls.policy.ScopedImageBuffers(native,Images))
        self.assertIsNone(error);self.assertEqual(events,['constructor','guard','guard'])
        self.assertTrue(all(report['checks'].values()));self.assertTrue(scope.restored)

    def test_guard_and_comparison_failures_still_attempt_after_guard_preserving_first_error(self):
        native,Images,a,b,Full,oracle,reference=setup();events=[];primary=ValueError('before guard failed')
        def constructor(*args,**kwargs):
            capture=Full(*args,**kwargs)
            def guard():
                events.append('guard')
                if len(events)==1:raise primary
                return dict(original_checks=True)
            capture.verify=guard;return capture
        with patch.object(subject,'compare_named',side_effect=KeyError('comparison failed')):
            capture,report,error=subject.exercise(constructor,None,None,{},native=native,images=lambda:[a,b],
                oracle=oracle,result=reference,scope=None)
        self.assertIs(error,primary);self.assertEqual(events,['guard','guard'])
        self.assertEqual(len(report['failures']),2);self.assertFalse(report['checks']['keys_exact'])
        self.assertIsNotNone(capture)

    def test_duplicate_reference_names_and_key_changes_cannot_pass(self):
        native,Images,a,b,Full,oracle,reference=setup();capture=Full(None,None,prepared={})
        oracle['observation']['rows']['2']['name']='A'
        with self.assertRaisesRegex(ValueError,'not unique'):subject.compare_named(capture,native,[a,b],oracle,reference)
        oracle['observation']['rows']['2']['name']='B'
        oracle['observation']['native_keys']['1']['native']['channels']=3
        result=subject.compare_named(capture,native,[a,b],oracle,reference)
        self.assertFalse(result['keys_exact']);self.assertEqual(result['mismatches']['keys'],['A'])

    def test_bounded_reference_reads_record_exact_bytes_without_mutation(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'oracle.json';raw=b'{"value":1}\n';path.write_bytes(raw)
            value,receipt=subject.read_json(path)
            self.assertEqual(value,{'value':1});self.assertEqual(receipt['sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(path.read_bytes(),raw)
            with patch.object(subject,'MAX_JSON',3):
                with self.assertRaisesRegex(ValueError,'Bounded'):subject.read_json(path)

    def test_entry_repo_cwd_and_scope_default_off_prepared_before_enter(self):
        saved,saved_cwd=list(sys.path),Path.cwd();marker=RuntimeError('STOP before assets')
        def gate(_):
            self.assertEqual(sys.path[0],str(HERE));self.assertEqual(Path.cwd(),ROOT);raise marker
        argv=['blender','--','--start-token','unused','--out','unused','--scratch','unused','--oracle','unused','--source-ref','a'*40]
        try:
            os.chdir(ROOT)
            with patch.dict(sys.modules,assembly_probe=NS(await_budget=gate)),patch.object(sys,'argv',argv):
                with self.assertRaises(RuntimeError) as caught:subject.main()
            self.assertIs(caught.exception,marker)
        finally:os.chdir(saved_cwd);sys.path[:]=saved
        tree=ast.parse((HERE/'image_metadata_probe.py').read_text())
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
        calls=[n for n in ast.walk(main) if isinstance(n,ast.Call)]
        flag=next(n for n in calls if any(isinstance(a,ast.Constant) and a.value=='--enable-fast-metadata' for a in n.args))
        self.assertIn(('default','False'),[(k.arg,ast.unparse(k.value)) for k in flag.keywords])
        prepared=next(n.lineno for n in calls if ast.unparse(n.func)=='load_prepared')
        scope=next(n.lineno for n in calls if ast.unparse(n.func)=='metadata.NativeImageMetadataScope')
        self.assertLess(prepared,scope)
        execution=next(n.lineno for n in calls if ast.unparse(n.func)=='ExecutionInputs')
        for node in ast.walk(main):
            if isinstance(node,ast.Import) and any(a.name in ('bpy','selective') for a in node.names):self.assertLess(execution,node.lineno)
        self.assertIn('3 * 1024 ** 3',ast.unparse(main))
        self.assertFalse(any(ast.unparse(n.func).endswith(('.snapshot','.render','save_as_mainfile')) for n in calls))


if __name__=='__main__':unittest.main()
