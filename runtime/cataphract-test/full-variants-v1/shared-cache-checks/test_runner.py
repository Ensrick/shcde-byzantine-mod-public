"""Execute actual old/current run_child routing AST, without SDK/native work."""
import ast
import importlib.util
from pathlib import Path
import subprocess
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('shared_cache_runner_routing_tested',HERE/'run_checks.py')
subject=importlib.util.module_from_spec(spec);spec.loader.exec_module(subject)
FAILED='62fb9928a8da8a1fd62203cb7c52d66ca82c329b'
RELATIVE=(HERE/'run_checks.py').relative_to(subject.ROOT).as_posix()


def actual_route(source,out,step):
    tree=ast.parse(source)
    calls=[node for node in ast.walk(tree) if isinstance(node,ast.Call)
        and isinstance(node.func,ast.Attribute) and isinstance(node.func.value,ast.Name)
        and node.func.value.id=='packed' and node.func.attr=='run_child'
        and node.args and any(isinstance(value,ast.Constant) and value.value=='--mode' for value in ast.walk(node.args[0]))]
    if len(calls)!=1:raise AssertionError('Exactly one actual per-mode child call required')
    expression=ast.Expression(calls[0].args[1]);ast.fix_missing_locations(expression)
    return eval(compile(expression,'<actual-process-route>','eval'),{'__builtins__':{}},{'out':out,'step':step})


def disjoint(source):
    out=Path('C:/owned-shared-cache-test/run')
    fixtures={out/name for name in ('tiny','hybrid','source','bin','obj','temp','build')}
    roots=[actual_route(source,out,mode) for mode in subject.STEPS]
    if any(root in fixtures for root in roots):raise AssertionError('Process route collides with fixture/source directory')
    if len(set(roots))!=len(roots):raise AssertionError('Mode log directories alias')
    if any(root.parent!=out for root in roots):raise AssertionError('Mode logs escape their owned run')
    return roots


class RouteTests(unittest.TestCase):
    def test_actual_failed_source_red_then_current_green_for_same_requirement(self):
        old=subprocess.check_output(['git','-C',str(subject.ROOT),'show',FAILED+':'+RELATIVE],timeout=15)
        with self.assertRaisesRegex(AssertionError,'collides'):disjoint(old)
        current=(HERE/'run_checks.py').read_bytes()
        roots=disjoint(current)
        self.assertEqual([p.name for p in roots],['check-'+step for step in subject.STEPS])

    def test_original_guard_is_preserved_and_fixture_routing_remains_tiny_hybrid(self):
        tree=ast.parse((HERE/'run_checks.py').read_bytes())
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
            and n.func.attr=='build' and isinstance(n.func.value,ast.Name) and n.func.value.id=='helper']
        self.assertEqual(len(calls),1)
        self.assertEqual(ast.unparse(calls[0].args[0]),"out / 'tiny'")
        self.assertEqual(ast.unparse(calls[0].args[1]),"out / 'hybrid'")
        collector=(subject.PACKED).read_text()
        self.assertIn("need(not out.exists(), 'Preserve prior child output')",collector)


if __name__=='__main__':unittest.main()
