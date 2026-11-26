"""Action-scope lifecycle controls; source and tiny files only.

Actual Capture/activation AST and the unchanged real SourceFileHashScope run
against an assignment-only native module and explicit fake capture/cleanup.
No Blender source execution, native process, render or quality claim.
"""
import ast
import copy
import hashlib
from pathlib import Path
import sys
import tempfile
from types import ModuleType,SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FAST=HERE
# An owned qualification may supply the selected production source in the
# module namespace before execution. Normal discovery uses the repo file.
ACTION_SOURCE=Path(globals().get('ACTION_SOURCE',HERE/'action_export.py'))
sys.path.insert(0,str(FAST))
import source_file_hashes as hashes
import test_source_file_hashes as helper_fixture

module=ModuleType('action_file_hash_scope_candidate');module.__file__=str(FAST/'action_export.py')
sys.modules[module.__name__]=module
exec(compile(ACTION_SOURCE.read_bytes(),module.__file__,'exec'),module.__dict__)
LEGACY=helper_fixture.LEGACY
with LEGACY.open('rb')as stream:LEGACY_RAW=stream.read(256*1024+1)
assert 0<len(LEGACY_RAW)<=256*1024
LEGACY_PIN=hashlib.sha256(LEGACY_RAW).hexdigest()


def definition(source,name):
    return next(node for node in ast.parse(source).body if getattr(node,'name',None)==name)


def execute(nodes,namespace):
    exec(compile(ast.Module(body=copy.deepcopy(nodes),type_ignores=[]),
        str(FAST/'action_export.py')+'@Capture-and-activation','exec'),namespace)


