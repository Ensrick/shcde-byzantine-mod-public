"""Finite capacity-worker lifecycle/coverage tests, with no Blender/assets.

The fake capture substitutes native rendering only. Real planning and native
light-link, image, PBR, GPU, memory and visual qualification belong to the pilot.
"""
import ast
import copy
import importlib.util
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("capacity_worker_under_test", HERE/"capacity_probe.py")
worker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(worker)


def planner(boxes, *, max_entries, **unused):
    keys = sorted(boxes)
    return tuple(NS(width=1536, height=48,
        placements=tuple((key, 4+8*i, 4) for i, key in enumerate(keys[n:n+max_entries])))
        for n in range(0, len(keys), max_entries))


def fields():
    rgba = np.zeros((4, 5, 4), np.float32)
    rgba[1:3, 1:4] = (.25, .5, .75, 1.)
    depth = np.full((4, 5), np.inf, np.float32)
    depth[1:3, 1:4] = 30.
    team = rgba[:, :, 3].copy()
    return rgba, depth, team


class FakeCapture:
    def __init__(self, count=10):
        self.base_cases = {"case_"+str(i): {} for i in range(count)}
        self.entry_views = {case+"__face_"+str(f): (case, f)
                            for case in self.base_cases for f in range(8)}
        self.max_pixels = worker.FILM_PIXELS
        self.max_output_pixels = worker.OUTPUT_PIXELS
        self.tile_width, self.max_contexts = 1536, 17
        self.calls, self.groups, self.requested = 0, [], []
        self.fail_capacity, self.empty_pair, self.fail_singleton = None, None, False

    def _boxes(self, entries):
        return {key: (10, 10, 5, 4) for key in entries}

    def diagnostics(self):
        return dict(render_calls=self.calls, last_batches=self.groups)

    def batch_faces(self, requested=None):
        self.requested.append((self.max_contexts, requested))
        if self.fail_capacity == self.max_contexts or (requested and self.fail_singleton):
            raise RuntimeError("Injected native render failure")
        lookup = {pair: entry for entry, pair in self.entry_views.items()}
        entries = list(self.entry_views) if requested is None else [lookup[pair] for pair in requested]
        plans = planner(self._boxes(entries), max_entries=self.max_contexts)
        self.groups = [dict(width=p.width, height=p.height,
            placements=[list(v) for v in p.placements], entries=len(p.placements),
            max_contexts=self.max_contexts, actual_clip_end=3400.) for p in plans]
        self.calls += len(plans)
        result = {}
        for entry in entries:
            pair = self.entry_views[entry]
            arrays = fields()
            if pair == self.empty_pair: arrays[0][:] = 0
            result[pair] = (b"CLY1fake", dict(case=pair[0], facing=pair[1]), arrays)
        return result


def compare(a, b):
    return dict(alpha_equal=np.array_equal(a[0][:, :, 3], b[0][:, :, 3]),
                team_equal=np.array_equal(a[2], b[2]))


