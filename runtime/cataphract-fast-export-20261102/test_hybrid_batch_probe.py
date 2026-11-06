"""Offline worker boundaries; fake native adapter, actual NumPy and CLY codec.

These tests do not establish actual Blender pool/RNA, rendering, time or RAM.
"""
import ast
import gc
import importlib.util
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
import weakref

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hybrid_batch_probe as probe
import native_scale_probe as native
from native_packet import encode, quantize_depth_mm
import allocator_cache as allocator_source
from test_allocator_cache import Bridge, fake_hash

spec = importlib.util.spec_from_file_location("worker_test_original_codec",
    HERE.parents[1]/"art/cataphract/production/full_variants_20261028/layer_packet.py")
old_codec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old_codec)


def fixture(case=probe.CORE, scale=2, role=None, phase=96):
    side = 2*scale
    role = role or ("horse" if case in probe.HORSES else "core")
    if role == "whole":
        parts = [fixture(case, scale, name, phase) for name in ("core", "horse", "shield")]
        composed, _ = native.compose(parts, side, side, np)
        rgba, team = composed[:, :, :4].astype(np.float32), composed[:, :, 4].astype(np.float32)
        depth = np.ones((side, side), np.float32)
    else:
        rgba, team = np.zeros((side, side, 4), np.float32), np.zeros((side, side), np.float32)
        depth = np.full((side, side), np.inf, np.float32)
        if role == "core":
            rgba[:, :scale] = [1 + (phase-96)*.125, 0, 0, 1]
            team[:, :scale], depth[:, :scale] = 1, 1
        elif role == "horse":
            colour = [.2, .1, .05, 1] if case == "horse_Bay" else [.8, .8, .8, 1] if case == "horse_White" else [0, 0, 1, 1]
            rgba[:, scale:] = colour
            depth[:, scale:] = 2
        elif role == "shield":
            rgba[:scale, :scale] = [0, .5, 0, .5]
            team[:scale, :scale], depth[:scale, :scale] = .25, .5
        else:
            raise ValueError(role)
    return dict(rgba=rgba, depth=depth, team=team, origin=(0, 0))


class FakeCapture:
    """Only the worker-facing stream/direct API; no pool or Blender emulation."""
    def __init__(self, cases=probe.CONTROL_CASES, *, skip_last=False, fail_direct=False, changed=False):
        self.cases, self.skip_last, self.fail_direct, self.changed = cases, skip_last, fail_direct, changed
        self.native_cfg = {"canvas": {"width": 2, "height": 2}}
        self.phase, self.snapshots, self.directs, self.live, self.streaming = None, [], [], [], 0
        self.fail_guard, self.fail_stats = False, False
        self.closed, self.fail_close = False, False
        self.close_calls = 0
        self.verify_calls = 0

    def close(self):
        self.close_calls += 1
        if self.fail_close:
            raise RuntimeError("Synthetic pool close failure")
        self.closed = True
        return dict(complete=True, remaining_owned_ids=0)

    def snapshot(self, frame):
        self.phase = frame
        self.snapshots.append(frame)

    def stream_views(self, consume, *, mode="pbr2x", requested=None):
        assert requested is None
        for index, (case, face) in enumerate((c, f) for c in self.cases for f in range(8)):
            gc.collect()
            assert not any(ref() is not None for ref in self.live), "Worker retained the prior callback's arrays"
            if self.skip_last and index == len(self.cases)*8-1:
                break
            actual = fixture(case, phase=self.phase)
            fields = tuple(actual[name] for name in ("rgba", "depth", "team"))
            packet, info = encode(*fields, actual["origin"])
            info.update(case=case, facing=face, origin=actual["origin"])
            self.live = [weakref.ref(array) for array in fields]
            consume(case, face, packet, info, fields,
                    dict(representation=mode, color=actual, geometry=actual))
            self.streaming += 1
            del actual, fields, packet, info
        return dict(callbacks=self.streaming, fake_native_boundary=True)

    def direct_reference(self, case, face, scale, *, whole=False, role=None, geometry=False):
        if self.fail_direct:
            raise RuntimeError("Synthetic direct render failure")
        self.directs.append((case, face, scale, whole, role, geometry))
        actual = fixture(case, scale, "whole" if whole else role, self.phase)
        if self.changed and scale == 2 and not whole and case == probe.CORE and role == "core":
            actual["depth"][0, 0] += .0001
        fields = tuple(actual[name] for name in ("rgba", "depth", "team"))
        return None, dict(origin=actual["origin"]), fields

    def verify(self):
        self.verify_calls += 1
        if self.fail_guard:
            raise RuntimeError("Synthetic source guard failure")
        return dict(fake_source_guard=True)

    def stats(self):
        if self.fail_stats:
            raise RuntimeError("Synthetic adapter stats failure")
        return dict(fake_native_boundary=True, snapshots=len(self.snapshots))


class FakeResidency:
    """Worker protocol only: no image, Blender, buffers_free or graph emulation."""
    def __init__(self, *getters, materials_getter=None, main_identity=None, preserved=True, unknown=False,
                 max_trees=None):
        self.getters, self.calls = getters, []
        self.materials, self.identity = materials_getter, main_identity
        self.preserved, self.unknown = preserved, unknown
        self.max_trees = max_trees
        self.begins = self.finishes = 0

    def begin_bookend(self):
        self.begins += 1
        return dict(initial_image_count=1, seconds=.01, fake_native_boundary=True)

    def finish_bookend(self):
        self.finishes += 1
        return dict(preserved=self.preserved, seconds=.01, fake_native_boundary=True)

    def capture(self, label, *, evict=False):
        self.calls.append((label, evict))
        released = [1] if evict and not self.unknown else []
        return dict(label=label, summary=dict(image_count=1, loaded_count=1, loaded_known_cached_bytes=16,
            loaded_unknown_size_count=0, eligible_count=1, protected_count=0, released_count=len(released),
            eligible_known_min_image_bytes=None, eligible_known_max_image_bytes=None,
            remaining_loaded_count=0 if released else 1, skipped_unknown_graph=self.unknown),
            timings=dict(inventory_seconds=.001, eligibility_seconds=.001, release_seconds=.001, total_seconds=.003),
            images=[dict(image_id=1, known_cached_bytes=16)], protected_image_ids=[], released_image_ids=released,
            unknown_graphs=["fake unsupported graph"] if self.unknown else [])


class FakeExecutionInputs:
    """Only the worker manifest boundary; no source qualification is emulated."""
    def __init__(self, *args):
        self.bookends = []

    def verify(self, stage):
        self.bookends.append(stage)

    def receipt(self):
        return dict(fake_execution_boundary=True, bookends=list(self.bookends))


