"""Causal diagnostic boundaries; actual pool methods, fake native fields only.

No test here establishes Cycles repeat behavior, transport fidelity or RAM.
"""
import ast
import copy
from contextlib import contextmanager
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import MethodType, SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import raw_depth_probe as subject
from buffers import NativeFields
from native_packet import encode, quantize_depth_mm
from test_hybrid_batch import capture, pool, prepare_stream, view


class PlanSelectionTests(unittest.TestCase):
    def cap(self):
        return prepare_stream(capture(selected=["horse_Bay"], max_contexts=3, tile_width=64))

    def test_selected_original_plan_retains_complete_packing_and_positions(self):
        cap = self.cap()
        expected = view.plan_batches(cap._boxes(cap.entry_views), width=64,
                                    max_pixels=cap.max_pixels, max_entries=3)
        original, actual = cap._render_arm, []
        def render(plan, boxes, arm, active):
            actual.append((plan, boxes.copy(), dict(active)))
            return original(plan, boxes, arm, active)
        cap._render_arm = render
        rows = []
        report = cap.stream_views(lambda *args: rows.append(args[:2]), plan_indices=(1,))
        self.assertEqual(actual[0][0], expected[1])
        self.assertEqual(tuple(actual[0][2]), tuple(entry for entry, _, _ in expected[1].placements))
        self.assertEqual(report["views"], 3)
        self.assertEqual(cap.stage_calls, [tuple(entry for entry, _, _ in expected[1].placements)])
        selected_boxes = {next(iter(actual[0][2])): next(iter(actual[0][1].values()))}
        self.assertEqual(len(actual[0][1]), 8)  # Complete inventory boxes survived selection.
        self.assertNotEqual(view.plan_batches(selected_boxes, width=64, max_entries=3)[0], expected[1])

    def test_all_plan_validators_run_before_any_pool_stage_and_can_refuse(self):
        cap, events = self.cap(), []
        def validate(index, plan, boxes):
            self.assertEqual(cap.stage_calls, [])
            events.append(index)
            if index == 2:
                raise RuntimeError("Original layout mismatch")
        with self.assertRaisesRegex(RuntimeError, "layout mismatch"):
            cap.stream_views(lambda *a: self.fail("No output"), plan_indices=(0, 2), plan_validator=validate)
        self.assertEqual(events, [0, 2])
        self.assertEqual(cap.stage_calls, [])
        self.assertFalse(cap.fields.mute)

    def test_bad_indices_or_requested_repacking_refuse_before_pool(self):
        for indices, requested in (((), None), ((True,), None), ((0, 0), None),
                ((-1,), None), ((99,), None), ([0], None), ((0,), ["horse_Bay__face_0"])):
            cap = self.cap()
            with self.subTest(indices=indices), self.assertRaises(ValueError):
                cap.stream_views(lambda *a: None, plan_indices=indices, requested=requested)
            self.assertEqual(cap.stage_calls, [])

    def test_observer_exception_uses_existing_stream_restoration(self):
        cap = self.cap()
        before = copy.deepcopy(cap.cfg), vars(cap.s.render).copy(), cap.cam.cam.data.ortho_scale
        def render(plan, boxes, arm, active, *, field_observer):
            field_observer(NativeFields(*(np.zeros((2, 2), np.float32) for _ in range(4))))
        cap._render_arm = render
        def observe(*args):
            raise RuntimeError("Raw observer failed")
        with self.assertRaisesRegex(RuntimeError, "observer failed"):
            cap.stream_views(lambda *a: None, plan_indices=(0,), field_observer=observe)
        self.assertEqual((cap.cfg, vars(cap.s.render), cap.cam.cam.data.ortho_scale), before)
        self.assertFalse(cap.fields.mute)

    def test_actual_read_observer_block_borrows_readonly_views_without_mutating_fields(self):
        tree = ast.parse((HERE/"hybrid_batch.py").read_text())
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "_Pool")
        method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "_render_arm")
        block = next(n for n in method.body if isinstance(n, ast.If)
                     and ast.unparse(n.test) == "field_observer is not None")
        source = NativeFields(np.arange(16, dtype=np.float32).reshape(2, 2, 4),
                              *(np.arange(4, dtype=np.float32).reshape(2, 2) for _ in range(3)))
        before, calls = [v.tobytes() for v in source], []
        def observer(values):
            calls.append(1)
            self.assertIsInstance(values, NativeFields)
            for borrowed, original in zip(values, source):
                self.assertTrue(np.shares_memory(borrowed, original))
                self.assertFalse(borrowed.flags.writeable)
                with self.assertRaises(ValueError):
                    borrowed.flat[0] = 99
        exec(compile(ast.Module(body=[block], type_ignores=[]), "actual_pool_observer", "exec"),
             dict(fields=source, field_observer=observer))
        self.assertEqual(calls, [1])
        self.assertEqual([v.tobytes() for v in source], before)