class CoverageTests(unittest.TestCase):
    def test_every_packet_has_matching_identity_alpha_and_finite_depth(self):
        pair = ("a", 0)
        arrays = fields()
        rendered = {pair: (b"CLY1", dict(case="a", facing=0), arrays)}
        rows = worker.checked_coverage(rendered, {pair})
        self.assertEqual(rows[0]["covered_pixels"], 6)
        with self.assertRaises(RuntimeError): worker.checked_coverage(rendered, {("b", 0)})
        rendered[pair][1]["facing"] = 1
        with self.assertRaises(RuntimeError): worker.checked_coverage(rendered, {pair})
        rendered[pair][1]["facing"] = 0
        arrays[1][1, 1] = np.inf
        with self.assertRaises(RuntimeError): worker.checked_coverage(rendered, {pair})
        arrays[1][1, 1] = 30
        arrays[0][:] = 0
        with self.assertRaises(RuntimeError): worker.checked_coverage(rendered, {pair})

    def test_wrong_dtype_and_shape_are_not_native_fields(self):
        pair = ("a", 0)
        for arrays in ((fields()[0].astype(np.float64), *fields()[1:]),
                       (fields()[0], fields()[1][:2], fields()[2])):
            with self.assertRaises(RuntimeError):
                worker.checked_coverage({pair:(b"x",dict(case="a", facing=0),arrays)}, {pair})

    def test_preflight_checks_actual_facings_and_all_three_pixel_bounds(self):
        c = FakeCapture()
        boxes, plans, refs = worker.preflight(c, planner)
        self.assertEqual([len(p.placements) for p in plans[32]], [32, 32, 16])
        self.assertEqual([len(p.placements) for p in plans[63]], [63, 17])
        self.assertLessEqual(len(refs), 10)
        self.assertEqual(set(boxes), set(c.entry_views))
        c.entry_views.pop(next(iter(c.entry_views)))
        with self.assertRaises(ValueError): worker.preflight(c, planner)
        c = FakeCapture(); c.max_pixels += 1
        with self.assertRaises(ValueError): worker.preflight(c, planner)
        c = FakeCapture(); c.max_output_pixels += 1
        with self.assertRaises(ValueError): worker.preflight(c, planner)
        c = FakeCapture(); c._boxes = lambda entries: {e:(10,10,1000,1000) for e in entries}
        with self.assertRaises(ValueError): worker.preflight(c, planner)
        c = FakeCapture(); c._boxes = lambda entries: {e:(10,10,700,400) for e in entries}
        c.entry_views = {e:p for e,p in c.entry_views.items() if p[0] == "case_0"}
        c.base_cases = {"case_0": {}}
        # Eight full crops fit8M, but the singleton boundary pair exceeds2M
        # only when the injected plan forces every view into its own group.
        def one_per_group(boxes, **kwargs): return planner(boxes, max_entries=1)
        with self.assertRaises(ValueError): worker.preflight(c, one_per_group)


class LifecycleTests(unittest.TestCase):
    def test_actual_two_capacities_same_snapshot_references_and_final_restore(self):
        c = FakeCapture()
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            result = worker.run_capacities(c, out, planner, compare,
                allocation=lambda: dict(actual_staged_contexts=len(c.entry_views)))
            self.assertEqual(c.max_contexts, 17)
            self.assertEqual([p["capacity"] for p in result["passes"]], [32, 63])
            self.assertEqual([p["actual_render_calls"] for p in result["passes"]], [3, 2])
            self.assertEqual([len(p["coverage"]) for p in result["passes"]], [80, 80])
            self.assertEqual(result["actual_render_calls"], 5)
            refs = result["boundary_references"]
            self.assertTrue(refs)
            self.assertEqual(result["independent_reference_render_calls"], len(refs))
            self.assertEqual(len(list(out.glob("*.cly"))), 160)
            self.assertEqual(len(list(out.glob("*.npz"))), 2*len(refs))
            self.assertFalse(result["native_capacity_qualified"])
            for ref in refs:
                self.assertFalse(ref["same_film"])
                self.assertEqual(ref["actual_render_calls"], 1)
                self.assertTrue(all(control["fields"]["alpha_equal"] for control in ref["controls"]))
            self.assertEqual(c.calls, 5+len(refs))
            self.assertEqual([cap for cap, request in c.requested[:2]], [32, 63])
            self.assertTrue(all(cap == 32 and len(request) == 1 for cap, request in c.requested[2:]))

    def test_failure_in_optin_render_or_reference_restores_callers_capacity(self):
        for stage in ("capacity", "reference", "coverage", "plan"):
            with self.subTest(stage=stage), tempfile.TemporaryDirectory() as directory:
                c = FakeCapture()
                if stage == "capacity": c.fail_capacity = 63
                if stage == "reference": c.fail_singleton = True
                if stage == "coverage": c.empty_pair = ("case_0", 0)
                plan = planner
                if stage == "plan":
                    def plan(boxes, **kwargs):
                        rows = list(planner(boxes, **kwargs))
                        rows[0].placements = tuple(reversed(rows[0].placements))
                        return tuple(rows)
                with self.assertRaises(RuntimeError):
                    worker.run_capacities(c, Path(directory), plan, compare)
                self.assertEqual(c.max_contexts, 17)

    def test_no_existing_evidence_is_overwritten_and_capacity_is_restored(self):
        c = FakeCapture()
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            existing = out/"capacity_32_case_0_f0.cly"
            existing.write_bytes(b"approved evidence")
            with self.assertRaises(FileExistsError): worker.run_capacities(c, out, planner, compare)
            self.assertEqual(existing.read_bytes(), b"approved evidence")
            self.assertEqual(c.max_contexts, 17)