class WorkerTests(unittest.TestCase):
    def test_action_backend_stays_live_across_all_snapshots_and_guards_once_before_stock_controls(self):
        events=[];entry={"actual_entry_bundle":"controlled boundary"};self_test=self
        class Capture(FakeCapture):
            active=False
            def snapshot(self,frame):events.append(("snapshot",frame,self.active));super().snapshot(frame)
            def stream_views(self,*args,**kwargs):
                self_test.assertTrue(self.active);events.append(("stream",self.phase));return super().stream_views(*args,**kwargs)
            def direct_reference(self,*args,**kwargs):
                self_test.assertFalse(self.active);return super().direct_reference(*args,**kwargs)
        class Scope:
            def __init__(self,cap,mode,guard,proof):
                self.cap,self.guard=cap,guard;self.record={};self_test.assertIs(proof,entry)
            def __enter__(self):self.cap.active=True;events.append(("open",self.cap.phase));return self
            def __exit__(self,*args):
                self.guard();events.append(("close",self.cap.phase));self.cap.active=False;self.record["complete"]=True
        cap=Capture()
        with tempfile.TemporaryDirectory() as directory:
            result,_,_=self.experiment(directory,cap,reuse_cycle=True,backend_scope_factory=Scope,
                backend_pre_close=lambda:events.append(("guard",cap.phase)),backend_scope_lifetime="action",backend_entry_policy=entry)
        self.assertTrue(result['complete'],result);self.assertEqual(len(result['render_backends']),1)
        self.assertEqual(events,[("snapshot",96,False),("open",96),("stream",96),
            ("snapshot",97,True),("stream",97),("snapshot",96,True),("stream",96),("guard",96),("close",96)])
        self.assertTrue(all(p['backend_scope_total_seconds'] is None for p in result['passes']))

    def test_backend_scope_covers_each_phase_stream_and_closes_before_snapshots_and_stock_controls(self):
        events=[];clock=[0.]
        class Capture(FakeCapture):
            active=False
            def snapshot(self,frame):
                self_test.assertFalse(self.active);events.append(("snapshot",frame));super().snapshot(frame)
            def stream_views(self,*args,**kwargs):
                self_test.assertTrue(self.active);events.append(("stream",self.phase))
                result=super().stream_views(*args,**kwargs);clock[0]+=2.;return result
            def direct_reference(self,*args,**kwargs):
                self_test.assertFalse(self.active);events.append(("stock",self.phase));return super().direct_reference(*args,**kwargs)
        class Scope:
            def __init__(self,cap,mode,guard):self.cap,self.guard=cap,guard;self.record={};self_test.assertEqual(mode,"pbr2x")
            def __enter__(self):self.cap.active=True;events.append(("open",self.cap.phase));clock[0]+=10.;return self
            def __exit__(self,*args):
                self.guard();events.append(("close",self.cap.phase));self.cap.active=False;self.record["complete"]=True;clock[0]+=20.
        self_test=self;cap=Capture()
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(probe.time,"monotonic",side_effect=lambda:clock[0]):
                result,_,_=self.experiment(directory,cap,reuse_cycle=True,backend_scope_factory=Scope,
                    backend_pre_close=lambda:events.append(("guard",cap.phase)))
        self.assertTrue(result["complete"],result)
        self.assertEqual([x for x in events if x[0]!="stock"],
            [(k,p) for p in (96,97,96) for k in ("snapshot","open","stream","guard","close")])
        self.assertEqual(len(result["render_backends"]),3)
        self.assertTrue(all(r["complete"] for r in result["render_backends"]))
        self.assertTrue(all(p["stream_seconds"]==2. for p in result["passes"]))
        self.assertTrue(all(p["backend_scope_total_seconds"]==32. for p in result["passes"]))

    def test_direct_backend_rejects_hybrid_or_missing_existing_image_policy_before_source_import(self):
        for options in ([],["--hybrid1x","--image-residency","observe"]):
            argv=["worker","--","--start-token","unused","--out","unused","--scratch","unused",
                  "--source-ref","a"*40,*options]
            with patch.object(sys,"argv",argv),patch.object(probe,"validate_paths",side_effect=AssertionError("beforepaths")):
                with self.assertRaisesRegex(ValueError,"PBR2x.*bookends"):
                    probe.main(backend_scope_factory=lambda *args:None)

    def test_allocator_boundary_forwards_image_sweep_before_one_cleanup(self):
        for status in (0, 4):
            with self.subTest(status=status), tempfile.TemporaryDirectory() as directory:
                bridge, events = Bridge(status), []
                allocator = allocator_source.AllocatorCache(bridge, hash_file=fake_hash)
                original_command = bridge.command
                def command(*args):
                    events.append("command")
                    return original_command(*args)
                bridge.command = command
                boundary = probe.AllocatorEvidence(allocator,
                    lambda name,**kw:events.extend([name,"inactive_sweep"]),
                    lambda name,**kw:events.append(name),Path(directory)/"allocator.json")
                boundary("pre_render", width=64)
                boundary("pre_render", width=64)
                boundary("after_field_read", width=64)
                self.assertEqual(events[:5], ["pre_render","inactive_sweep","before_allocator_cache",
                                            "command","after_allocator_cache"])
                self.assertEqual(events.count("command"),1)
                receipt=json.loads(boundary.path.read_text())
                self.assertTrue(receipt["command_attempted"])
                self.assertEqual(receipt["command"]["result"],status)
                self.assertEqual(receipt["state"],"COMPLETE")

    def test_allocator_boundary_image_error_never_calls_allocator(self):
        with tempfile.TemporaryDirectory() as directory:
            bridge=Bridge();allocator=allocator_source.AllocatorCache(bridge,hash_file=fake_hash)
            boundary=probe.AllocatorEvidence(allocator,
                lambda *a,**k:(_ for _ in ()).throw(RuntimeError("image sweep failed")),
                lambda *a,**k:None,Path(directory)/"allocator.json")
            with self.assertRaisesRegex(RuntimeError,"image sweep failed"):
                boundary("pre_render")
            self.assertFalse(boundary.entered)
            self.assertFalse(allocator.command_attempted)

    def test_allocator_boundary_errors_keep_actual_result_and_never_retry(self):
        for failure in ("before_allocator_cache","after_allocator_cache","before_write","after_write","native"):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as directory:
                bridge=Bridge(1 if failure=="native" else 0)
                allocator=allocator_source.AllocatorCache(bridge,hash_file=fake_hash)
                def stage(name,**metadata):
                    if name==failure:raise RuntimeError("monitor error: "+name)
                boundary=probe.AllocatorEvidence(allocator,lambda *a,**k:None,stage,Path(directory)/"allocator.json")
                if failure.endswith("write"):
                    original_write=boundary.write
                    def write():
                        if (failure=="before_write" and boundary.state=="CALLING") or \
                                (failure=="after_write" and boundary.state=="COMPLETE"):
                            raise OSError("proof write error")
                        return original_write()
                    boundary.write=write
                with self.assertRaises(ExceptionGroup):boundary("pre_render")
                boundary("pre_render")
                attempted=failure not in ("before_allocator_cache","before_write")
                self.assertEqual(allocator.command_attempted,attempted)
                self.assertEqual(sum(call[0]=="command" for call in bridge.calls),int(attempted))
                self.assertTrue(boundary.errors)
                if attempted:self.assertEqual(boundary.summary()["command"]["result"],bridge.result)

    def test_allocator_cli_requires_inactive_policy_before_paths_or_sources(self):
        for mode in ("off","observe"):
            argv=["worker","--","--start-token","unused","--out","unused","--scratch","unused",
                  "--source-ref","a"*40,"--allocator-cache","purge-once","--image-residency",mode]
            with self.subTest(mode=mode),patch.object(sys,"argv",argv), \
                    patch.object(probe,"validate_paths",side_effect=AssertionError("No path/source/native work allowed")):
                with self.assertRaisesRegex(ValueError,"requires explicit inactive"):probe.main()

    def experiment(self, directory, cap=None, **kwargs):
        cap = cap or FakeCapture()
        stages = []
        run = probe.PoolExperiment(cap, directory, cap.cases, list(range(128)), np, native,
            quantize_depth_mm, lambda name, **metadata: stages.append((name, metadata)), **kwargs)
        return run.run(), cap, stages

    def test_default_stream_releases_each_callback_and_keeps_only_named_controls(self):
        with tempfile.TemporaryDirectory() as directory:
            result, cap, stages = self.experiment(directory)
            self.assertTrue(result["complete"], result)
            self.assertEqual(result["representation"], "pbr2x")
            self.assertEqual(len(result["passes"][0]["packets"]), 24)
            self.assertTrue(result["controls"]["exact_default_control_fields"])
            self.assertEqual(len(cap.directs), 12)
            self.assertEqual(cap.snapshots, [96])
            self.assertEqual(len(list(Path(directory).rglob("*_control.npz"))), 3)
            self.assertEqual(len(list((Path(directory)/"direct_controls").glob("*.npz"))), 12)
            self.assertEqual(len(list(Path(directory).rglob("*.cly"))), 24)
            self.assertEqual(set(result["controls"]["fresh_core_whole_vs_three_role_composition"]), {"1", "2"})
            self.assertFalse(result["quality_equivalence_verified"])
            self.assertFalse(result["complete_bank"])
            self.assertIn(("after_snapshot", {"phase": 96}), stages)
        gc.collect()
        self.assertFalse(any(ref() is not None for ref in cap.live))

    def test_fresh_depth_difference_stays_failure_without_tolerance_relaxation(self):
        with tempfile.TemporaryDirectory() as directory:
            result, _, _ = self.experiment(directory, FakeCapture(changed=True))
        self.assertTrue(result["complete"])
        controls = result["controls"]
        self.assertFalse(controls["exact_default_control_fields"])
        row = controls["streamed_vs_fresh2x"][probe.CORE]
        self.assertEqual(row["depth"]["changed_float32_bits"], 1)
        self.assertEqual(row["depth"]["corrected_mm_changes"], 0)
        self.assertFalse(row["fields_exact"])

    def test_missing_stream_view_retains_partial_receipt_and_blocks_controls(self):
        with tempfile.TemporaryDirectory() as directory:
            result, cap, _ = self.experiment(directory, FakeCapture(skip_last=True))
            self.assertFalse(result["complete"])
            self.assertEqual(result["partial_pass"]["missing_views"], 1)
            self.assertEqual(len(result["partial_pass"]["packets"]), 23)
            self.assertEqual(len(list(Path(directory).rglob("*.cly"))), 23)
            self.assertEqual(cap.directs, [])

    def test_direct_failure_preserves_stream_and_source_guard_errors_block_completion(self):
        with tempfile.TemporaryDirectory() as directory:
            result, _, _ = self.experiment(directory, FakeCapture(fail_direct=True))
            self.assertFalse(result["complete"])
            self.assertEqual(len(result["passes"][0]["packets"]), 24)
            failed = (Path(directory)/"FAILED.log").read_text(encoding="utf-8")
            self.assertIn("Traceback (most recent call last)", failed)
            self.assertIn("Synthetic direct render failure", failed)
        for kind in ("fail_guard", "fail_stats"):
            cap = FakeCapture()
            setattr(cap, kind, True)
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as directory:
                result, _, _ = self.experiment(directory, cap)
            self.assertFalse(result["complete"])
            self.assertIn("source_guard_error" if kind == "fail_guard" else "stats_error", result)

    def test_reuse_cycle_hashes_all_views_without_retaining_arrays(self):
        with tempfile.TemporaryDirectory() as directory:
            result, cap, _ = self.experiment(directory, reuse_cycle=True)
            self.assertTrue(result["complete"], result)
            self.assertEqual(cap.snapshots, [96, 97, 96])
            self.assertEqual([row["phase"] for row in result["passes"]], [96, 97, 96])
            self.assertEqual(result["passes"][2]["repeat96"], dict(compared=24, changed=0, exact=True))
            self.assertEqual(len(list(Path(directory).rglob("*.cly"))), 72)
            self.assertEqual(len(list(Path(directory).rglob("*_control.npz"))), 3)
            self.assertNotEqual(result["passes"][0]["packets"][0]["sha256"], result["passes"][1]["packets"][0]["sha256"])
            self.assertFalse(result["quality_equivalence_verified"])

    def test_hybrid_requires_explicit_mode_and_geometry_controls_remain_diagnostic(self):
        with tempfile.TemporaryDirectory() as directory:
            result, cap, _ = self.experiment(directory, mode="hybrid1x", geometry_controls=True)
        self.assertTrue(result["complete"], result)
        self.assertFalse(result["controls"]["exact_default_control_fields"])
        self.assertEqual(len(result["controls"]["geometry_vs_fresh2x"]), 3)
        self.assertEqual(sum(row[-1] for row in cap.directs), 3)

    def test_packet_payload_uses_correct_rounding_and_refuses_old_float32_half_tie(self):
        actual = fixture()
        actual["depth"][actual["rgba"][:, :, 3] > 0] = np.float32(.1235)
        fields = tuple(actual[key] for key in ("rgba", "depth", "team"))
        packet, _ = encode(*fields)
        self.assertEqual(probe.verify_packet(packet, fields, (0, 0), np, quantize_depth_mm)["scale"], 2)
        wrong, _ = old_codec.encode(*fields)
        self.assertNotEqual(packet, wrong)
        with self.assertRaisesRegex(RuntimeError, "correctly rounded native depth"):
            probe.verify_packet(wrong, fields, (0, 0), np, quantize_depth_mm)
        with self.assertRaisesRegex(RuntimeError, "payload extent"):
            probe.verify_packet(packet+b"trailing", fields, (0, 0), np, quantize_depth_mm)
        with self.assertRaisesRegex(RuntimeError, "header"):
            probe.verify_packet(packet, fields, (1, 0), np, quantize_depth_mm)

    def test_sink_refuses_duplicate_wrong_identity_mode_or_corrupt_packet(self):
        for defect in ("duplicate", "identity", "mode", "packet"):
            with self.subTest(defect=defect), tempfile.TemporaryDirectory() as directory:
                sink = probe.PacketSink(directory, [probe.CORE], 96, "pass", np, quantize_depth_mm)
                actual = fixture()
                fields = tuple(actual[key] for key in ("rgba", "depth", "team"))
                packet, info = encode(*fields)
                info.update(origin=(0, 0), case=probe.CORE, facing=0)
                extras = dict(representation="pbr2x", color=actual, geometry=actual)
                if defect == "identity": info["facing"] = 2
                if defect == "mode": extras["representation"] = "hybrid1x"
                if defect == "packet": packet = packet[:-1]
                if defect == "duplicate": sink(probe.CORE, 0, packet, info, fields, extras)
                with self.assertRaises(RuntimeError):
                    sink(probe.CORE, 0, packet, info, fields, extras)

    def test_invalid_native_fields_and_nonfinite_covered_depth_are_refused(self):
        for defect in ("empty", "depth", "team", "rgba", "dtype"):
            actual = fixture()
            if defect == "empty": actual["rgba"][:] = 0
            if defect == "depth": actual["depth"][0, 0] = np.inf
            if defect == "team": actual["team"][0, 0] = np.nan
            if defect == "rgba": actual["rgba"][0, 0, 0] = np.inf
            if defect == "dtype": actual["rgba"] = actual["rgba"].astype(np.float64)
            with self.subTest(defect=defect), self.assertRaises(RuntimeError):
                probe.validate_fields(tuple(actual[key] for key in ("rgba", "depth", "team")), np)

    def test_stage_log_records_real_counter_contract_and_refuses_unbounded_metadata_film_rows(self):
        sample = lambda: dict(private_bytes=10, working_set_bytes=20, job_peak_commit_bytes=30,
            current_job_commit_bytes=None, current_job_commit_available=False)
        with tempfile.TemporaryDirectory() as directory:
            stage = probe.StageLog(Path(directory)/"stages.jsonl", sample, max_rows=2)
            try:
                stage("pre_render", width=1024, height=1024, contexts=8)
                with self.assertRaisesRegex(RuntimeError, "one-megapixel"):
                    stage("pre_render", width=1024, height=1025)
                with self.assertRaises((TypeError, RuntimeError)):
                    stage("bad", pixels=np.zeros(4))
                stage("after_release")
                with self.assertRaisesRegex(RuntimeError, "capacity"):
                    stage("excess")
            finally:
                stage.close()
            rows = [json.loads(row) for row in stage.path.read_text().splitlines()]
            self.assertEqual([row["stage"] for row in rows], ["pre_render", "after_release"])
            self.assertEqual(stage.summary()["maximum_observed_private_bytes"], 10)
            self.assertFalse(stage.summary()["current_job_commit_available"])

    def test_committed_pin_normalizes_newlines_and_refuses_dirty_helpers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            helper = root/"helper.py"
            helper.write_bytes(b"one\r\ntwo\r\n")
            pins = probe.pin_sources("a"*40, [helper], root=root, read_git=lambda path:b"one\ntwo\n")
            self.assertEqual(pins["helper.py"]["bytes"], 10)
            with self.assertRaisesRegex(RuntimeError, "Uncommitted"):
                probe.pin_sources("a"*40, [helper], root=root, read_git=lambda path:b"changed\n")
            with self.assertRaises(ValueError):
                probe.pin_sources("HEAD", [helper], root=root)

    def test_failure_traceback_preserves_cause_tail_with_a_hard_file_bound(self):
        with tempfile.TemporaryDirectory() as directory:
            try:
                raise RuntimeError("long Ω causal context "*10000 + "END_OF_CAUSE")
            except RuntimeError as error:
                probe.failure_traceback(directory, error)
            path = Path(directory)/"FAILED.log"
            self.assertLessEqual(path.stat().st_size, 65536)
            self.assertTrue(path.read_text(encoding="utf-8").endswith("END_OF_CAUSE\n"))
            try:
                raise ValueError("second stage")
            except ValueError as error:
                probe.failure_traceback(directory, error)
            text = path.read_text(encoding="utf-8")
            self.assertIn("END_OF_CAUSE", text)
            self.assertTrue(text.endswith("ValueError: second stage\n"))
            self.assertLessEqual(path.stat().st_size, 65536)

    def test_inventory_yellow_exception_receipt_is_a_pinned_source_input(self):
        expected = probe.FROZEN.parents[1]/"review/variant_fit_finish_r114/shield_exception_receipt_C.json"
        self.assertIn(expected, probe.source_paths())

    def test_resolved_path_guards_preserve_existing_evidence_and_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            prepared = root/"_work/cataphract-fast-export-20261102/prepared"
            prepared.mkdir(parents=True)
            cache = prepared/"references.cpr"
            cache.write_bytes(b"fixture cache")
            out, scratch = root/"_work/output", root/"_work/cataphract-full-variants-20261028/scratch"
            self.assertEqual(probe.validate_paths(out, scratch, cache, root=root), (out, scratch, cache))
            for badout, badscratch in ((root, scratch), (out, out), (out, out/"scratch"), (prepared, scratch)):
                with self.subTest(out=badout, scratch=badscratch), self.assertRaises(ValueError):
                    probe.validate_paths(badout, badscratch, cache, root=root)
            out.mkdir()
            (out/"keep").write_text("prior evidence")
            with self.assertRaisesRegex(ValueError, "Retain prior evidence"):
                probe.validate_paths(out, scratch, cache, root=root)
            self.assertEqual((out/"keep").read_text(), "prior evidence")

    def test_start_gate_source_pins_and_finite_flags_precede_heavy_imports(self):
        tree = ast.parse((HERE/"hybrid_batch_probe.py").read_text(encoding="utf-8"))
        heavy = {"bpy", "numpy", "hybrid_batch", "native_scale_probe", "native_packet", "source_refs", "view_probe"}
        top = {n.module for n in tree.body if isinstance(n, ast.ImportFrom)}
        top |= {alias.name for n in tree.body if isinstance(n, ast.Import) for alias in n.names}
        self.assertTrue(top.isdisjoint(heavy))
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        flattened = list(ast.walk(main))
        gate = next(n for n in flattened if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "await_start")
        pins = next(n for n in flattened if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "pin_sources")
        imports = [n for n in flattened if isinstance(n, ast.ImportFrom) and n.module in heavy
                   or isinstance(n, ast.Import) and any(a.name in heavy for a in n.names)]
        self.assertLess(pins.lineno, gate.lineno)
        self.assertTrue(all(gate.lineno < node.lineno for node in imports))
        for flags in (("--full-inventory", "--reuse-cycle"), ("--geometry-controls",)):
            with patch.object(sys, "argv", ["worker", "--", "--start-token", "unused", "--out", "unused",
                    "--scratch", "unused", "--source-ref", "a"*40, *flags]), self.assertRaises(ValueError):
                probe.main()

    def test_actual_worker_cli_forwards_default8_and_explicit32_without_mutating_adapter_on_failure(self):
        """Real main/manifest; native APIs/preparation/adapter are explicit fakes."""
        for requested, fail_direct, fail_close, fail_close_stage in ((None, False, False, None),
                (16, False, False, None), (32, False, False, None), (32, True, False, None),
                (32, False, True, None), (32, True, True, None),
                (32, False, False, "before_pool_close"), (32, False, False, "after_pool_close")):
            with self.subTest(requested=requested, fail_direct=fail_direct, fail_close=fail_close,
                    fail_close_stage=fail_close_stage), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                out, scratch, cache, token = (root/name for name in ("out", "scratch", "cache.cpr", "START"))
                token.write_text(json.dumps(dict(jobCommitLimitBytes=probe.MAX_JOB_BYTES)), encoding="utf-8")
                cases = (*probe.CONTROL_CASES, *("core_fixture_"+str(i) for i in range(7)))
                constructors, captures = [], []
                def factory(item, actual_scratch, **kwargs):
                    constructors.append(dict(kwargs))
                    self.assertEqual(actual_scratch, scratch)
                    cap = FakeCapture(cases=kwargs["selected"], fail_direct=fail_direct)
                    cap.fail_close = fail_close
                    cap.max_contexts = kwargs["max_contexts"]
                    # Animation is not emulated: retain real source-frame request
                    # but return the same bounded synthetic96 arrays to the worker.
                    def snapshot(frame):
                        cap.snapshots.append(frame)
                        cap.phase = 96
                    cap.snapshot = snapshot
                    captures.append(cap)
                    return cap
                modules = dict(bpy=NS(data=NS(filepath="", scenes=[])),
                    hybrid_batch=NS(DEFAULT_CASES=cases, create_capture=factory),
                    source_refs=NS(load_prepared=lambda *a, **k: self.fail("Native preparation is stubbed")),
                    view_probe=NS(verified_preparation=lambda *a, **k: ({}, {"first": {"hit": True}})),
                    material_probe=NS(await_start=lambda path: self.assertEqual(path, token)),
                    execution_inputs=NS(ExecutionInputs=FakeExecutionInputs),
                    loadout=NS(__file__=str(probe.FROZEN/"loadout.py")))
                sample = lambda: dict(private_bytes=10, working_set_bytes=20, job_peak_commit_bytes=30)
                class StageWithCloseMonitorFailure(probe.StageLog):
                    def __call__(self, name, **metadata):
                        if name == fail_close_stage:
                            raise RuntimeError("Synthetic close monitor failure: "+name)
                        return super().__call__(name, **metadata)
                argv = ["worker", "--", "--start-token", str(token), "--out", str(out),
                    "--scratch", str(scratch), "--cache", str(cache), "--source-ref", "a"*40]
                if requested is not None:
                    argv += ["--max-contexts", str(requested)]
                with patch.dict(sys.modules, modules), patch.object(probe, "validate_paths", return_value=(out, scratch, cache)), \
                     patch.object(probe, "pin_sources", return_value={}), \
                     patch.object(probe, "current_memory_sampler", return_value=(sample, {"fake_native_boundary": True})), \
                     patch.object(probe, "StageLog", StageWithCloseMonitorFailure), \
                     patch.object(sys, "argv", argv), patch.object(sys, "stdout", io.StringIO()):
                    if fail_direct or fail_close or fail_close_stage:
                        with self.assertRaisesRegex(RuntimeError, "experiment incomplete"):
                            probe.main()
                    else:
                        probe.main()
                expected = 8 if requested is None else requested
                self.assertEqual(constructors[0]["max_contexts"], expected)
                self.assertEqual(captures[0].max_contexts, expected)
                self.assertEqual(constructors[0]["max_pixels"], probe.MAX_PIXELS)
                manifest = json.loads((out/"MANIFEST.json").read_text(encoding="utf-8"))
                self.assertEqual(manifest["fixed_pool_bounds"], dict(contexts=expected, film_pixels=probe.MAX_PIXELS, tile_width=1024))
                self.assertEqual(manifest["complete"], not (fail_direct or fail_close or fail_close_stage))
                self.assertEqual(captures[0].closed, not fail_close)
                self.assertEqual(captures[0].close_calls, 1)
                self.assertEqual(manifest["pool_cleanup"]["complete"], not fail_close)
                if fail_close:
                    self.assertIn("Synthetic pool close failure", manifest["pool_cleanup"]["error"])
                if fail_close_stage:
                    self.assertEqual(len(manifest["pool_cleanup"]["monitor_errors"]), 1)
                    self.assertIn(fail_close_stage, manifest["pool_cleanup"]["monitor_errors"][0])
                    self.assertTrue(manifest["pool_cleanup"]["complete"])
                if fail_direct:
                    self.assertIn("Synthetic direct render failure", " ".join(manifest["errors"]))
                self.assertEqual(manifest["representation"], "pbr2x")
                self.assertFalse(manifest["quality_equivalence_verified"])
                self.assertEqual(manifest["image_residency"], dict(mode="off", enabled=False, bookend_performed=False))
                self.assertFalse((out/"images.jsonl").exists())

    def test_context_choice_refuses_other_values_before_paths_sources_or_native_import(self):
        for requested in (0, 1, 7, 9, 33, 64):
            argv = ["worker", "--", "--start-token", "unused", "--out", "unused", "--scratch", "unused",
                    "--source-ref", "a"*40, "--max-contexts", str(requested)]
            with self.subTest(requested=requested), patch.object(sys, "argv", argv), \
                 patch.object(sys, "stderr", io.StringIO()), \
                 patch.object(probe, "validate_paths", side_effect=AssertionError("Paths must not be reached")), \
                 self.assertRaises(SystemExit) as failed:
                probe.main()
            self.assertEqual(failed.exception.code, 2)

    def test_explicit_catalog_requires_full_pbr2x_before_paths_or_native_import(self):
        for flags in ([], ["--full-inventory", "--hybrid1x"]):
            argv = ["worker", "--", "--start-token", "unused", "--out", "unused", "--scratch", "unused",
                    "--source-ref", "a"*40, *flags]
            with self.subTest(flags=flags), patch.object(sys, "argv", argv), \
                 patch.object(probe, "validate_paths", side_effect=AssertionError("Must reject before paths")), \
                 self.assertRaisesRegex(ValueError, "full-inventory PBR2x"):
                probe.main(catalog_factory=lambda cap:None)

    def test_explicit_catalog_helpers_are_pinned_before_start_and_forwarded_to_both_constructors(self):
        extra = HERE/"joined_render_catalog.py"
        argv = ["worker", "--", "--start-token", "unused", "--out", "unused", "--scratch", "unused",
                "--source-ref", "a"*40, "--full-inventory"]
        seen = []
        def pin(ref, paths):
            seen.append(paths); raise RuntimeError("Stop before START/imports")
        with patch.object(sys, "argv", argv), patch.object(probe, "validate_paths", return_value=(None,None,None)), \
             patch.object(probe, "pin_sources", side_effect=pin), \
             self.assertRaisesRegex(RuntimeError, "before START"):
            probe.main(catalog_factory=lambda cap:None, extra_sources=(extra,))
        self.assertIn(extra.resolve(), seen[0])
        tree = ast.parse((HERE/"hybrid_batch_probe.py").read_text())
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
        constructors = {"create_shield_capture", "hybrid_batch.create_capture"}
        calls = [node for node in ast.walk(main) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.BoolOp) and isinstance(node.func.op, ast.Or)
                 and len(node.func.values) == 2 and isinstance(node.func.values[0], ast.Name)
                 and node.func.values[0].id == "capture_factory"
                 and ast.unparse(node.func.values[1]) in constructors]
        self.assertEqual(len(calls), 2)
        self.assertEqual({ast.unparse(call.func.values[1]) for call in calls}, constructors)
        self.assertTrue(all(any(key.arg is None and ast.unparse(key.value) == "catalog_options"
                                for key in call.keywords) for call in calls))

    def test_metadata_option_orders_prepared_constructor_bookends_restore_and_source_close(self):
        """Actual main lifecycle with explicit fake API edges, no pixel claim."""
        for failure in (None, "constructor", "stream", "metadata_close", "source_change", "metadata_invalid", "execution_close"):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                out, scratch, cache, token, oracle = (root/name for name in ("out", "scratch", "cache", "START", "ORACLE.json"))
                token.write_text(json.dumps(dict(jobCommitLimitBytes=probe.MAX_JOB_BYTES)))
                events, options, captures = [], [], []
                cases = (*probe.CONTROL_CASES, *("core_fixture_"+str(i) for i in range(7)))
                class Option:
                    def __init__(self, path, **kwargs):
                        events.append("oracle_validated")
                        self.enabled, self.active, self.finished = True, False, False
                        if failure == "metadata_invalid":
                            raise RuntimeError("invalid metadata proof")
                        options.append(self)
                    def report(self):
                        return dict(enabled=True, active=self.active, helpers_restored=self.finished)
                    def publish(self, path):
                        path.write_text(json.dumps(self.report()))
                    def activate(self, *args, **kwargs):
                        self_test.assertIn("prepared_hit", events)
                        self.active = True;events.append("metadata_active")
                    def finish(self):
                        self_test.assertTrue(self.active)
                        self.active = False;self.finished = True;events.append("metadata_restored")
                        if failure == "metadata_close":
                            raise RuntimeError("metadata reference changed")
                self_test = self
                def preparation(*args, **kwargs):
                    events.append("prepared_hit");return {}, {"first": {"hit": True}}
                def factory(*args, **kwargs):
                    self.assertTrue(options[0].active);events.append("constructor")
                    if failure == "constructor":raise RuntimeError("constructor primary")
                    cap = FakeCapture(cases=cases)
                    cap.stage, cap.images = kwargs["stage"], NS(keys={})
                    def guard():
                        self.assertTrue(options[0].active);events.append("source_guard")
                        return dict(fake_source_guard=True)
                    def close():
                        self.assertTrue(options[0].active);events.append("pool_close")
                        return dict(complete=True)
                    cap.verify, cap.close = guard, close
                    captures.append(cap);return cap
                class Experiment:
                    def __init__(self, cap, *args, **kwargs):self.cap=cap
                    def run(self):
                        self_test.assertTrue(options[0].active);events.append("stream")
                        if failure == "stream":raise RuntimeError("stream primary")
                        return dict(complete=True, passes=[], source_guard=self.cap.verify())
                class Residency(FakeResidency):
                    def finish_bookend(self):
                        self_test.assertTrue(options[0].active);events.append("image_bookend")
                        return super().finish_bookend()
                class Execution(FakeExecutionInputs):
                    def receipt(self):
                        if failure == "execution_close":raise RuntimeError("execution receipt failed")
                        return super().receipt()
                def pin(*args, **kwargs):
                    if options and options[0].finished:
                        events.append("final_source_check")
                        if failure == "source_change":raise RuntimeError("helper source changed")
                    return {}
                modules = dict(bpy=NS(data=NS(filepath="", scenes=[], images=[], materials=[]), context=NS(scene=NS()),
                        app=NS(version_string="fixture", build_hash=b"build")),
                    hybrid_batch=NS(DEFAULT_CASES=cases, create_capture=factory,
                        staged=NS(efficient=NS(speed_capture=NS(cache=NS(Images=object))))),
                    source_refs=NS(load_prepared=lambda *a, **k:None),
                    view_probe=NS(verified_preparation=preparation),
                    material_probe=NS(await_start=lambda path:None),
                    execution_inputs=NS(ExecutionInputs=Execution), image_residency=NS(ImageResidency=Residency),
                    metadata_option=NS(MetadataOption=Option), loadout=NS(__file__=str(probe.FROZEN/"loadout.py"), n=NS()))
                argv = ["worker", "--", "--start-token", str(token), "--out", str(out), "--scratch", str(scratch),
                        "--cache", str(cache), "--source-ref", "a"*40, "--metadata-oracle", str(oracle),
                        "--image-residency", "observe"]
                sample = lambda:dict(private_bytes=10, working_set_bytes=20, job_peak_commit_bytes=30)
                with patch.dict(sys.modules, modules), patch.object(probe, "validate_paths", return_value=(out,scratch,cache)), \
                     patch.object(probe, "pin_sources", side_effect=pin), patch.object(probe, "PoolExperiment", Experiment), \
                     patch.object(probe, "current_memory_sampler", return_value=(sample, {})), \
                     patch.object(sys, "argv", argv), patch.object(sys, "stdout", io.StringIO()):
                    if failure:
                        with self.assertRaisesRegex(RuntimeError, "experiment incomplete"):probe.main()
                    else:probe.main()
                manifest = json.loads((out/"MANIFEST.json").read_text())
                self.assertEqual(manifest["complete"], failure is None)
                if failure == "metadata_invalid":
                    self.assertEqual(events, ["oracle_validated"])
                    self.assertEqual(captures, [])
                    continue
                self.assertLess(events.index("prepared_hit"), events.index("metadata_active"))
                self.assertLess(events.index("metadata_active"), events.index("constructor"))
                self.assertLess(events.index("metadata_restored"), events.index("final_source_check"))
                self.assertFalse(options[0].active)
                self.assertTrue(manifest["qualified_metadata"]["helpers_restored"])
                if captures:
                    self.assertLess(events.index("image_bookend"), events.index("metadata_restored"))
                    self.assertLess(events.index("pool_close"), events.index("metadata_restored"))
                if failure in ("constructor", "stream"):
                    self.assertIn(failure+" primary", manifest["worker_error"])

    def test_metadata_and_execution_sources_are_pinned_and_cli_defaults_off(self):
        for name in ("metadata_option.py", "native_image_metadata.py", "image_headers.py", "execution_inputs.py"):
            self.assertIn(HERE/name, probe.source_paths())
        self.assertIn(HERE/"render_catalog.py", probe.source_paths())
        tree=ast.parse((HERE/"hybrid_batch_probe.py").read_text())
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main")
        calls=[n for n in ast.walk(main) if isinstance(n,ast.Call)]
        flag=next(n for n in calls if any(isinstance(a,ast.Constant) and a.value=="--metadata-oracle" for a in n.args))
        self.assertIn(("default", "None"),[(k.arg,ast.unparse(k.value)) for k in flag.keywords])
        validate=next(n.lineno for n in calls if ast.unparse(n.func)=="MetadataOption")
        execution=next(n.lineno for n in calls if ast.unparse(n.func)=="ExecutionInputs")
        asset_imports=[n.lineno for n in ast.walk(main) if isinstance(n,ast.Import)
                      and any(a.name in ("bpy","hybrid_batch") for a in n.names)]
        self.assertTrue(all(validate<line and execution<line for line in asset_imports))

    def test_residency_wrapper_preserves_original_events_bounds_and_unknown_graph_skip(self):
        for mode, unknown in (("observe", False), ("inactive", False), ("inactive", True)):
            with self.subTest(mode=mode, unknown=unknown), tempfile.TemporaryDirectory() as directory:
                events, manager = [], FakeResidency(unknown=unknown)
                stage = lambda name, **metadata: events.append((name, metadata))
                policy = probe.ResidencyEvidence(manager, stage, stage, Path(directory)/"images.jsonl", mode)
                policy.start()
                policy("unrelated_stage", phase=96)
                policy("pre_render", width=4, height=4)
                policy("after_field_read", width=4, height=4)
                result = policy.finish()
                self.assertEqual((manager.begins, manager.finishes), (1, 1))
                self.assertEqual([evict for _, evict in manager.calls], [False, mode == "inactive", mode == "inactive"])
                names = [name for name, _ in events]
                self.assertIn("unrelated_stage", names)
                self.assertLess(names.index("pre_render"), names.index("before_image_residency", names.index("pre_render")))
                self.assertTrue(result["bookend_after"]["preserved"])
                self.assertEqual(result["inventories"], 3)
                self.assertEqual(result["released_image_events"], 2 if mode == "inactive" and not unknown else 0)
                rows = [json.loads(line) for line in (Path(directory)/"images.jsonl").read_text().splitlines()]
                self.assertEqual(len(rows), 3)
                self.assertIsNone(rows[0]["summary"]["eligible_known_min_image_bytes"])
                self.assertTrue(all(row["summary"]["skipped_unknown_graph"] == unknown for row in rows))
                self.assertTrue(all("images" not in details and "protected_image_ids" not in details for _, details in events))
        with self.assertRaises(ValueError):
            probe.ResidencyEvidence(None, None, None, "unused", "off")

    def test_residency_inventory_caps_fail_closed_and_original_event_survives(self):
        for options in (dict(max_rows=1), dict(max_row_bytes=10), dict(max_bytes=10)):
            with self.subTest(options=options), tempfile.TemporaryDirectory() as directory:
                events, manager = [], FakeResidency()
                stage = lambda name, **metadata: events.append(name)
                policy = probe.ResidencyEvidence(manager, stage, stage, Path(directory)/"images.jsonl", "inactive", **options)
                try:
                    with self.assertRaisesRegex(RuntimeError, "capacity"):
                        policy.start()
                        policy("pre_render")
                finally:
                    policy.finish()
                self.assertEqual(manager.finishes, 1)
                if options.get("max_rows"):
                    self.assertIn("pre_render", events)
                self.assertLessEqual((Path(directory)/"images.jsonl").stat().st_size, options.get("max_bytes", 64*2**20))

    def test_final_memory_monitor_failure_does_not_skip_source_bookend(self):
        with tempfile.TemporaryDirectory() as directory:
            manager, events = FakeResidency(), []
            def stage(name, **metadata):
                events.append(name)
                if name == "before_final_image_bookend":
                    raise RuntimeError("Synthetic final memory query failure")
            policy = probe.ResidencyEvidence(manager, stage, stage, Path(directory)/"images.jsonl", "observe")
            policy.start()
            result = policy.finish()
            self.assertEqual((manager.begins, manager.finishes), (1, 1))
            self.assertTrue(result["bookend_after"]["preserved"])
            self.assertIn("after_final_image_bookend", events)
            self.assertIn("Synthetic final memory query failure", result["monitor_errors"][0])
            self.assertTrue(policy.file.closed)

    def test_actual_worker_image_modes_hook_stages_restore_callback_and_fail_bad_bookend(self):
        for mode, preserved, allocator_mode in (("off", True, "off"), ("observe", True, "off"),
                ("inactive", True, "off"), ("inactive", False, "off"),
                ("inactive", True, "purge-once"), ("inactive", False, "purge-once")):
            with self.subTest(mode=mode, preserved=preserved, allocator=allocator_mode), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                out, scratch, cache, token = (root/name for name in ("out", "scratch", "cache.cpr", "START"))
                token.write_text(json.dumps(dict(jobCommitLimitBytes=probe.MAX_JOB_BYTES)), encoding="utf-8")
                cases = (*probe.CONTROL_CASES, *("core_fixture_"+str(i) for i in range(7)))
                captures, managers, originals, allocator_bridges = [], [], [], []
                def create_capture(item, actual_scratch, **kwargs):
                    cap = FakeCapture(cases=kwargs["selected"])
                    cap.stage, cap.images = kwargs["stage"], NS(keys={})
                    originals.append(cap.stage)
                    def snapshot(frame):
                        cap.snapshots.append(frame)
                        cap.phase = 96
                    cap.snapshot = snapshot
                    original_stream = cap.stream_views
                    def streamed(consume, **kw):
                        cap.stage("pre_render", width=4, height=4)
                        result = original_stream(consume, **kw)
                        cap.stage("after_field_read", width=4, height=4)
                        return result
                    cap.stream_views = streamed
                    original_close = cap.close
                    def close_after_bookends():
                        self.assertGreaterEqual(cap.verify_calls, 2)
                        self.assertIs(cap.stage, originals[-1])
                        if mode != "off":
                            self.assertEqual(managers[-1].finishes, 1)
                        return original_close()
                    cap.close = close_after_bookends
                    captures.append(cap)
                    return cap
                def create_manager(*args, **kwargs):
                    self.assertNotEqual(mode, "off", "Defaultoff must not construct image policy")
                    manager = FakeResidency(*args, **kwargs, preserved=preserved)
                    managers.append(manager)
                    return manager
                def create_bridge():
                    self.assertEqual(allocator_mode,"purge-once","DefaultOFF must not construct native bindings")
                    bridge=Bridge()
                    original_command=bridge.command
                    def command(*args):
                        self.assertTrue(managers[-1].calls[-1][0].startswith("pre_render"))
                        self.assertTrue(managers[-1].calls[-1][1])
                        return original_command(*args)
                    bridge.command=command
                    allocator_bridges.append(bridge)
                    return bridge
                modules = dict(bpy=NS(data=NS(filepath="", scenes=[], images=[], materials=[]), context=NS(scene=NS())),
                    hybrid_batch=NS(DEFAULT_CASES=cases, create_capture=create_capture),
                    image_residency=NS(ImageResidency=create_manager),
                    source_refs=NS(load_prepared=lambda *a, **k: self.fail("Native preparation is stubbed")),
                    view_probe=NS(verified_preparation=lambda *a, **k: ({}, {"first": {"hit": True}})),
                    material_probe=NS(await_start=lambda path: None),
                    execution_inputs=NS(ExecutionInputs=FakeExecutionInputs),
                    allocator_cache=NS(WindowsModules=create_bridge,
                        AllocatorCache=lambda bridge:allocator_source.AllocatorCache(bridge,hash_file=fake_hash)),
                    loadout=NS(__file__=str(probe.FROZEN/"loadout.py")))
                sample = lambda: dict(private_bytes=10, working_set_bytes=20, job_peak_commit_bytes=30)
                argv = ["worker", "--", "--start-token", str(token), "--out", str(out), "--scratch", str(scratch),
                        "--cache", str(cache), "--source-ref", "a"*40, "--image-residency", mode]
                if allocator_mode!="off":argv += ["--allocator-cache",allocator_mode]
                with patch.dict(sys.modules, modules), patch.object(probe, "validate_paths", return_value=(out, scratch, cache)), \
                     patch.object(probe, "pin_sources", return_value={}), \
                     patch.object(probe, "current_memory_sampler", return_value=(sample, {"fake_native_boundary": True})), \
                     patch.object(sys, "argv", argv), patch.object(sys, "stdout", io.StringIO()):
                    if preserved:
                        probe.main()
                    else:
                        with self.assertRaisesRegex(RuntimeError, "experiment incomplete"):
                            probe.main()
                self.assertIs(captures[0].stage, originals[0])
                manifest = json.loads((out/"MANIFEST.json").read_text(encoding="utf-8"))
                self.assertEqual(manifest["complete"], preserved)
                policy=manifest["allocator_cache"]
                self.assertEqual(policy["mode"],allocator_mode)
                if allocator_mode=="off":
                    self.assertEqual(allocator_bridges,[])
                    self.assertFalse(policy["enabled"])
                    self.assertFalse((out/"allocator_policy.json").exists())
                else:
                    self.assertTrue(policy["command_attempted"])
                    self.assertEqual(policy["command"]["result"],0)
                    self.assertEqual(sum(call[0]=="command" for call in allocator_bridges[0].calls),1)
                    self.assertTrue((out/"allocator_policy.json").exists())
                receipt = manifest["image_residency"]
                self.assertEqual(receipt["mode"], mode)
                if mode == "off":
                    self.assertEqual(managers, [])
                    self.assertFalse((out/"images.jsonl").exists())
                else:
                    self.assertEqual((managers[0].begins, managers[0].finishes), (1, 1))
                    self.assertEqual(receipt["bookend_after"]["preserved"], preserved)
                    self.assertEqual(receipt["inventories"], 3)
                    if not preserved:
                        self.assertIn("image_residency_error", manifest)
                        self.assertIn("Protected packed image", (out/"FAILED.log").read_text())


