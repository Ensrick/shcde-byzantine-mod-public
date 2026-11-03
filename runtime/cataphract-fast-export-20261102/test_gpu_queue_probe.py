"""Pure controls for the finite GPU scheduling probe; never launches Blender.

Tiny arrays and a weak-reference renderer exercise admission, source isolation,
field validation and retention. These are not GPU, shader or performance proof.
"""
import ast
import copy
from datetime import datetime, timezone
import gc
from pathlib import Path
import subprocess
import sys
import tempfile
from types import MappingProxyType, SimpleNamespace as NS
import unittest
from unittest.mock import patch
import weakref

import numpy as np

from buffers import NativeFields
import gpu_queue_probe as subject


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FACTOR = "CYCLES_CONCURRENT_STATES_FACTOR"
SMALL = (3, 2)
REFUSAL = (ValueError, RuntimeError, TypeError)


def tiny_fields(marker=0., *, extent=SMALL):
    width, height = extent
    rgba = np.empty((height, width, 4), np.float32)
    rgba[..., :3] = .25 + marker
    rgba[..., 3] = 1.
    return NativeFields(rgba, np.full((height, width), 3., np.float32),
                        np.ones((height, width), np.float32),
                        np.full((height, width), .25, np.float32))


def primitive(value):
    if isinstance(value, dict):
        return all(isinstance(k, str) and primitive(v) for k, v in value.items())
    if isinstance(value, (tuple, list)):
        return all(primitive(v) for v in value)
    return value is None or type(value) in (bool, int, float, str)


class FactorContract(unittest.TestCase):
    def test_exact_quarter_and_unset_default_are_read_only(self):
        for mode, raw in (("quarter", "0.25"), ("default", None)):
            env = {"UNRELATED": "preserve"}
            if raw is not None:
                env[FACTOR] = raw
            before = dict(env)
            with self.subTest(mode=mode):
                subject.factor_contract(mode, MappingProxyType(env), raw)
                self.assertEqual(env, before)

    def test_mode_and_entry_value_must_match_exactly(self):
        cases = (("quarter", None), ("default", "0.25"),
                 ("quarter", ".25"), ("quarter", "0.250"),
                 ("quarter", "0.0625"), ("quarter", "1"),
                 ("default", ""), ("unknown", None))
        for mode, raw in cases:
            env = {} if raw is None else {FACTOR: raw}
            with self.subTest(mode=mode, raw=raw), self.assertRaises(REFUSAL):
                subject.factor_contract(mode, MappingProxyType(env), raw)

    def test_environment_drift_since_import_is_rejected_without_mutation(self):
        for mode, raw, imported in (("quarter", "0.25", None),
                                    ("default", None, "0.25"),
                                    ("quarter", "0.25", "0.0625")):
            env = {} if raw is None else {FACTOR: raw}
            before = dict(env)
            with self.subTest(mode=mode, imported=imported), self.assertRaises(REFUSAL):
                subject.factor_contract(mode, MappingProxyType(env), imported)
            self.assertEqual(env, before)