class Tests(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory();self.addCleanup(self.temporary.cleanup)
        self.root=Path(self.temporary.name)
        self.path=self.root/'tiny.blend';self.payload=b'source bytes\0'*(8192+1)
        self.assertLess(len(self.payload),256*1024)
        self.path.write_bytes(self.payload)
        self.native=helper_fixture.module_for(LEGACY,LEGACY_RAW,assignment_only=True)
        self.original=self.native.sha
        self.main=definition(ACTION_SOURCE.read_bytes(),'main')
        self.capture_node=next(node for node in self.main.body if isinstance(node,ast.ClassDef)and node.name=='Capture')
        self.activation=next(node for node in self.main.body if isinstance(node,ast.If)
            and ast.unparse(node.test)=='args.cooperative_memory'
            and any(isinstance(item,ast.ImportFrom)and item.module=='source_file_hashes'for item in node.body))

    def fixture(self,*,on=True,profile=False,original=False):
        state=NS(events=[],scopes=[],fail_at=None,foreign_at=None,primary=False,rewrite_pool=False,
                 sentinel=ValueError('Owned original capture failure'),foreign=lambda path:'foreign',factory_calls=[],created=[])
        payload_path=helper_fixture.ForbiddenPath(self.path)if on else self.path
        def stage(name):
            bound=self.native.sha
            scope=getattr(bound,'__self__',None)
            if on and name in ('pool-close','snapshot-clear') and not isinstance(scope,hashes.SourceFileHashScope):
                # The actual audited lower cleanup does not call native.sha.
                # Optional fixture hash reads run only while the scope is bound.
                state.events.append((name,'owned-cleanup-without-hash'))
                if name==state.fail_at:raise state.sentinel
                return None
            if on:
                if isinstance(scope,hashes.SourceFileHashScope):
                    if scope not in state.scopes:state.scopes.append(scope)
                else:self.assertIs(bound,state.foreign)  # Explicit injected drift; exit must refuse it.
            else:self.assertIs(bound,self.original)
            value=bound(payload_path);state.events.append((name,value))
            if name==state.foreign_at:self.native.sha=state.foreign
            if name==state.fail_at or name==state.foreign_at and state.primary:raise state.sentinel
            return value
        def make(*args,**kwargs):
            state.factory_calls.append((args,dict(kwargs)));stage('constructor')
            def verify():return dict(digest=stage('verify'))
            def close():
                stage('pool-close')
                capture.pool_live=False
                if state.rewrite_pool:self.path.write_bytes(b'changed source\0'*(8192+1))
                return dict(complete=True,remaining_owned_ids=0)
            capture=NS(verify=verify,close=close,phase=None,clones={},matrices={},points={},triangles={},pool_live=True,snapshot_live=True)
            state.created.append(capture)
            if state.after_factory is not None:state.after_factory()
            return capture
        def boundary(*args,**kwargs):
            state.events.append(('boundary','owned-empty-pool-boundary'));return 'owned-boundary'
        def clear(capture,*args,**kwargs):
            stage('snapshot-clear');capture.snapshot_live=False
            return dict(complete=True,remaining_owned_resources=0)
        def profiled(factory,*args,output,**kwargs):
            self.assertIs(factory,make);state.events.append(('profile','enabled'));return factory(*args,**kwargs)
        namespace=dict(module.__dict__,pressure_gate=None,cleanup_progress=None,scratch=object(),prepared=object(),
            encode=object(),create_capture=make,profile_capture_constructor=profiled,
            freeze_snapshot_boundary=boundary,clear_owned_snapshot=clear,identity=lambda:None,
            bpy=NS(data=NS(objects=object(),meshes=object())),args=NS(cooperative_memory=on,out=self.root),raw_a0=None,
            pins={LEGACY.relative_to(ROOT).as_posix():dict(sha256=LEGACY_PIN)},
            construction_profile_option=lambda hold:profile)
        state.after_factory=None
        aliases=patch.dict(sys.modules,loadout=NS(n=self.native),
                           resource_safety=NS(require_released_hold=lambda *args:{}))
        aliases.start();self.addCleanup(aliases.stop)
        selected=self.main
        selected_capture=next(n for n in selected.body if isinstance(n,ast.ClassDef)and n.name=='Capture')
        selected_activation=next(n for n in selected.body if isinstance(n,ast.If)
            and ast.unparse(n.test)=='args.cooperative_memory'
            and any(isinstance(i,ast.ImportFrom)and i.module=='source_file_hashes'for i in n.body))
        execute([selected_capture,selected_activation],namespace)
        if original:namespace['Capture']._original_plan_policy=state.plan=object()
        state.namespace=namespace;state.Capture=namespace['Capture'];return state

    def assert_restored(self,state):
        self.assertIs(self.native.sha,self.original)
        self.assertTrue(state.scopes)
        for scope in state.scopes:
            report=scope.report()
            self.assertFalse(report['active'])
            self.assertTrue(report['original_function_restored'])
            self.assertEqual(report['cached_digests'],0)
            self.assertLessEqual(report['maximum_read_bytes'],65536)


    def test_actual_constructor_verify_and_both_cleanup_calls_restore_between_calls(self):
        for profiled in (False,True):
            with self.subTest(profiled=profiled):
                state=self.fixture(profile=profiled);item=object();capture=state.Capture(item)
                self.assert_restored(state);self.assertEqual(len(state.scopes),1)
                self.assertEqual(capture.verify(),dict(digest=hashlib.sha256(self.payload).hexdigest()))
                self.assert_restored(state);self.assertEqual(len(state.scopes),2)
                self.assertTrue(capture.close()['complete']);self.assert_restored(state)
                self.assertEqual(len(state.scopes),3)
                expected=(['profile']if profiled else[])+['constructor','boundary','verify','pool-close','snapshot-clear']
                self.assertEqual([name for name,value in state.events],expected)
                self.assertEqual(state.scopes[-1].report()['completed_fresh_hash_calls'],2)

    def test_constructor_verify_pool_and_snapshot_exceptions_restore_exact_primary(self):
        for point in ('constructor','verify','pool-close','snapshot-clear'):
            with self.subTest(point=point):
                state=self.fixture();state.fail_at=point
                try:
                    capture=state.Capture(object())
                    if point=='verify':capture.verify()
                    elif point!='constructor':capture.close()
                except ValueError as error:self.assertIs(error,state.sentinel)
                else:self.fail('Expected exact source failure')
                self.assert_restored(state)
                if point=='constructor':self.assertNotIn('boundary',[name for name,value in state.events])
                if point=='pool-close':self.assertIn('snapshot-clear',[name for name,value in state.events])

    def test_fresh_digests_changed_files_and_whole_read_forbidden(self):
        state=self.fixture();capture=state.Capture(object())
        first=capture.verify()['digest']
        changed=b'new source bytes\0'*(8192+1);self.path.write_bytes(changed)
        second=capture.verify()['digest']
        self.assertEqual((first,second),(hashlib.sha256(self.payload).hexdigest(),hashlib.sha256(changed).hexdigest()))
        self.assertNotEqual(first,second)
        state.rewrite_pool=True;capture.close()
        pool_hash=next(value for name,value in state.events if name=='pool-close')
        clear_hash=next(value for name,value in state.events if name=='snapshot-clear')
        self.assertNotEqual(pool_hash,clear_hash)  # Both fresh calls in ONE cleanup scope.
        self.assert_restored(state)
        self.assertEqual(state.scopes[-1].report()['completed_fresh_hash_calls'],2)

    def test_foreign_binding_is_preserved_and_refused_with_or_without_primary(self):
        for point in ('constructor','verify','pool-close','snapshot-clear'):
            for primary in (False,True):
                with self.subTest(point=point,primary=primary):
                    state=self.fixture();state.foreign_at=point;state.primary=primary
                    try:
                        capture=state.Capture(object())
                        if point=='verify':capture.verify()
                        elif point!='constructor':capture.close()
                    except BaseException as error:
                        if primary:
                            self.assertIs(error,state.sentinel)
                            self.assertTrue(any('Foreign source SHA replacement preserved'in note for note in error.__notes__))
                        else:self.assertIsInstance(error,RuntimeError)
                    else:self.fail('Foreign replacement must refuse the operation')
                    finally:
                        self.assertIs(self.native.sha,state.foreign)
                        self.native.sha=self.original  # Test-owned assignment-only module only.
                    self.assertFalse(state.scopes[-1].report()['original_function_restored'])
                    self.assertIn('Foreign source SHA replacement preserved',state.scopes[-1].report()['close_error'])

    def test_default_off_factory_arguments_order_and_normal_cleanup_unchanged(self):
        state=self.fixture(on=False);item=object();capture=state.Capture(item)
        capture.verify();capture.close()
        self.assertEqual(state.scopes,[])
        self.assertIs(self.native.sha,self.original)
        self.assertEqual([name for name,value in state.events],['constructor','boundary','verify','pool-close','snapshot-clear'])
        args,kwargs=state.factory_calls[0]
        self.assertEqual(args,(item,state.namespace['scratch']))
        self.assertEqual(kwargs,dict(full_inventory=True,prepared=state.namespace['prepared'],encoder=state.namespace['encode']))
    def test_cooperative_activation_requires_exact_native_source_pin_and_helper_admission(self):
        state=self.fixture()
        self.assertIsNot(state.Capture._source_hash_scope,module.nullcontext)
        wrong=dict(state.namespace);wrong['pins']={}
        with patch.dict(sys.modules,loadout=NS(n=self.native),resource_safety=NS(require_released_hold=lambda *args:{})):
            with self.assertRaises(KeyError):execute([self.capture_node,self.activation],wrong)


    def use_temporary_hash_scope(self,state):
        source=self.root/'owned_native.py';source.write_bytes(LEGACY_RAW)
        self.native=helper_fixture.module_for(source,LEGACY_RAW,assignment_only=True)
        self.original=self.native.sha
        @module.contextmanager
        def temporary_scope():
            with hashes.SourceFileHashScope(source) as scope:
                scope.bind(self.native,expected_sha256=LEGACY_PIN)
                yield
        state.Capture._source_hash_scope=staticmethod(temporary_scope)
        return source

    def test_prebind_source_drift_preserves_refusal_but_retires_owned_state(self):
        state=self.fixture();source=self.use_temporary_hash_scope(state)
        capture=state.Capture(object());source.write_bytes(LEGACY_RAW+b'\n# drift\n')
        with self.assertRaisesRegex(RuntimeError,'module bytes differ'):
            capture.close()
        self.assertFalse(state.created[-1].pool_live)
        self.assertFalse(state.created[-1].snapshot_live)
        self.assertIs(self.native.sha,self.original)

    def test_prebind_foreign_callable_is_never_invoked_or_overwritten_during_retirement(self):
        state=self.fixture();self.use_temporary_hash_scope(state);capture=state.Capture(object())
        def foreign(path):self.fail('Owned cleanup must not invoke a foreign source hash')
        self.native.sha=foreign
        with self.assertRaisesRegex(RuntimeError,'Live source SHA callable'):
            capture.close()
        self.assertIs(self.native.sha,foreign)
        self.assertFalse(state.created[-1].pool_live);self.assertFalse(state.created[-1].snapshot_live)

    def test_constructor_postreturn_guard_failure_retires_unreturned_owned_capture(self):
        for drift in ('source','callable'):
            with self.subTest(drift=drift):
                state=self.fixture();source=self.use_temporary_hash_scope(state)
                if drift=='source':state.after_factory=lambda:source.write_bytes(LEGACY_RAW+b'\n# drift\n')
                else:state.after_factory=lambda:setattr(self.native,'sha',state.foreign)
                with self.assertRaises(RuntimeError):state.Capture(object())
                self.assertEqual(len(state.created),1)
                self.assertFalse(state.created[0].pool_live)
                self.assertFalse(state.created[0].snapshot_live)
                self.assertIs(self.native.sha,self.original if drift=='source' else state.foreign)

    def test_guard_primary_survives_failed_cleanup_and_both_retirements_are_attempted(self):
        state=self.fixture();source=self.use_temporary_hash_scope(state);capture=state.Capture(object())
        source.write_bytes(LEGACY_RAW+b'\n# drift\n');state.fail_at='pool-close'
        with self.assertRaisesRegex(RuntimeError,'module bytes differ')as raised:capture.close()
        self.assertTrue(any('Owned cleanup after hash refusal' in n for n in raised.exception.__notes__))
        self.assertTrue(state.created[-1].pool_live);self.assertFalse(state.created[-1].snapshot_live)
        self.assertEqual([n for n,v in state.events][-2:],['pool-close','snapshot-clear'])

    def test_actual_initial_action_source_roster_authenticates_both_hash_dependencies(self):
        # Execute the actual dependency-list construction, with the expensive
        # immutable-source reader replaced only at its publication boundary.
        hbp=ast.parse((FAST/'hybrid_batch_probe.py').read_bytes())
        helpers=next(n for n in hbp.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='RUNTIME_HELPERS'for t in n.targets))
        source_paths=next(n for n in hbp.body if isinstance(n,ast.FunctionDef)and n.name=='source_paths')
        namespace=dict(ROOT=ROOT,HERE=FAST,FROZEN=ROOT/'art/cataphract/production/full_variants_20261028')
        execute([helpers,source_paths],namespace)
        nodes=[];active=False
        for node in self.main.body:
            if isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='own'for t in node.targets):active=True
            if active:nodes.append(node)
            if active and isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='pins'for t in node.targets):break
        namespace.update(args=NS(cooperative_memory=True,action_readback=False,original_facing_groups=False,source_ref='a'*40),
                         pressure_gate=None,raw_mode=None,raw_a0=None,pin_sources=lambda ref,paths:paths)
        execute(nodes,namespace)
        self.assertEqual(namespace['pins'].count(LEGACY),1)
        self.assertEqual(namespace['pins'].count(FAST/'source_file_hashes.py'),1)


if __name__=='__main__':unittest.main()