@contextmanager
def small_archives():
    # Fake 8-square films test storage/math boundaries only, never native values.
    members = {index: (target,) for index, target in subject.TARGETS.items()}
    with patch.dict(subject.FILMS, {index: (8, 8) for index in subject.TARGETS}), \
         patch.dict(subject.MEMBERS, members), \
         patch.dict(subject.POINTS, {index: (12, 14) for index in subject.TARGETS}):
        yield


def emit_archive(directory, label, depth):
    entries = {"e"+str(index): target for index, target in subject.TARGETS.items()}
    cycles = NS(seed=0, use_animated_seed=False, samples=64, use_adaptive_sampling=False,
        use_denoising=False, pixel_filter_type="BLACKMAN_HARRIS", filter_width=.75,
        max_bounces=12, diffuse_bounces=4, glossy_bounces=4, transmission_bounces=12,
        transparent_max_bounces=8, volume_bounces=0, caustics_reflective=True,
        caustics_refractive=True, sample_clamp_direct=0., sample_clamp_indirect=10.)
    cap = NS(entry_views=entries, phase=96,
        s=NS(cycles=cycles, render=NS(resolution_x=8, resolution_y=8, resolution_percentage=100,
            engine="CYCLES", use_compositing=True, use_sequencer=False, use_persistent_data=True)),
        tiles={0:{"body":NS(matrix_world=np.eye(4))}},
        _slots=[dict(lights=[NS(matrix_world=np.eye(4))])],
        cam=NS(cam=NS(matrix_world=np.eye(4), data=NS(ortho_scale=1., clip_end=3400.))))
    archive = subject.TargetArchive(cap, directory/label, label, np, quantize_depth_mm)
    for index in subject.TARGETS:
        entry="e"+str(index)
        archive.preflight(index,NS(width=8,height=8,placements=((entry,1,1),)),{entry:(10,12,6,6)})
    for index, target in subject.TARGETS.items():
        entry = "e"+str(index)
        rgba = np.zeros((8, 8, 4), np.float32)
        rgba[2:6, 2:6] = [.25, .5, .125, 1]
        weight = rgba[:, :, 3].copy()
        fields = NativeFields(rgba, weight*np.float32(depth), weight, weight*np.float32(.8884))
        for array in fields:
            array.flags.writeable = False
        plan = NS(width=8, height=8, placements=((entry, 1, 1),))
        archive.observe(index, plan, {entry: (10, 12, 6, 6)}, fields)
        crop = rgba[1:7, 1:7].copy()
        d = np.divide(fields.aid[1:7, 1:7], weight[1:7, 1:7],
                      out=np.full((6, 6), np.inf, np.float32), where=weight[1:7, 1:7] > 0)
        team = fields.team[1:7, 1:7].copy()
        packet, info = encode(crop, d, team, (10, 12))
        info.update(origin=[10, 12], case=target[0], facing=target[1])
        archive.consume(*target, packet, info, (crop, d, team), {})
    return archive.finish()


