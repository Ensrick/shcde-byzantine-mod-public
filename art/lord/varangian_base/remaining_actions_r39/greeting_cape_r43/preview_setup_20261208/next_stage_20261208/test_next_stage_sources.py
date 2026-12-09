"""Source-only next-stage checks. Never install a case or enter a worker."""
import ast
import hashlib
import importlib.util
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent


class AuditSourceTests(unittest.TestCase):
    def test_exact_v8_host_has_resource_only_changes(self):
        spec = importlib.util.spec_from_file_location('_proposed_cpu9_audit_source_test', HERE/'cpu_saved_audit.py')
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        source, transformed = module.transformed_host()
        compile(transformed, str(source), 'exec')  # Never exec the host text.
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), module.V8_SHA)
        original = module.host_source(source)
        helper = ast.parse(module.JOB_GUARD.read_text('utf-8'))
        resource = next(n for n in helper.body if isinstance(n, ast.FunctionDef) and n.name == 'resource_source')
        assignment = next(n for n in resource.body if isinstance(n, ast.Assign)
                          and any(isinstance(t, ast.Name) and t.id == 'changes' for t in n.targets))
        replacements = ast.literal_eval(assignment.value)
        for before, after in reversed(list(replacements.items())):
            self.assertEqual(transformed.count(after), 1, after)
            transformed = transformed.replace(after, before)
        self.assertEqual(transformed, original)

    def test_numeric_completion_authority_is_retained(self):
        wrapper = ast.parse((HERE/'cpu_saved_audit.py').read_text('utf-8'))
        main = next(n for n in wrapper.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
        guard_lines = [n.lineno for n in ast.walk(main) if isinstance(n, ast.Call)
                       and isinstance(n.func, ast.Name) and n.func.id == 'job_guard']
        install_lines = [n.lineno for n in ast.walk(main) if isinstance(n, ast.Call)
                         and isinstance(n.func, ast.Name) and n.func.id == 'install']
        self.assertEqual(len(guard_lines), 1)
        self.assertEqual(len(install_lines), 1)
        self.assertLess(guard_lines[0], install_lines[0])
        text = (HERE/'cpu_saved_audit.py').read_text('utf-8')
        self.assertIn('native_wall_seconds=1500, native_audit_work_seconds=1200', text)
        self.assertIn("resource_helper().require_capped_job()", text)
        self.assertIn("completed['caller_exit_code'] == 0", text)
        self.assertIn("completed['freeze_snapshot_unchanged']", text)
        self.assertNotIn('bpy.', text)


if __name__ == '__main__':
    unittest.main()