class ShieldLibraryOptionTests(unittest.TestCase):
    """Actual CLI branches, with fake native/source/image lifecycle boundaries."""
    def run_worker(self, directory, *, pristine=False, image_mode="off", full=False,
                   run_error=False, close_error=False, preserved=True, status_error=None):
        root = Path(directory)
        out, scratch, cache, token = (root/name for name in ("out", "scratch", "cache", "START"))
        token.write_text(json.dumps(dict(jobCommitLimitBytes=probe.MAX_JOB_BYTES)))
        cases = (*probe.CONTROL_CASES, *("shield_fixture_"+str(i) for i in range(71 if full else 7)))
        events, captures, calls, managers, pin_calls = [], [], [], [], []

        def factory(*args, **kwargs):
            events.append("constructor")
            calls.append(kwargs)
            self.assertEqual(kwargs.get("enabled"), True if pristine else None)
            self.assertEqual(kwargs["full_inventory"], full)
            self.assertEqual(kwargs["selected"], None if full else cases)
            cap = FakeCapture(cases=cases)
            cap.stage, cap.images = kwargs["stage"], NS(keys={})
            cap.fail_close = close_error
            original_close = cap.close
            def close():
                events.append("close")
                if image_mode != "off":
                    self.assertEqual(managers[0].finishes, 1)
                    self.assertIn("image.finish", events)
                self.assertIn("source.after", events)
                return original_close()
            cap.close = close
            original_verify = cap.verify
            def verify():
                events.append("source.before" if cap.verify_calls == 0 else "source.after")
                return original_verify()
            cap.verify = verify
            def status():
                index = sum(event == "status" for event in events)
                events.append("status")
                if index == status_error:
                    raise RuntimeError("Synthetic shield status failure")
                return dict(status="EXPERIMENTAL_UNQUALIFIED", quality_equivalence_verified=False,
                    strict_source_numeric_status="FAILED_STRICT_PHASE96_UV36",
                    cache=dict(closed=cap.closed, owned_master_ids=0 if cap.closed else 7,
                        native_library_loads=23, cache_hits=53))
            cap.shield_library_status = status
            captures.append(cap)
            return cap

        class Residency(FakeResidency):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs, preserved=preserved)
                managers.append(self)
            def finish_bookend(self):
                events.append("image.finish")
                return super().finish_bookend()

        class Experiment:
            def __init__(self, cap, *args, **kwargs):self.cap = cap
            def run(self):
                self.cap.stage("pre_render", width=4, height=4)
                self.cap.stage("after_field_read", width=4, height=4)
                self.cap.verify()
                if run_error:raise RuntimeError("Synthetic primary rendering failure")
                return dict(complete=True, passes=[])

        def pins(ref, paths=None):
            pin_calls.append(None if paths is None else tuple(paths))
            return {}

        modules = dict(bpy=NS(data=NS(filepath="", scenes=[], images=[], materials=[]), context=NS(scene=NS())),
            hybrid_batch=NS(DEFAULT_CASES=cases, inventory_cases=lambda:cases,
                create_capture=(lambda *a, **k:self.fail("Pristine must not call old factory")) if pristine else factory),
            shield_pool=NS(create_capture=factory) if pristine else None,
            shield_library_cache=None, image_residency=NS(ImageResidency=Residency),
            material_probe=NS(await_start=lambda p:None), execution_inputs=NS(ExecutionInputs=FakeExecutionInputs),
            source_refs=NS(load_prepared=lambda *a, **k:None),
            view_probe=NS(verified_preparation=lambda *a, **k:({}, {"first":{"hit":True}})),
            loadout=NS(__file__=str(probe.FROZEN/"loadout.py")))
        sample = lambda:dict(private_bytes=10, working_set_bytes=20, job_peak_commit_bytes=30)
        argv = ["worker", "--", "--start-token", str(token), "--out", str(out), "--scratch", str(scratch),
            "--cache", str(cache), "--source-ref", "a"*40, "--image-residency", image_mode,
            "--max-contexts", "32"]
        if full:argv += ["--full-inventory"]
        if pristine:argv += ["--shield-library-cache", "pristine"]
        with patch.dict(sys.modules, modules), patch.object(sys, "argv", argv), \
             patch.object(sys, "stdout", io.StringIO()), \
             patch.object(probe, "validate_paths", return_value=(out, scratch, cache)), \
             patch.object(probe, "pin_sources", side_effect=pins), patch.object(probe, "PoolExperiment", Experiment), \
             patch.object(probe, "current_memory_sampler", return_value=(sample, {})):
            if run_error or close_error or not preserved or status_error is not None:
                with self.assertRaisesRegex(RuntimeError, "experiment incomplete"):probe.main()
            else:probe.main()
        manifest = json.loads((out/"MANIFEST.json").read_text())
        self.assertEqual(captures[0].close_calls, 1)
        self.assertEqual(calls[0]["max_contexts"], 32)
        self.assertEqual(calls[0]["max_pixels"], probe.MAX_PIXELS)
        self.assertEqual(calls[0]["tile_width"], 1024)
        self.assertFalse(calls[0]["verify_reuse"])
        self.assertFalse(manifest["quality_equivalence_verified"])
        if managers:
            self.assertEqual(managers[0].max_trees, 4096 if pristine else None)
        return manifest, events, pin_calls

    def test_default_off_keeps_old_factory_and_does_not_pin_or_import_shield_helpers(self):
        for full in (False, True):
            with self.subTest(full=full), tempfile.TemporaryDirectory() as directory:
                manifest, events, pins = self.run_worker(directory, full=full)
                self.assertTrue(manifest["complete"])
                policy = manifest["shield_library_cache"]
                self.assertFalse(policy["enabled"])
                self.assertFalse(policy["packed_bookend_required"])
                self.assertIsNone(policy["constructor"])
                self.assertNotIn("status", events)
                paths = {path for call in pins if call for path in call}
                self.assertNotIn(probe.HERE/"shield_pool.py", paths)
                self.assertNotIn(probe.HERE/"shield_library_cache.py", paths)

    def test_pristine_requires_full_inventory_and_packed_bookends_before_paths_or_imports(self):
        base = ["worker", "--", "--start-token", "unused", "--out", "unused", "--scratch", "unused",
            "--source-ref", "a"*40, "--shield-library-cache", "pristine"]
        for flags in ((), ("--full-inventory",), ("--image-residency", "observe"),
                      ("--image-residency", "inactive")):
            with self.subTest(flags=flags), patch.object(sys, "argv", [*base, *flags]), \
                 patch.object(probe, "validate_paths", side_effect=AssertionError("Must reject before paths/assets")), \
                 patch.dict(sys.modules, {"bpy": None, "shield_pool": None, "shield_library_cache": None}):
                with self.assertRaisesRegex(ValueError, "full-inventory.*bookends"):probe.main()

    def test_pristine_records_explicit_experimental_counts_bookends_and_after_close_state(self):
        for image_mode in ("observe", "inactive"):
            with self.subTest(image_mode=image_mode), tempfile.TemporaryDirectory() as directory:
                manifest, events, pins = self.run_worker(directory, pristine=True, full=True, image_mode=image_mode)
                self.assertTrue(manifest["complete"])
                policy = manifest["shield_library_cache"]
                self.assertTrue(policy["enabled"] and policy["experimental"] and policy["packed_bookend_required"])
                self.assertEqual(policy["graph_tree_budget"], 4096)
                self.assertEqual(policy["constructor"]["cache"]["owned_master_ids"], 7)
                self.assertFalse(policy["before_close"]["cache"]["closed"])
                self.assertTrue(policy["after_close"]["cache"]["closed"])
                self.assertEqual(policy["after_close"]["cache"]["owned_master_ids"], 0)
                self.assertEqual(policy["constructor"]["strict_source_numeric_status"], "FAILED_STRICT_PHASE96_UV36")
                self.assertLess(events.index("source.after"), events.index("image.finish"))
                self.assertLess(events.index("image.finish"), events.index("close"))
                self.assertIn((probe.HERE/"shield_pool.py", probe.HERE/"shield_library_cache.py"), pins)

    def test_nonpristine_image_policy_keeps_its_original_default_tree_budget(self):
        for image_mode in ("observe", "inactive"):
            with self.subTest(image_mode=image_mode), tempfile.TemporaryDirectory() as directory:
                manifest, _, _ = self.run_worker(directory, full=True, image_mode=image_mode)
                self.assertTrue(manifest["complete"])
                self.assertEqual(manifest["shield_library_cache"]["graph_tree_budget"], 2000)

    def test_final_graph_unknown_reasons_and_counts_survive_the_worker_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = FakeResidency(preserved=False)
            details = dict(preserved=False, node_binding_inventory_complete=False,
                unknown_graphs_before=[], unknown_graphs_after=["Shader root inventory exceeds bounded capacity: observed_at_least=4097, max_trees=4096"],
                graph_inventory_after=dict(max_trees=4096, max_nodes=100000,
                    root_trees_collected=4096, root_trees_observed_at_least=4097,
                    overflow_kinds=["root_trees"], inventory_complete=False),
                initial_node_binding_missing_count=17, initial_node_binding_changed_count=0)
            manager.finish_bookend = lambda:details
            stage = lambda name, **metadata:None
            evidence = probe.ResidencyEvidence(manager, stage, stage, Path(directory)/"images.jsonl", "observe")
            evidence.start()
            receipt = evidence.finish()
            self.assertEqual(receipt["bookend_after"], details)
            self.assertTrue(evidence.file.closed)

    def test_pristine_failed_bookend_still_closes_and_remains_incomplete(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest, _, _ = self.run_worker(directory, pristine=True, full=True, image_mode="observe", preserved=False)
            self.assertFalse(manifest["complete"])
            self.assertFalse(manifest["image_residency"]["bookend_after"]["preserved"])
            self.assertTrue(manifest["pool_cleanup"]["complete"])

    def test_pristine_primary_and_close_failure_are_both_preserved(self):
        for primary in (False, True):
            with self.subTest(primary=primary), tempfile.TemporaryDirectory() as directory:
                manifest, _, _ = self.run_worker(directory, pristine=True, full=True, image_mode="inactive",
                    run_error=primary, close_error=True)
                self.assertFalse(manifest["complete"])
                self.assertIn("pool close failure", manifest["pool_cleanup"]["error"])
                self.assertFalse(manifest["shield_library_cache"]["after_close"]["cache"]["closed"])
                if primary:self.assertIn("primary rendering failure", manifest["worker_error"])

    def test_pristine_status_monitor_failure_does_not_skip_actual_close(self):
        for stage, field in ((1, "before_close_error"), (2, "after_close_error")):
            with self.subTest(stage=stage), tempfile.TemporaryDirectory() as directory:
                manifest, _, _ = self.run_worker(directory, pristine=True, full=True,
                    image_mode="inactive", status_error=stage)
                self.assertFalse(manifest["complete"])
                self.assertTrue(manifest["pool_cleanup"]["complete"])
                self.assertIn("shield status failure", manifest["shield_library_cache"][field])


class PressureBoundaryTests(unittest.TestCase):
    def fixture(self, directory, *, private=101, result=0, max_calls=64, memory=None):
        bridge, events = Bridge(result), []
        allocator = allocator_source.PressureAllocatorCache(bridge, threshold_bytes=100,
            max_calls=max_calls, hash_file=fake_hash)
        sample = memory or (lambda: dict(private_bytes=private, working_set_bytes=80,
            job_peak_commit_bytes=120, job_limit_bytes=probe.PRESSURE_JOB_BYTES))
        stages = NS(sample=sample)
        class Stages:
            def __call__(self, name, **metadata):events.append(name)
        stages = Stages()
        stages.sample = sample
        boundary = probe.AllocatorPressureEvidence(allocator,
            lambda name, **metadata:events.append(name), stages, Path(directory)/"pressure.json",
            job_limit_bytes=probe.PRESSURE_JOB_BYTES)
        return boundary, allocator, bridge, events

    def test_pressure_boundary_repeats_only_after_release_and_persists_before_native_call(self):
        with tempfile.TemporaryDirectory() as directory:
            boundary, allocator, bridge, events = self.fixture(directory)
            original_command = bridge.command
            def command(*args):
                receipt = json.loads(boundary.path.read_text())
                self.assertEqual(receipt["state"], "CALLING")
                self.assertEqual(receipt["cleanup_calls"], allocator.calls-1)
                self.assertIsNone(receipt["attempts"][-1]["command"])
                self.assertEqual(events[-2:], ["after_pool_release", "before_allocator_pressure"])
                events.append("native_command")
                return original_command(*args)
            bridge.command = command
            boundary("pre_render", released_rasters=True)
            boundary("after_field_read", released_rasters=True)
            self.assertEqual(allocator.calls, 0)
            for _ in range(2):boundary("after_pool_release", released_rasters=True)
            receipt = json.loads(boundary.path.read_text())
            self.assertEqual((receipt["released_groups"], receipt["cleanup_calls"]), (2, 2))
            self.assertEqual(receipt["state"], "ACTIVE")
            for index, row in enumerate(receipt["attempts"], 1):
                self.assertEqual(row["sequence"], index)
                self.assertEqual(row["released_group"], index)
                self.assertTrue(row["command_attempted"])
                self.assertEqual(row["before"]["private_bytes"], 101)
                self.assertEqual(row["after"]["private_bytes"], 101)
                self.assertEqual(row["command"]["command"], 0)
                self.assertGreaterEqual(row["seconds"], 0)
            self.assertLessEqual(boundary.path.stat().st_size, 256*1024)

    def test_pressure_boundary_skips_below_threshold_and_has_finite_call_and_group_limits(self):
        with tempfile.TemporaryDirectory() as directory:
            boundary, allocator, bridge, _ = self.fixture(directory, private=100)
            for _ in range(592):boundary("after_pool_release", released_rasters=True)
            self.assertEqual((allocator.calls, boundary.skipped, boundary.groups), (0, 592, 592))
            self.assertEqual(boundary.summary()["attempts"], [])
            with self.assertRaisesRegex(ExceptionGroup, "pressure boundary"):
                boundary("after_pool_release", released_rasters=True)
            self.assertEqual(allocator.calls, 0)
        with tempfile.TemporaryDirectory() as directory:
            boundary, allocator, bridge, _ = self.fixture(directory)
            for _ in range(64):boundary("after_pool_release", released_rasters=True)
            with self.assertRaisesRegex(ExceptionGroup, "pressure boundary"):
                boundary("after_pool_release", released_rasters=True)
            self.assertEqual(allocator.calls, 64)
            self.assertIn("budget", boundary.errors[0])
            self.assertLessEqual(boundary.path.stat().st_size, 256*1024)

    def test_pressure_boundary_invalid_release_counters_or_cap_stop_before_native(self):
        for invalid in (None, False, 1, "true"):
            with self.subTest(released=invalid), tempfile.TemporaryDirectory() as directory:
                boundary, allocator, bridge, _ = self.fixture(directory)
                with self.assertRaises(ExceptionGroup):boundary("after_pool_release", released_rasters=invalid)
                self.assertEqual(allocator.calls, 0)
                self.assertEqual(boundary.state, "FAILED")
        for key, value in (("private_bytes", True), ("private_bytes", -1), ("working_set_bytes", 1.5),
                ("job_peak_commit_bytes", None), ("job_limit_bytes", probe.MAX_JOB_BYTES)):
            with self.subTest(key=key, value=value), tempfile.TemporaryDirectory() as directory:
                memory = dict(private_bytes=101, working_set_bytes=80, job_peak_commit_bytes=120,
                    job_limit_bytes=probe.PRESSURE_JOB_BYTES)
                memory[key] = value
                boundary, allocator, bridge, _ = self.fixture(directory, memory=lambda:memory)
                with self.assertRaises(ExceptionGroup):boundary("after_pool_release", released_rasters=True)
                self.assertEqual(allocator.calls, 0)
                with self.assertRaisesRegex(RuntimeError, "terminal"):
                    boundary("after_pool_release", released_rasters=True)

    def test_pressure_boundary_native_and_monitor_failure_keep_attempt_result_and_no_retry(self):
        for failure in ("native", "before_monitor", "after_monitor", "write"):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as directory:
                boundary, allocator, bridge, events = self.fixture(directory,
                    result=OSError("fake native failure") if failure == "native" else 4)
                stages = boundary.stages
                class BrokenStage:
                    sample = staticmethod(stages.sample)
                    def __call__(self, name, **kwargs):
                        if name == ("before_allocator_pressure" if failure == "before_monitor" else
                                    "after_allocator_pressure" if failure == "after_monitor" else "never"):
                            raise RuntimeError("fake monitor failure")
                        return stages(name, **kwargs)
                boundary.stages = BrokenStage()
                if failure == "write":boundary.write = lambda: (_ for _ in ()).throw(OSError("fake proof failure"))
                with self.assertRaises(ExceptionGroup):boundary("after_pool_release", released_rasters=True)
                expected = 0 if failure in ("before_monitor", "write") else 1
                self.assertEqual(allocator.calls, expected)
                row = boundary.attempts[-1]
                self.assertEqual(row["command_attempted"], bool(expected))
                if failure == "after_monitor":self.assertEqual(row["command"]["result"], 4)
                if failure == "native":self.assertIsNone(row["command"])
                self.assertEqual(boundary.state, "FAILED")
                with self.assertRaisesRegex(RuntimeError, "terminal"):
                    boundary("after_pool_release", released_rasters=True)
                self.assertEqual(allocator.calls, expected)

    def test_pressure_original_stage_failure_prevents_command_and_after_counter_error_retains_result(self):
        with tempfile.TemporaryDirectory() as directory:
            boundary, allocator, bridge, events = self.fixture(directory)
            def refuse_stage(name, **metadata):
                events.append(name)
                raise RuntimeError("fake forwarded image-stage failure")
            boundary.original = refuse_stage
            with self.assertRaisesRegex(RuntimeError, "forwarded image-stage"):
                boundary("after_pool_release", released_rasters=True)
            self.assertEqual(events, ["after_pool_release"])
            self.assertEqual(allocator.calls, 0)
            self.assertFalse(boundary.entered)
        with tempfile.TemporaryDirectory() as directory:
            samples = 0
            def memory():
                nonlocal samples
                samples += 1
                return dict(private_bytes=101 if samples == 1 else True, working_set_bytes=80,
                    job_peak_commit_bytes=120, job_limit_bytes=probe.PRESSURE_JOB_BYTES)
            boundary, allocator, bridge, events = self.fixture(directory, memory=memory)
            with self.assertRaises(ExceptionGroup):boundary("after_pool_release", released_rasters=True)
            receipt=json.loads(boundary.path.read_text())
            self.assertEqual(allocator.calls, 1)
            self.assertEqual(receipt["state"], "FAILED")
            self.assertTrue(receipt["attempts"][0]["command_attempted"])
            self.assertEqual(receipt["attempts"][0]["command"]["result"], 0)
            self.assertIsNone(receipt["attempts"][0]["after"])

    def test_pressure_mode_cli_rejects_unsafe_scope_before_paths_or_assets(self):
        base = ["worker", "--", "--start-token", "unused", "--out", "unused", "--scratch", "unused",
            "--source-ref", "a"*40, "--allocator-cache", "pressure-released"]
        for flags in (("--image-residency", "inactive"),
                ("--full-inventory", "--image-residency", "observe"),
                ("--full-inventory", "--image-residency", "inactive", "--hybrid1x"),
                ("--full-inventory", "--image-residency", "inactive", "--reuse-cycle")):
            with self.subTest(flags=flags), patch.object(sys, "argv", [*base, *flags]), \
                 patch.object(probe, "validate_paths", side_effect=AssertionError("Paths/assets must not be reached")):
                with self.assertRaises(ValueError):probe.main()

    def test_pressure_mode_enforces_token_and_actual_job_caps_before_assets(self):
        for token_budget, actual_budget in ((probe.MAX_JOB_BYTES, probe.PRESSURE_JOB_BYTES),
                (probe.PRESSURE_JOB_BYTES, probe.MAX_JOB_BYTES), (probe.PRESSURE_JOB_BYTES, True)):
            with self.subTest(token=token_budget, actual=actual_budget), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                out, scratch, cache, token = (root/name for name in ("out", "scratch", "cache", "START"))
                token.write_text(json.dumps(dict(jobCommitLimitBytes=token_budget)))
                argv = ["worker", "--", "--start-token", str(token), "--out", str(out), "--scratch", str(scratch),
                    "--source-ref", "a"*40, "--full-inventory", "--image-residency", "inactive",
                    "--allocator-cache", "pressure-released"]
                modules = dict(material_probe=NS(await_start=lambda p:None))
                sample = lambda:dict(job_limit_bytes=actual_budget)
                with patch.dict(sys.modules, modules), patch.object(sys, "argv", argv), \
                     patch.object(probe, "validate_paths", return_value=(out,scratch,cache)), \
                     patch.object(probe, "pin_sources", return_value={}), \
                     patch.object(probe, "current_memory_sampler", return_value=(sample, {})):
                    with self.assertRaisesRegex(RuntimeError, "whole-Job"):probe.main()
                self.assertFalse((out/"stages.jsonl").exists())

    def test_pressure_mode_real_main_uses_release_policy_and_accepts_no_pressure_without_command(self):
        for high in (False, True):
            with self.subTest(high=high), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                out, scratch, cache, token = (root/name for name in ("out", "scratch", "cache", "START"))
                token.write_text(json.dumps(dict(jobCommitLimitBytes=probe.PRESSURE_JOB_BYTES)))
                cases = (*probe.CONTROL_CASES, *("fixture_"+str(i) for i in range(71)))
                captures, bridges, originals = [], [], []
                def factory(*args, **kwargs):
                    self.assertIsNone(kwargs["selected"])
                    self.assertTrue(kwargs["full_inventory"])
                    cap = FakeCapture(cases=cases)
                    cap.stage, cap.images = kwargs["stage"], NS(keys={})
                    captures.append(cap);originals.append(cap.stage)
                    return cap
                class Experiment:
                    def __init__(self, cap, *args, **kwargs):self.cap=cap
                    def run(self):
                        self.cap.stage("pre_render", width=4, height=4)
                        self.cap.stage("after_field_read", width=4, height=4)
                        self.cap.stage("after_pool_release", released_rasters=True)
                        self.cap.stage("after_pool_release", released_rasters=True)
                        return dict(complete=True, passes=[])
                def create_bridge():
                    bridge=Bridge();bridges.append(bridge);return bridge
                modules = dict(bpy=NS(data=NS(filepath="", scenes=[], images=[], materials=[]), context=NS(scene=NS())),
                    hybrid_batch=NS(inventory_cases=lambda:cases, create_capture=factory),
                    image_residency=NS(ImageResidency=FakeResidency), material_probe=NS(await_start=lambda p:None),
                    execution_inputs=NS(ExecutionInputs=FakeExecutionInputs),
                    source_refs=NS(load_prepared=lambda *a,**k:None),
                    view_probe=NS(verified_preparation=lambda *a,**k:({}, {"first":{"hit":True}})),
                    allocator_cache=NS(WindowsModules=create_bridge,
                        PressureAllocatorCache=lambda b:allocator_source.PressureAllocatorCache(b,hash_file=fake_hash)),
                    loadout=NS(__file__=str(probe.FROZEN/"loadout.py")))
                sample = lambda:dict(private_bytes=(5*2**30 if high else 10), working_set_bytes=20,
                    job_peak_commit_bytes=30, job_limit_bytes=probe.PRESSURE_JOB_BYTES)
                argv = ["worker", "--", "--start-token", str(token), "--out", str(out), "--scratch", str(scratch),
                    "--source-ref", "a"*40, "--full-inventory", "--image-residency", "inactive",
                    "--allocator-cache", "pressure-released"]
                with patch.dict(sys.modules, modules), patch.object(sys,"argv",argv), \
                     patch.object(sys,"stdout",io.StringIO()), patch.object(probe,"validate_paths",return_value=(out,scratch,cache)), \
                     patch.object(probe,"pin_sources",return_value={}), patch.object(probe,"PoolExperiment",Experiment), \
                     patch.object(probe,"current_memory_sampler",return_value=(sample,{})):
                    probe.main()
                manifest=json.loads((out/"MANIFEST.json").read_text())
                policy=manifest["allocator_cache"]
                self.assertTrue(manifest["complete"])
                self.assertEqual(policy["mode"],"pressure-released")
                self.assertEqual(policy["cleanup_calls"],2 if high else 0)
                self.assertEqual(policy["skipped_groups"],0 if high else 2)
                self.assertEqual(sum(call[0]=="command" for call in bridges[0].calls),2 if high else 0)
                self.assertIs(captures[0].stage, originals[0])
                self.assertTrue(captures[0].closed)
                self.assertFalse(manifest["quality_equivalence_verified"])


class CleanupDiagnosticTests(unittest.TestCase):
    def test_primitive_detail_is_detached_and_unavailable_detail_cannot_replace_failure(self):
        error=RuntimeError("Join cleanup changed protected ID identities/users")
        error.diagnostic=dict(stage="protected_cleanup_final",materials=[dict(pointer=123,before=1,after=2)])
        result=probe.cleanup_diagnostic(error)
        self.assertEqual(result,error.diagnostic)
        error.diagnostic["materials"][0]["after"]=9
        self.assertEqual(result["materials"][0]["after"],2)
        self.assertEqual(str(error),"Join cleanup changed protected ID identities/users")
        for value in (dict(value=float("nan")),dict(value=object()),dict(value="x"*128)):
            error.diagnostic=value
            result=probe.cleanup_diagnostic(error,maximum_bytes=64)
            self.assertIn("unavailable",result)
            json.dumps(result,allow_nan=False)
        self.assertIsNone(probe.cleanup_diagnostic(RuntimeError("no detail")))
        class FailedGetter(RuntimeError):
            @property
            def diagnostic(self):raise OSError("diagnostic getter failed")
        self.assertEqual(probe.cleanup_diagnostic(FailedGetter("primary")),dict(unavailable="OSError"))


if __name__ == "__main__":
    unittest.main()