class ArchiveTests(unittest.TestCase):
    def test_actual_original_receipt_memberships_dimensions_are_pinned(self):
        receipt = json.loads((HERE.parents[1]/"_work/cataphract-fast-export-20261102/"
            "native_composer_source/DIRECT_DEPTH_CAUSAL_AUDIT.json").read_text())
        for row in receipt["proposed_finite_raw_control"]["films"]:
            index = row["zero_based_original_batch"]
            self.assertEqual(tuple(row["film"]), subject.FILMS[index])
            self.assertEqual(tuple(map(tuple, row["complete_plan_entries"])), subject.MEMBERS[index])
        self.assertEqual(sum(map(len, subject.MEMBERS.values())), 59)

    def test_changed_membership_or_film_refuses_before_raw_archive(self):
        index = 4
        entries = {str(i): target for i, target in enumerate(subject.MEMBERS[index])}
        cap = NS(entry_views=entries)
        placements = tuple((entry, i, 0) for i, entry in enumerate(entries))
        boxes = {entry: (2, 2, 6, 6) for entry in entries}
        self.assertEqual(subject.plan_proof(cap, index, NS(width=1024, height=871,
            placements=placements), boxes)["original_plan_index"], 4)
        for width, height, rows in ((1024, 872, placements), (1024, 871, placements[::-1]),
                                    (1024, 871, placements[:-1])):
            with self.assertRaises(RuntimeError):
                subject.plan_proof(cap, index, NS(width=width, height=height, placements=rows), boxes)

    def test_archives_preserve_raw_bits_norm_packet_and_known_quantization_flip(self):
        with tempfile.TemporaryDirectory() as directory, small_archives():
            out = Path(directory)
            low = np.nextafter(np.float32(29.2765), np.float32(-np.inf))
            high = np.nextafter(np.float32(29.2765), np.float32(np.inf))
            for label, depth in zip(subject.ARMS, (low, low, high, high, low)):
                rows = emit_archive(out, label, depth)
                for row in rows:
                    path = out/label/row["raw_file"]
                    self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), row["raw_sha256"])
                    self.assertEqual(row["sample"]["depth"], float(depth))
                    self.assertEqual(row["sample"]["depth_mm"], 29276 if depth == low else 29277)
                    self.assertEqual(row["sample"]["rgba"], [.25, .5, .125, 1])
                    self.assertTrue((out/row["packet"]["file"]).is_file())
            comparison = subject.compare_archives(out, np)["comparisons"]
            self.assertEqual(comparison[0]["targets"][0]["fields"]["raw_aid"]["changed_bits"], 0)
            self.assertGreater(comparison[3]["targets"][0]["fields"]["normalized_depth_mm"]["changed_bits"], 0)
            self.assertEqual(comparison[3]["targets"][0]["fields"]["raw_rgba"]["changed_bits"], 0)

    def test_plain_hash_requires_contiguous_native_fields(self):
        a = np.arange(12, dtype=np.float32).reshape(3, 4)
        self.assertEqual(subject.array_proof(a)["sha256"], hashlib.sha256(a.tobytes()).hexdigest())
        with self.assertRaisesRegex(RuntimeError, "contiguous"):
            subject.array_proof(a[:, ::2])

    def test_total_target_budget_refuses_during_preflight_before_raw_output(self):
        with tempfile.TemporaryDirectory() as directory, small_archives(), patch.object(subject,"MAX_TARGET_PIXELS",70):
            cap=NS(entry_views={str(index):target for index,target in subject.TARGETS.items()})
            archive=subject.TargetArchive(cap,Path(directory)/"trial","trial",np,quantize_depth_mm)
            for index in (4,8):
                plan=NS(width=8,height=8,placements=((str(index),1,1),))
                if index==4:archive.preflight(index,plan,{str(index):(10,12,6,6)})
                else:
                    with self.assertRaisesRegex(RuntimeError,"200k pixel proof budget"):
                        archive.preflight(index,plan,{str(index):(10,12,6,6)})
            self.assertFalse(list(archive.out.glob("*.npz")))

    def test_same_plan_changed_seed_is_refused_even_when_archived_fields_match(self):
        with tempfile.TemporaryDirectory() as directory, small_archives():
            out=Path(directory)
            for label in subject.ARMS:
                emit_archive(out,label,np.float32(29.276))
            path=out/subject.ARMS[1]/"TARGETS.json"
            metadata=json.loads(path.read_text())
            metadata["targets"][0]["actual_render_state"]["semantic"]["cycles"]["seed"]=1
            path.write_text(json.dumps(metadata))
            with self.assertRaisesRegex(RuntimeError,"seed or render controls changed"):
                subject.compare_archives(out,np)

    def test_finite_worker_refuses_before_shared_bootstrap_or_start(self):
        with patch.object(sys, "argv", ["worker", "--", "--full-inventory"]), \
             patch("hybrid_batch_probe.main") as shared:
            with self.assertRaises(RuntimeError):
                subject.main()
            shared.assert_not_called()

    def test_worker_selects_explicit_factory_and_pins_its_executed_helpers(self):
        argv = ["worker", "--", "--full-inventory", "--max-contexts", "32",
                "--image-residency", "inactive"]
        with patch.object(sys, "argv", argv), patch("hybrid_batch_probe.main", return_value=7) as shared:
            self.assertEqual(subject.main(), 7)
        self.assertIs(shared.call_args.kwargs["experiment_factory"], subject.RawDepthExperiment)
        self.assertEqual({p.name for p in shared.call_args.kwargs["extra_sources"]},
                         {"raw_depth_probe.py", "pool_readback.py", "cycles_readback.py"})

    def test_custom_experiment_callsite_receives_guard_without_changing_default(self):
        import hybrid_batch_probe as probe
        main = next(n for n in ast.parse(Path(probe.__file__).read_text()).body
                    if isinstance(n, ast.FunctionDef) and n.name == "main")
        body = next(n.body for n in main.body if isinstance(n, ast.Try))
        call = next(n for n in body if isinstance(n, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "result" for target in n.targets)
            and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Attribute)
            and n.value.func.attr == "run")
        index = body.index(call)
        setup = body[index-1]
        self.assertIsInstance(setup, ast.If)
        guard, cap = object(), object()
        for custom in (False, True):
            calls = []
            def factory(*args, **kwargs):
                calls.append((args, kwargs)); return NS(run=lambda: {"complete": True})
            namespace = dict(experiment_factory=factory if custom else None, PoolExperiment=factory,
                cap=cap, out=Path("out"), cases=("one",), item={"frames": [96]}, np=np,
                native=None, quantize_depth_mm=quantize_depth_mm, stages=None, mode="pbr2x",
                args=NS(reuse_cycle=False, geometry_controls=False), backend_options={},
                backend_pre_close=guard)
            exec(compile(ast.Module(body=[setup, call], type_ignores=[]), "actual_experiment_seam", "exec"), namespace)
            self.assertIs(calls[0][0][0], cap)
            self.assertEqual(calls[0][1].get("backend_pre_close"), guard if custom else None)
            self.assertEqual(namespace["result"], {"complete": True})

    def test_invalid_custom_factory_refuses_before_cli_or_heavy_import(self):
        import hybrid_batch_probe as probe
        with self.assertRaisesRegex(ValueError, "experiment factory"):
            probe.main(experiment_factory=True)