class StartContract(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 11, 3, 19, tzinfo=timezone.utc).timestamp()
        self.token = dict(schema="cat-fast-pilot-start/1", pid=23, supervisorPid=17,
                          jobCommitLimitBytes=8 * 2**30,
                          issuedUtc=datetime.fromtimestamp(self.now - 10, timezone.utc).isoformat())
        self.job = dict(inAnyJob=True, memoryLimitsKnown=True,
                        jobMemoryLimitEnabled=True, jobMemoryLimit=8 * 2**30)

    def validate(self, token=None, job=None, now=None):
        return subject.validate_start(self.token if token is None else token, 23, 17,
                                      self.job if job is None else job,
                                      self.now if now is None else now)

    def test_exact_actual_eight_gib_and_bounded_smaller_job(self):
        self.assertEqual(self.validate(), 8 * 2**30)
        token, job = copy.deepcopy(self.token), dict(self.job)
        token["jobCommitLimitBytes"] = job["jobMemoryLimit"] = 2**30
        self.assertEqual(self.validate(token, job), 2**30)

    def test_identity_schema_and_integer_budget_refuse(self):
        for key, value in (("schema", "foreign/1"), ("pid", 24),
                           ("pid", 23.), ("supervisorPid", 18),
                           ("jobCommitLimitBytes", True), ("jobCommitLimitBytes", 0),
                           ("jobCommitLimitBytes", 8 * 2**30 + 1)):
            token = dict(self.token, **{key: value})
            with self.subTest(key=key, value=value), self.assertRaises(REFUSAL):
                self.validate(token)

    def test_matching_enabled_actual_job_is_required(self):
        for changed in (dict(jobMemoryLimitEnabled=False),
                        dict(jobMemoryLimit=8 * 2**30 - 1)):
            with self.subTest(changed=changed), self.assertRaises(REFUSAL):
                self.validate(job=dict(self.job, **changed))

    def test_freshness_boundaries_and_future_token(self):
        issued = datetime.fromisoformat(self.token["issuedUtc"]).timestamp()
        self.assertEqual(self.validate(now=issued), 8 * 2**30)
        self.assertEqual(self.validate(now=issued + 600), 8 * 2**30)
        for now in (issued - .001, issued + 600.001):
            with self.subTest(now=now), self.assertRaises(REFUSAL):
                self.validate(now=now)


class Library:
    """Only the append list resolution boundary is simulated."""
    def __init__(self, materials):
        self.materials, self.calls = materials, []

    def load(self, path, *, link):
        self.calls.append((path, link))
        owner = self

        class Scope:
            def __enter__(self):
                self.dest = NS(materials=[])
                return NS(materials=list(owner.materials)), self.dest

            def __exit__(self, *exc):
                if exc[0] is None:
                    self.dest.materials = [owner.materials[name] for name in self.dest.materials]
                return False

        return Scope()


class AppendIsolation(unittest.TestCase):
    def setUp(self):
        self.material = NS(name="Pinned", use_nodes=True,
                           node_tree=NS(nodes=[NS(type="TEX_COORD", object=None)]))
        self.library = Library({"Pinned": self.material})
        self.bpy = NS(data=NS(filepath="", libraries=self.library, materials={"Pinned": self.material}),
                      context=NS(scene=NS(objects={})))
        source = ROOT / "art/cataphract/production/full_variants_20261028/loadout.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        matches = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                   and node.name == "append_materials"]
        self.assertEqual(len(matches), 1)
        self.actual_function = ast.unparse(matches[0])

    def test_exact_existing_function_runs_without_any_module_body(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "isolated_loadout.py"
            path.write_text("raise AssertionError('module body executed')\n"
                            "def unrelated():\n    raise AssertionError('unrelated called')\n"
                            + self.actual_function + "\n", encoding="utf-8")
            function = subject.append_function(path, self.bpy)
            scene = Path(temporary) / "source.blend"
            self.assertEqual(function(scene, ["Pinned"]), [self.material])
            self.assertEqual(self.library.calls, [(str(scene), False)])
            self.assertEqual(function.__name__, "append_materials")
            self.assertEqual(Path(function.__code__.co_filename), path)

    def test_actual_function_missing_name_and_self_append_paths(self):
        source = ROOT / "art/cataphract/production/full_variants_20261028/loadout.py"
        function = subject.append_function(source, self.bpy)
        with self.assertRaises(AssertionError):
            function(Path("missing.blend"), ["Absent"])
        self.library.calls.clear()
        scene = Path("owned_same_source.blend").resolve()
        self.bpy.data.filepath = str(scene)
        self.assertEqual(function(scene, ["Pinned"]), [self.material])
        self.assertEqual(self.library.calls, [])

    def test_missing_or_ambiguous_append_function_refuses_without_execution(self):
        for source in ("raise AssertionError('module executed')\n",
                       self.actual_function + "\n" + self.actual_function + "\n"):
            with self.subTest(duplicate="def append_materials" in source), \
                    tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary) / "unqualified_loadout.py"
                path.write_text(source, encoding="utf-8")
                with self.assertRaises(REFUSAL):
                    subject.append_function(path, self.bpy)
        self.assertEqual(self.library.calls, [])


