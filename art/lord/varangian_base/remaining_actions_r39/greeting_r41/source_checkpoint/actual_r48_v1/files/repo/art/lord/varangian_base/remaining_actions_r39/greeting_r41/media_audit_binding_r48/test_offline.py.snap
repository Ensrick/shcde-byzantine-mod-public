"""Bounded synthetic fixtures for the actual R48 binding gate; no media/native work."""
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

OWN = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('_r48_media_binding_tested',OWN/'prepare_bank.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)


def run():
    rows = []
    with tempfile.TemporaryDirectory(prefix='r48_binding_fixture_') as tmp:
        root = Path(tmp)
        build_path = root/'build/RESULTS.json'; build_path.parent.mkdir()
        audit_path = root/'audit/RESULTS.json'; audit_path.parent.mkdir()
        solve_path = root/'solve/SOLVE_FREEZE.json'; solve_path.parent.mkdir()
        job = root/'audit_dispatch'; job.mkdir()
        observer_path = job/'FREEZE.json'; terminal_path = job/'COMPLETED.json'
        source = root/'shim.py'; source.write_text('fixture = True\n',encoding='utf-8')
        candidate = root/'candidate.blend'; candidate.write_bytes(b'synthetic candidate fixture only')
        build = dict(candidate=str(candidate),candidate_sha256=m.c.sha(candidate))
        solve = dict(action=dict(actor_sha256='a'*64))
        build_path.write_text(json.dumps(build),encoding='utf-8')
        solve_path.write_text(json.dumps(solve),encoding='utf-8')
        args = SimpleNamespace(build=build_path,audit=audit_path,solve_freeze=solve_path)
        observer = dict(schema=1,out=str(audit_path.parent),solve_freeze=str(solve_path),
                        build=str(build_path),raw=str(build_path.parent/'native_samples.npz'),
                        candidate=str(candidate),candidate_sha256=build['candidate_sha256'],
                        source_sha256=solve['action']['actor_sha256'],
                        orchestration_sha256={str(source):m.c.sha(source)})
        audit_base = dict(status='PASS: actual saved scoped geometry; pixels/author pending',
                          candidate_sha256=build['candidate_sha256'],
                          source_sha256=solve['action']['actor_sha256'],
                          solve_freeze_sha256=m.c.sha(solve_path))
        terminal_base = dict(status='COMPLETED',exit_code=0,caller_exit_code=0,
                             memory_samples=3,minimum_available_ram_gib_observed=3.0)

        def fixture(change=None):
            ob,au,te=copy.deepcopy(observer),copy.deepcopy(audit_base),copy.deepcopy(terminal_base)
            if change: change(ob,au,te)
            observer_path.write_text(json.dumps(ob),encoding='utf-8')
            sha=m.c.sha(observer_path)
            au.setdefault('observer_freeze_sha256',sha)
            audit_path.write_text(json.dumps(au),encoding='utf-8')
            te.setdefault('freeze_sha256',sha)
            te.setdefault('completed_output',dict(result_sha256=m.c.sha(audit_path)))
            terminal_path.write_text(json.dumps(te),encoding='utf-8')
            return sha,au

        def collect(change=None):
            sha,au=fixture(change)
            return m.collect_observer(args,build,au,solve,observer_path,sha,m.c.sha(m.__file__))

        expected=collect()
        assert set(expected)=={str(observer_path.resolve()),str(terminal_path.resolve()),
                               str(Path(m.__file__).resolve()),str(source.resolve())}
        m.require_bound(expected,dict(expected))
        rows.append(dict(name='actual_production_collector_and_bound_gate_positive',passed=True,
                         note='Four exact synthetic fixture authorities; no audit success substituted'))
        negatives = {
            'wrong_output':lambda o,a,t:o.update(out=str(root/'other')),
            'wrong_solve':lambda o,a,t:o.update(solve_freeze=str(root/'other.json')),
            'wrong_build':lambda o,a,t:o.update(build=str(root/'other.json')),
            'wrong_raw':lambda o,a,t:o.update(raw=str(root/'other.npz')),
            'wrong_candidate':lambda o,a,t:o.update(candidate=str(root/'other.blend')),
            'candidate_sha_mismatch':lambda o,a,t:o.update(candidate_sha256='b'*64),
            'source_mismatch':lambda o,a,t:o.update(source_sha256='b'*64),
            'solve_sha_mismatch':lambda o,a,t:a.update(solve_freeze_sha256='b'*64),
            'audit_observer_sha_mismatch':lambda o,a,t:a.update(observer_freeze_sha256='b'*64),
            'terminal_freeze_mismatch':lambda o,a,t:t.update(freeze_sha256='b'*64),
            'terminal_output_mismatch':lambda o,a,t:t.update(completed_output=dict(result_sha256='b'*64)),
            'terminal_failed':lambda o,a,t:t.update(status='REFUSED/INCOMPLETE'),
            'native_exit_unknown':lambda o,a,t:t.update(exit_code=None),
            'caller_failure':lambda o,a,t:t.update(caller_exit_code=1),
            'monitor_failure':lambda o,a,t:t.update(monitor_failure='fixture'),
            'termination':lambda o,a,t:t.update(termination='fixture'),
            'cleanup_stopped_child':lambda o,a,t:t.update(exception_cleanup_owned_child_stopped=True),
            'no_memory_observation':lambda o,a,t:t.update(memory_samples=0),
            'below_live_reserve':lambda o,a,t:t.update(minimum_available_ram_gib_observed=1.99),
            'nonfinite_memory':lambda o,a,t:t.update(minimum_available_ram_gib_observed=float('nan')),
            'audit_not_passed':lambda o,a,t:a.update(status='FAILED'),
            'empty_orchestration':lambda o,a,t:o.update(orchestration_sha256={}),
            'changed_orchestration':lambda o,a,t:o.update(orchestration_sha256={str(source):'b'*64}),
        }
        for name,change in negatives.items():
            try: collect(change)
            except (RuntimeError,ValueError,AssertionError) as exc:
                rows.append(dict(name=name,passed=True,refusal=str(exc)))
            else: raise AssertionError('Accepted negative fixture: '+name)
        expected=collect()
        for name,bound in [('missing_bound_source',{k:v for k,v in expected.items() if k!=str(source.resolve())}),
                           ('wrong_bound_source',{**expected,str(source.resolve()):'b'*64})]:
            try:m.require_bound(expected,bound)
            except (RuntimeError,ValueError,AssertionError) as exc:rows.append(dict(name=name,passed=True,refusal=str(exc)))
            else:raise AssertionError('Accepted negative fixture: '+name)

    original=m.ORIGINAL.read_text(encoding='utf-8'); transformed=m.adapted_source()
    stripped=transformed.replace('    extra += _R48_COLLECT(a,build,audit,solve)\n','')
    stripped=stripped.replace('    _R48_VERIFY_BOUND(bound)\n','')
    assert stripped==original
    module=m.load('_r48_test_original_adapter_import_only',m.ORIGINAL,transformed)
    assert callable(module.main)
    tree=ast.parse(transformed)
    calls=[(node.lineno,node.func.id) for node in ast.walk(tree)
           if isinstance(node,ast.Call) and isinstance(node.func,ast.Name)
           and node.func.id.startswith('_R48_')]
    assert len(calls)==2 and sorted(name for _,name in calls)==['_R48_COLLECT','_R48_VERIFY_BOUND']
    assert transformed.index('_R48_VERIFY_BOUND(bound)')<transformed.index('    ROOT.mkdir(')
    rows.append(dict(name='exact_original_plus_only_two_pre_write_hooks_import_safe',passed=True))
    return dict(status='PASS SYNTHETIC OFFLINE BINDING REGRESSION; NO ACTUAL AUDIT/BANK ACCEPTANCE',
                tests=rows,test_count=len(rows),native_launches=0,real_banks_created=0,
                wrapper_sha256=m.c.sha(m.__file__),original_sha256=m.c.sha(m.ORIGINAL),
                transformed_sha256=hashlib.sha256(transformed.encode('utf-8')).hexdigest(),
                test_source_sha256=m.c.sha(__file__))


if __name__=='__main__':
    result=run()
    if len(sys.argv)>1:
        out=Path(sys.argv[1]); out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2)
    print(json.dumps(result,indent=2))
