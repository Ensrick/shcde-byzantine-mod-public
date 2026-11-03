"""Finite constructor/profile lifecycle controls; all asset/native edges fake."""
import ast
import io
import importlib.util
import json
from pathlib import Path
import pstats
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
WORK=ROOT/'_work/cataphract-fast-export-20261102/constructor-profile-source/tests'


def load(name,file):
    spec=importlib.util.spec_from_file_location(name,HERE/file);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m


subject=load('constructor_profile_tested','constructor_profile.py')


class Capture:
    def __init__(self,guard):
        self.sources={i:None for i in range(170)}
        self.cases={str(i):{'role':'shield' if i<60 else 'horse' if i<66 else 'core'} for i in range(78)}
        self.clones={};self.tiles={};self.rows=[];self.guard=guard
    def verify(self):return self.guard()


class ProfileTests(unittest.TestCase):
    def setUp(self):
        WORK.mkdir(parents=True,exist_ok=True);self.directory=tempfile.TemporaryDirectory(dir=WORK)
        self.out=Path(self.directory.name);self.events=[]
        self.execution=NS(verify=lambda s:self.events.append(s),receipt=lambda:{'stages':list(self.events)})
    def tearDown(self):self.directory.cleanup()
    def run_profile(self,constructor,args=(),kwargs=None,**overrides):
        options=dict(out=self.out,root=ROOT,header={'test_boundary':'fake constructor only'},execution=self.execution,
                     close=lambda:self.events.append('close'))
        options.update(overrides)
        return subject.run_profile(constructor,args,kwargs or {},**options)

    def test_exact_callable_args_and_durable_stats_precede_guard(self):
        item,prepared=object(),{'unchanged_typed_pair':object()};seen=[]
        def guard():
            self.events.append('guard')
            report=json.loads((self.out/'CONSTRUCTION.json').read_text())
            self.assertEqual(report['actual_inventory']['sources'],170)
            self.assertEqual(report['state'],'CONSTRUCTOR_RETURNED_GUARDS_PENDING')
            self.assertFalse((self.out/'RESULT.json').exists())
            pstats.Stats(str(self.out/'CONSTRUCTOR.pstats'))
            return {'original_all_checks':True}
        capture=Capture(guard)
        class ExactConstructor:
            def __call__(owned,received,scratch,*,prepared):
                seen.append((received,scratch,prepared));self.events.append('construct');return capture
        exact=ExactConstructor();result=self.run_profile(exact,(item,self.out/'scratch'),{'prepared':prepared})
        self.assertIs(seen[0][0],item);self.assertIs(seen[0][2],prepared)
        self.assertEqual(self.events,['construct','guard','after_constructor_profile','close'])
        self.assertEqual(result['state'],'CLOSED')
        stats=pstats.Stats(str(self.out/'CONSTRUCTOR.pstats')).stats
        self.assertTrue(any(k[2]=='__call__' for k in stats))
        self.assertFalse(any(k[2]=='verify' for k in stats))
        report=json.loads((self.out/'CONSTRUCTION.json').read_text())
        self.assertFalse(report['profiling_overhead_isolated'])
        self.assertLessEqual(len(report['profile']['top40_self']),40)
        self.assertLessEqual(sum(p.stat().st_size for p in self.out.iterdir()),subject.MAX_OUTPUT)

    def test_failed_constructor_preserves_original_and_raw_profile_when_receipt_fails(self):
        primary=ValueError('original constructor failure')
        def constructor():raise primary
        with patch.object(subject,'publish',side_effect=OSError('receipt failure')):
            with self.assertRaises(ValueError) as caught:self.run_profile(constructor)
        self.assertIs(caught.exception,primary)
        self.assertTrue((self.out/'CONSTRUCTOR.pstats').exists())
        pstats.Stats(str(self.out/'CONSTRUCTOR.pstats'))
        self.assertEqual(self.events,['after_constructor_profile','close'])
        self.assertTrue(any('publication failure' in n for n in primary.__notes__))

    def test_inventory_and_original_guard_failure_still_attempt_both_bookends(self):
        def guard():self.events.append('guard');raise RuntimeError('original guard failed')
        capture=Capture(guard);capture.sources.pop(0)
        with self.assertRaisesRegex(RuntimeError,'170-source'):self.run_profile(lambda:capture)
        self.assertEqual(self.events,['guard','after_constructor_profile','close'])
        report=json.loads((self.out/'CONSTRUCTION.json').read_text())
        self.assertEqual(report['actual_inventory']['sources'],169)
        final=json.loads((self.out/'RESULT.json').read_text())
        self.assertEqual(final['state'],'FAILED');self.assertIn('original guard failed',' '.join(final['close_errors']))

    def test_raw_and_json_caps_refuse_before_growth_and_mark_partial(self):
        buffer=io.BytesIO();writer=subject.BoundedWriter(buffer,4);writer.write(b'ab')
        with self.assertRaises(ValueError):writer.write(b'xyz')
        self.assertEqual(buffer.getvalue(),b'ab')
        with self.assertRaisesRegex(ValueError,'JSON'):subject.json_bytes({'too_big':'x'*subject.MAX_JSON})
        callers={('~',0,'caller'+str(i)):(1,1,.01,.02) for i in range(1000)}
        fake=NS(create_stats=lambda:None,stats={('~',0,'fake'):(1,1,.01,.02,callers)})
        with patch.object(subject,'MAX_OUTPUT',subject.MAX_JSON+4096):
            with self.assertRaisesRegex(ValueError,'pstats plus construction'):
                subject.save_construction(self.out,fake,{},ROOT)
        self.assertFalse((self.out/'CONSTRUCTION.json').exists())
        self.assertFalse((self.out/'CONSTRUCTOR.pstats').exists())
        self.assertLessEqual((self.out/'CONSTRUCTOR.pstats.partial').stat().st_size,4096)

    def test_source_function_hashes_virtuals_prior_pins_and_change_refusal(self):
        file=self.out/'owned.py';file.write_text('# exact fixture\n')
        root=self.out;stats={(str(file),1,'entry'):(1,1,0.,0.,{}),('~',0,'native'):(1,1,0.,0.,{})}
        header={'sources':{'owned.py':{'sha256':subject.sha(file)}}}
        result=subject.source_functions(stats,root,header)
        self.assertEqual(result['~']['status'],'builtin_synthetic_or_unresolved')
        self.assertTrue(result[str(file)]['prior_pin_matches'])
        subject.source_function_bookend(result)
        file.write_text('# changed after constructor\n')
        with self.assertRaisesRegex(RuntimeError,'changed after constructor'):subject.source_function_bookend(result)
        file.unlink()
        unresolved=subject.source_functions(stats,root,header)
        self.assertFalse(unresolved[str(file)]['prior_pin_matches'])
        with self.assertRaisesRegex(RuntimeError,'pre-constructor pin'):subject.source_function_bookend(unresolved)

    def test_actual_prepared_cache_miss_refuses_before_discovery_or_cache_write(self):
        fixture=load('constructor_refs_fixture','test_source_refs.py')
        case=fixture.DependencyTests('test_cold_then_hit_verifies_manifest_and_discovers_only_once');case.setUp()
        try:
            with self.assertRaisesRegex(RuntimeError,'cache HIT'):
                fixture.subject.load_prepared(case.cache,case.root,case.loadout,
                    discovery_context_factory=subject.refuse_discovery)
            self.assertEqual(case.calls,0);self.assertFalse(case.cache.exists())
            case.load();before=case.cache.read_bytes()
            _,receipt=fixture.subject.load_prepared(case.cache,case.root,case.loadout,
                discovery_context_factory=subject.refuse_discovery)
            self.assertTrue(receipt['hit']);self.assertEqual(before,case.cache.read_bytes())
        finally:case.tearDown()

    def test_controlflow_token_source_and_execution_gate_precedes_assets_no_draw(self):
        tree=ast.parse((HERE/'constructor_profile.py').read_text())
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
        calls=[n for n in ast.walk(main) if isinstance(n,ast.Call)]
        line=lambda name:next(n.lineno for n in calls if ast.unparse(n.func)==name)
        self.assertLess(line('assembly.await_budget'),line('assembly.committed_sources'))
        self.assertLess(line('subprocess.check_output'),line('ExecutionInputs'))
        for n in ast.walk(main):
            if isinstance(n,ast.Import) and any(a.name in ('bpy','selective') for a in n.names):
                self.assertLess(line('ExecutionInputs'),n.lineno)
        prepared=next(n for n in calls if ast.unparse(n.func)=='load_prepared')
        self.assertIn('refuse_discovery',[ast.unparse(k.value) for k in prepared.keywords])
        self.assertFalse(any(ast.unparse(n.func).endswith(('.snapshot','.render','save_as_mainfile'))
                             for n in ast.walk(tree) if isinstance(n,ast.Call)))
        direct=next(n for n in ast.walk(tree) if isinstance(n,ast.Call) and ast.unparse(n.func)=='profile.runcall')
        self.assertEqual(ast.unparse(direct.args[0]),'constructor')
        self.assertIn('4 * 1024 ** 3',ast.unparse(main))

    def test_final_source_bookend_failure_keeps_completed_diagnostics(self):
        capture=Capture(lambda:{'original_checks':True})
        def close():self.events.append('close');raise RuntimeError('source code bookend failed')
        with self.assertRaisesRegex(RuntimeError,'source code bookend failed'):
            self.run_profile(lambda:capture,close=close)
        self.assertTrue((self.out/'CONSTRUCTION.json').is_file())
        pstats.Stats(str(self.out/'CONSTRUCTOR.pstats'))
        self.assertEqual(json.loads((self.out/'RESULT.json').read_text())['state'],'FAILED')


if __name__=='__main__':unittest.main()