class FieldContract(unittest.TestCase):
    def test_tiny_native_fields_are_primitive_read_only_metadata(self):
        fields = tiny_fields()
        before = [x.copy() for x in fields]
        record = subject.frame_record(fields, np, extent=SMALL)
        self.assertTrue(primitive(record))
        for old, actual in zip(before, fields):
            np.testing.assert_array_equal(old, actual)

    def test_shape_dtype_and_plain_tuple_refuse(self):
        fields = tiny_fields()
        cases = [tuple(fields), fields._replace(rgba=fields.rgba[..., :3]),
                 fields._replace(aid=fields.aid[..., None]),
                 fields._replace(team=np.zeros((3, 2), np.float32)),
                 fields._replace(weight=fields.weight.astype(np.float64))]
        for index, invalid in enumerate(cases):
            with self.subTest(case=index), self.assertRaises(REFUSAL):
                subject.frame_record(invalid, np, extent=SMALL)

    def test_each_field_rejects_nonfinite_values(self):
        for name in NativeFields._fields:
            fields = tiny_fields()
            changed = getattr(fields, name).copy()
            changed.flat[0] = np.nan if name in ("rgba", "aid") else np.inf
            with self.subTest(field=name), self.assertRaises(REFUSAL):
                subject.frame_record(fields._replace(**{name: changed}), np, extent=SMALL)

    def test_alpha_and_coverage_outside_unit_interval_refuse(self):
        for name, bad in (("rgba", -.01), ("rgba", 1.01),
                          ("weight", -.01), ("weight", 1.01)):
            fields = tiny_fields()
            changed = getattr(fields, name).copy()
            if name == "rgba":
                changed[..., 3] = bad
            else:
                changed[...] = bad
            with self.subTest(field=name, bad=bad), self.assertRaises(REFUSAL):
                subject.frame_record(fields._replace(**{name: changed}), np, extent=SMALL)


class WeakRenderer:
    def __init__(self, markers=(.5, .125, .125), *, fail_at=None):
        self.markers, self.fail_at = markers, fail_at
        self.calls = 0
        self.refs, self.live_before = [], []

    def render(self):
        gc.collect()
        self.live_before.append([sum(ref() is not None for ref in frame) for frame in self.refs])
        self.calls += 1
        if self.calls == self.fail_at:
            raise RuntimeError("controlled render failure")
        fields = tiny_fields(self.markers[self.calls - 1])
        self.refs.append([weakref.ref(value) for value in fields])
        return fields, dict(sequence=self.calls, seconds=.001 * self.calls,
                            render_calls=1, finish_calls=1, errors=[])