class RunnerTests(unittest.TestCase):
    def run_fixture(self, directory, *, fail_label=None):
        events, captures = [], []
        class Archive:
            def __init__(self, cap, out, label, np, quantize):
                self.label=label;cap.label=label;captures.append(self)
            def observe(self, *args): pass
            def preflight(self, *args): pass
            def consume(self, *args): pass
            def finish(self):
                return [dict(packet=dict(case=case, face=face)) for case, face in subject.TARGETS.values()]
        class Scope:
            def __init__(self, cap, mode, guard):
                self.cap,self.guard,self.record=cap,guard,{}
            def __enter__(self):
                events.append("direct_enter");self.cap.render_backend=self;return self
            def __exit__(self, *args):
                self.guard();events.append("direct_close");self.cap.render_backend=None
        cap=NS(entry_views={str(i):None for i in range(592)}, max_contexts=32, tile_width=1024,
               render_backend=None, phase=None)
        def snapshot(frame):
            cap.phase=frame;events.append(("snapshot",frame))
        def stream(consume, *, mode, plan_indices, field_observer, plan_validator):
            events.append(("stream",cap.label,cap.render_backend is not None))
            self.assertEqual(plan_indices,(4,8,23));self.assertEqual(mode,"pbr2x")
            self.assertTrue(callable(field_observer) and callable(plan_validator))
            if cap.label==fail_label:raise RuntimeError("Injected raw field failure")
            return dict(views=59)
        def guard():events.append("protected_guard");return {"protected":True}
        cap.snapshot,cap.stream_views,cap.verify,cap.stats=snapshot,stream,guard,lambda:{"fake":True}
        with patch.object(subject,"TargetArchive",Archive), \
             patch.object(subject,"compare_archives",return_value={"diagnostic_only":True}), \
             patch("pool_readback.DirectPoolReadback",Scope):
            result=subject.RawDepthExperiment(cap,directory,tuple(str(i) for i in range(74)),
                list(range(98)),np,None,quantize_depth_mm,lambda *a,**k:None,
                backend_pre_close=guard).run()
        return cap,events,result

    def test_one_snapshot_five_shared_streams_direct_pair_one_scope_stock_bookend(self):
        with tempfile.TemporaryDirectory() as directory:
            cap,events,result=self.run_fixture(Path(directory))
        self.assertTrue(result["complete"])
        self.assertEqual([e for e in events if isinstance(e,tuple) and e[0]=="snapshot"],[("snapshot",96)])
        self.assertEqual([e[1:] for e in events if isinstance(e,tuple) and e[0]=="stream"],
                         [(label,label.startswith("direct")) for label in subject.ARMS])
        self.assertEqual(events.count("direct_enter"),1);self.assertEqual(events.count("direct_close"),1)
        self.assertLess(events.index("protected_guard"),events.index("direct_close"))
        self.assertLess(events.index("direct_close"),events.index(("stream",subject.ARMS[-1],False)))
        self.assertIsNone(cap.render_backend)
        self.assertFalse(result["quality_equivalence_verified"])

    def test_failed_second_direct_arm_preserves_primary_progress_and_closes_before_return(self):
        with tempfile.TemporaryDirectory() as directory:
            cap,events,result=self.run_fixture(Path(directory),fail_label="direct_B1")
            self.assertTrue((Path(directory)/"RAW_DEPTH_PROGRESS.json").is_file())
        self.assertFalse(result["complete"]);self.assertEqual(len(result["passes"]),3)
        self.assertIn("Injected raw field failure",result["errors"][0])
        self.assertEqual(events[-2:],["protected_guard","direct_close"])
        self.assertIsNone(cap.render_backend)


if __name__ == "__main__":
    unittest.main()