class EvidenceTests(unittest.TestCase):
    def test_real_rna_ownership_and_light_links_reported_without_memory_claim(self):
        col = NS(name="one", objects=[1, 2])
        light = NS(name="key", hide_render=False,
                   light_linking=NS(receiver_collection=col, blocker_collection=col))
        c = NS(tile_lights={"a":[light]}, tile_collections={"a":col},
               tiles={"a":{"body":object()}}, clones={"body":object()}, tile_geometry={"m":object()})
        data = NS(**{name:[1,2,3] for name in ("objects","meshes","materials","lights","collections","images")})
        row = worker.staged_allocations(c, data)
        self.assertEqual(row["staged_contexts"], 1)
        self.assertEqual(row["contexts"][0]["lights"][0]["receiver"], "one")
        self.assertEqual(row["contexts"][0]["lights"][0]["blocker"], "one")
        self.assertEqual(row["blender_datablocks"]["meshes"], 3)
        self.assertIn("Not exposed", row["kernel_receiver_blocker_set_counts"])

    def test_log_scan_records_overflow_and_does_not_claim_exit_coverage(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"stdout.log"
            path.write_text("normal\nWarning: too many light linking sets\nERROR failure\n")
            row = worker.scan_logs([path, Path(directory)/"missing.log"])
            self.assertEqual(len(row["logs"][0]["matching_lines"]), 2)
            self.assertFalse(row["logs"][1]["exists"])
            self.assertTrue(row["postexit_full_log_scan_required"])
            self.assertFalse(row["zero_link_set_loss_qualified"])

    def test_all_executed_local_helpers_are_pinned_to_one_declared_commit(self):
        expected = {"capacity_probe.py", "view_batch.py", "selective.py", "snapshot.py", "buffers.py",
                    "source_refs.py", "prepared_refs.py", "material_probe.py", "view_probe.py",
                    "samefilm_probe.py", "system_probe.py", "efficient_capture.py",
                    "redundant_writes.py", "speed_capture.py", "cache_capture.py", "policy.py"}
        self.assertEqual({p.name for p in worker.HELPERS}, expected)
        calls = []
        def committed(command, **kwargs):
            calls.append(command)
            path = worker.ROOT/command[-1].split(":", 1)[1]
            return path.read_bytes().replace(b"\r\n",b"\n")
        with patch.object(worker.subprocess, "check_output", side_effect=committed):
            result = worker.pin_sources("a"*40)
        self.assertEqual(len(result), len(expected))
        self.assertTrue(all(c[-1].startswith("a"*40+":") for c in calls))
        with patch.object(worker.subprocess, "check_output", return_value=b"different"):
            with self.assertRaises(RuntimeError): worker.pin_sources("a"*40)

    def test_gate_before_native_imports_one_snapshot_no_quality_setting_mutations(self):
        tree = ast.parse((HERE/"capacity_probe.py").read_text(encoding="utf-8"))
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        native = {"bpy", "numpy", "view_batch", "source_refs", "view_probe", "samefilm_probe"}
        topimports = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
        self.assertFalse(any((n.module in native if isinstance(n,ast.ImportFrom)
            else any(a.name in native for a in n.names)) for n in topimports))
        gate = next(n.lineno for n in ast.walk(main) if isinstance(n,ast.Call)
            and ast.unparse(n.func) == "await_start")
        pin = next(n.lineno for n in ast.walk(main) if isinstance(n,ast.Call)
            and ast.unparse(n.func) == "pin_sources")
        for n in ast.walk(main):
            if (isinstance(n,ast.ImportFrom) and n.module in native or isinstance(n,ast.Import)
                    and any(a.name in native for a in n.names)):
                self.assertGreater(n.lineno, gate)
                self.assertGreater(n.lineno, pin)
        calls = [ast.unparse(n.func) for n in ast.walk(main) if isinstance(n,ast.Call)]
        self.assertEqual(calls.count("capture.snapshot"), 1)
        self.assertIn("run_capacities", calls)
        targets = [ast.unparse(target) for n in ast.walk(tree) if isinstance(n,ast.Assign) for target in n.targets]
        self.assertFalse(any(any(term in t for term in
            (".samples", ".max_bounces", ".diffuse_bounces", ".glossy_bounces", ".transparent_max_bounces"))
            for t in targets))


if __name__ == "__main__":
    unittest.main()