class ThreeJobs(unittest.TestCase):
    def test_warmup_then_last_two_repeat_without_archive_or_extra_frames(self):
        manager, emitted = WeakRenderer(), []
        with patch.object(np, "savez", side_effect=AssertionError("archive inside run_frames")), \
                patch.object(np, "savez_compressed", side_effect=AssertionError("archive inside run_frames")):
            last, rows, repeat = subject.run_frames(manager, np, emitted.append, extent=SMALL)
        self.assertEqual(manager.calls, 3)
        self.assertEqual([row["label"] for row in rows], ["warmup", "repeat_0", "repeat_1"])
        self.assertEqual(emitted, rows)
        self.assertTrue(primitive(rows) and primitive(repeat))
        self.assertEqual(set(repeat), set(NativeFields._fields))
        self.assertTrue(all(row["bit_changes"] == 0 and row["max_abs"] == 0 for row in repeat.values()))
        np.testing.assert_array_equal(last.rgba[..., 0], np.full((2, 3), .375, np.float32))
        self.assertEqual(manager.live_before[1], [0])
        self.assertEqual(manager.live_before[2], [0, 4])
        gc.collect()
        self.assertTrue(all(ref() is None for refs in manager.refs[:2] for ref in refs))
        self.assertTrue(all(ref() is not None for ref in manager.refs[2]))

    def test_repeat_compares_measured_jobs_and_reports_real_differences(self):
        last, rows, repeat = subject.run_frames(WeakRenderer((.5, 0., .125)), np,
                                                lambda row: None, extent=SMALL)
        self.assertGreater(repeat["rgba"]["bit_changes"], 0)
        self.assertAlmostEqual(repeat["rgba"]["max_abs"], .125)
        self.assertTrue(all(repeat[name]["bit_changes"] == 0
                            for name in ("aid", "weight", "team")))

    def test_render_failure_stops_without_retry_or_archive(self):
        for failed_job in (1, 2, 3):
            manager, emitted = WeakRenderer(fail_at=failed_job), []
            with self.subTest(job=failed_job), self.assertRaisesRegex(RuntimeError, "controlled render failure"):
                subject.run_frames(manager, np, emitted.append, extent=SMALL)
            self.assertEqual(manager.calls, failed_job)
            self.assertEqual(len(emitted), failed_job - 1)

    def test_invalid_second_frame_stops_before_third_render(self):
        manager, emitted = WeakRenderer(), []
        original = manager.render

        def render():
            fields, receipt = original()
            if manager.calls == 2:
                fields.team.flat[0] = np.nan
            return fields, receipt

        manager.render = render
        with self.assertRaises(REFUSAL):
            subject.run_frames(manager, np, emitted.append, extent=SMALL)
        self.assertEqual(manager.calls, 2)
        self.assertEqual([row["label"] for row in emitted], ["warmup"])

    def test_evidence_failure_stops_before_further_render_jobs(self):
        manager = WeakRenderer()

        def emit(row):
            raise RuntimeError("controlled evidence failure")

        with self.assertRaisesRegex(RuntimeError, "controlled evidence failure"):
            subject.run_frames(manager, np, emit, extent=SMALL)
        self.assertEqual(manager.calls, 1)


class SourceClosure(unittest.TestCase):
    def test_actual_executed_ast_and_readback_dependencies_are_pinned(self):
        import execution_inputs
        seen = []

        def committed(root, ref, path):
            self.assertEqual(root, ROOT)
            self.assertEqual(ref, "a" * 40)
            seen.append(path)
            return (root / path).read_bytes().replace(b"\r\n", b"\n")

        with patch.object(execution_inputs, "git_blob", side_effect=committed):
            rows = subject.source_pins("a" * 40)
        required = {"gpu_queue_probe.py", "cycles_callback_probe.py", "cycles_readback_probe.py",
                    "cycles_readback.py", "buffers.py", "execution_inputs.py",
                    "variant_materials.py", "native_node_groups.py", "shield_library_cache.py",
                    "system_probe.py", "loadout.py"}
        self.assertTrue(required.issubset({Path(path).name for path in rows}))
        self.assertEqual(set(seen), set(rows))

    def test_compiled_append_source_drift_refuses(self):
        import execution_inputs
        appender = subject.APPENDER.relative_to(ROOT).as_posix()

        def committed(root, ref, path):
            if path == appender:
                return b"changed source closure\n"
            return (root / path).read_bytes().replace(b"\r\n", b"\n")

        with patch.object(execution_inputs, "git_blob", side_effect=committed), \
                self.assertRaises(REFUSAL):
            subject.source_pins("a" * 40)


class ImportGuard(unittest.TestCase):
    def test_import_does_not_start_cli_load_blender_or_actor_modules(self):
        code = ("import sys; sys.argv=['gpu_queue_probe.py','--invalid-never-parse']; "
                "import gpu_queue_probe; "
                "assert 'bpy' not in sys.modules; assert 'loadout' not in sys.modules; "
                "assert 'selective' not in sys.modules")
        result = subprocess.run([sys.executable, "-B", "-c", code], cwd=HERE,
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
