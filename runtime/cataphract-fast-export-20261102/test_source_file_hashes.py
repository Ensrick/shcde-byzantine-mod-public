"""Fresh-digest, legacy-contract and owned-runner lifetime controls; no Blender."""
import ast
import hashlib
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import source_file_hashes as subject

ROOT = HERE.parents[1]
LEGACY = ROOT/"art/cataphract/review/relaxed_idle_r109/native.py"


class ForbiddenPath(type(Path())):
    def read_bytes(self):
        raise AssertionError("Whole-file allocation forbidden")


def module_for(path, raw, *, assignment_only=False):
    module = types.ModuleType("source_hash_test_module")
    module.__file__ = str(path)
    module.hashlib = hashlib
    tree = ast.parse(raw)
    if assignment_only:
        # Preserve the original imported-global compiler classification while
        # executing only hashlib and the actual unchanged SHA assignment.
        tree = ast.Module(body=[*ast.parse("import hashlib").body,
            *[node for node in tree.body if isinstance(node, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "sha" for t in node.targets)]], type_ignores=[])
    exec(compile(tree, str(path), "exec"), vars(module))
    return module


class SourceHashTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root/"native_source.py"
        self.raw = ("import hashlib\nsha = "+subject.LEGACY_EXPRESSION+"\n").encode()
        self.source.write_bytes(self.raw)
        self.module = module_for(self.source, self.raw)
        self.pin = hashlib.sha256(self.raw).hexdigest()

    def bind(self, scope):
        scope.bind(self.module, expected_sha256=self.pin)

    def test_empty_and_multichunk_digests_and_bounded_readinto(self):
        for payload in (b"", b"abc", b"native graphics"*(subject.BUFFER_BYTES//2+3)):
            path = self.root/"data.blend"
            path.write_bytes(payload)
            with subject.SourceFileHashScope(self.source) as scope:
                self.bind(scope)
                self.assertEqual(self.module.sha(ForbiddenPath(path)), hashlib.sha256(payload).hexdigest())
                self.assertEqual(scope.report()["total_bytes_hashed"], len(payload))
                self.assertLessEqual(scope.report()["maximum_read_bytes"], 65536)
            self.assertTrue(scope.report()["original_function_restored"])
            self.assertEqual(scope.report()["cached_digests"], 0)

    def test_actual_legacy_assignment_red_without_whole_file_allocation_new_green(self):
        with LEGACY.open("rb") as stream:
            raw = stream.read()
        module = module_for(LEGACY, raw, assignment_only=True)
        original = module.sha
        payload = b"source immutable scene\0"*12000
        path = ForbiddenPath(self.root/"large_scene.blend")
        path.write_bytes(payload)
        with self.assertRaisesRegex(AssertionError, "Whole-file"):
            original(path)
        with subject.SourceFileHashScope(LEGACY) as scope:
            scope.bind(module, expected_sha256=hashlib.sha256(raw).hexdigest())
            self.assertEqual(module.sha(path), hashlib.sha256(payload).hexdigest())
        self.assertIs(module.sha, original)

    def test_every_call_reads_current_content_without_a_digest_cache(self):
        path = self.root/"scene.blend"
        path.write_bytes(b"before")
        with subject.SourceFileHashScope(self.source) as scope:
            self.bind(scope)
            self.assertEqual(self.module.sha(path), hashlib.sha256(b"before").hexdigest())
            path.write_bytes(b"after!")
            self.assertEqual(self.module.sha(path), hashlib.sha256(b"after!").hexdigest())
            self.assertEqual(scope.report()["completed_fresh_hash_calls"], 2)

    def test_file_changed_midstream_is_refused(self):
        path = self.root/"changing.blend"
        path.write_bytes(b"x"*(subject.BUFFER_BYTES*3))
        class ChangingPath(type(Path())):
            def open(self, *args, **kwargs):
                raw = super().open(*args, **kwargs)
                class Stream:
                    changed = False
                    def __enter__(inner): return inner
                    def __exit__(inner, *error): raw.close()
                    def fileno(inner): return raw.fileno()
                    def readinto(inner, buffer):
                        count = raw.readinto(buffer)
                        if not inner.changed:
                            inner.changed = True
                            with path.open("ab", buffering=0) as other: other.write(b"changed")
                        return count
                return Stream()
        with self.assertRaisesRegex(RuntimeError, "changed during"):
            subject.stream_sha256(ChangingPath(path))

    def test_primary_exception_restores_original_callable(self):
        original = self.module.sha
        with self.assertRaisesRegex(ValueError, "source cleanup failed"):
            with subject.SourceFileHashScope(self.source) as scope:
                self.bind(scope)
                raise ValueError("source cleanup failed")
        self.assertIs(self.module.sha, original)
        self.assertTrue(scope.report()["original_function_restored"])

    def test_foreign_replacement_is_preserved_and_reported(self):
        foreign = lambda path: "foreign"
        with self.assertRaisesRegex(RuntimeError, "Foreign source SHA replacement preserved"):
            with subject.SourceFileHashScope(self.source) as scope:
                self.bind(scope)
                self.module.sha = foreign
        self.assertIs(self.module.sha, foreign)
        self.assertFalse(scope.report()["original_function_restored"])
        self.assertIsNotNone(scope.report()["close_error"])

    def test_committed_module_mutation_restores_callable_but_refuses_pin(self):
        original = self.module.sha
        with self.assertRaisesRegex(RuntimeError, "did not restore"):
            with subject.SourceFileHashScope(self.source) as scope:
                self.bind(scope)
                self.source.write_bytes(self.raw+b"# changed\n")
        self.assertIs(self.module.sha, original)

    def test_wrong_pin_path_live_code_or_globals_refused_before_replacement(self):
        for fault in ("pin", "path", "code", "globals"):
            module = module_for(self.source, self.raw)
            expected = self.pin
            path = self.source
            if fault == "pin": expected = "a"*64
            elif fault == "path": path = self.root/"other.py"
            elif fault == "code": exec(compile("sha = lambda p: 'wrong'", str(self.source), "exec"), vars(module))
            else: module.hashlib = types.SimpleNamespace(sha256=hashlib.sha256)
            original = module.sha
            with self.subTest(fault=fault), self.assertRaises(RuntimeError):
                with subject.SourceFileHashScope(path) as scope:
                    scope.bind(module, expected_sha256=expected)
            self.assertIs(module.sha, original)

    def test_changed_legacy_source_expression_refused_even_when_re_pinned(self):
        raw = b"import hashlib\nsha = lambda p: hashlib.sha256(b'').hexdigest()\n"
        self.source.write_bytes(raw)
        module = module_for(self.source, raw)
        with subject.SourceFileHashScope(self.source) as scope:
            with self.assertRaisesRegex(RuntimeError, "known legacy callable"):
                scope.bind(module, expected_sha256=hashlib.sha256(raw).hexdigest())

    def test_scope_single_use_single_bind_and_owned_thread(self):
        with subject.SourceFileHashScope(self.source) as scope:
            self.bind(scope)
            with self.assertRaisesRegex(RuntimeError, "exactly once"): self.bind(scope)
            with patch.object(subject.threading, "get_ident", return_value=scope.thread+1):
                with self.assertRaisesRegex(RuntimeError, "owned process/thread"):
                    self.module.sha(self.source)
        with self.assertRaisesRegex(RuntimeError, "single-use"): scope.__enter__()


class RunnerLifetimeTests(unittest.TestCase):
    def test_streaming_scope_includes_the_original_shared_runner_finally(self):
        import resident_full_probe as worker
        with LEGACY.open("rb") as stream: raw = stream.read()
        module = module_for(LEGACY, raw, assignment_only=True)
        original, events = module.sha, []
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            data = ForbiddenPath(out/"scene.blend"); data.write_bytes(b"exact source")
            digest = hashlib.sha256(b"exact source").hexdigest()
            def factory(*args, **options):
                events.append("constructor")
                self.assertEqual(module.sha(data), digest)
                return types.SimpleNamespace(close=lambda: events.append(module.sha(data)))
            def maintained(**options):
                cap = options["capture_factory"]("item", "scratch")
                try:
                    raise ValueError("original worker failure")
                finally:
                    cap.close()
                    events.append("shared finally")
            pin = lambda *a, **k: {LEGACY.relative_to(ROOT).as_posix(): {"sha256": hashlib.sha256(raw).hexdigest()}}
            modules = {"hybrid_batch_probe": types.SimpleNamespace(main=maintained, pin_sources=pin),
                "pool_readback": types.SimpleNamespace(DirectPoolReadback=object()),
                "loadout": types.SimpleNamespace(n=module)}
            with patch.dict(sys.modules, modules), patch.object(worker, "resident_capture_factory", factory), \
                    patch.object(sys, "argv", ["worker", "--", "--source-ref", "a"*40, "--out", directory]):
                with self.assertRaisesRegex(ValueError, "original worker failure"): worker.main()
            self.assertIs(module.sha, original)
            self.assertEqual(events, ["constructor", digest, "shared finally"])
            report = __import__("json").loads((out/"SOURCE_FILE_HASHES.json").read_text())
            self.assertEqual(report["completed_fresh_hash_calls"], 2)
            self.assertTrue(report["original_function_restored"])

    def test_shared_admission_failure_does_not_bind_or_write_a_receipt(self):
        import resident_full_probe as worker
        def refused(**options): raise RuntimeError("before START")
        with tempfile.TemporaryDirectory() as directory, patch.dict(sys.modules, {
                "hybrid_batch_probe": types.SimpleNamespace(main=refused, pin_sources=lambda *a, **k: self.fail("pin before START")),
                "pool_readback": types.SimpleNamespace(DirectPoolReadback=object())}), \
                patch.object(sys, "argv", ["worker", "--", "--source-ref", "a"*40, "--out", directory]):
            with self.assertRaisesRegex(RuntimeError, "before START"): worker.main()
            self.assertEqual(list(Path(directory).iterdir()), [])


if __name__ == "__main__": unittest.main()
