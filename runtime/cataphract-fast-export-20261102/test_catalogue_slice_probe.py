"""Real slice lifecycle/codec with explicit fake native/snapshot/query boundaries."""
import ast
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np
from buffers import NativeFields
from native_packet import encode, quantize_depth_mm
if 'CAT_CATALOGUE_SOURCE_PATH' in os.environ:
    spec=importlib.util.spec_from_file_location('catalogue_slice_probe',os.environ['CAT_CATALOGUE_SOURCE_PATH'])
    subject=importlib.util.module_from_spec(spec);sys.modules[spec.name]=subject;spec.loader.exec_module(subject)
else:
    import catalogue_slice_probe as subject


def fixture(*, bad_plan=False, render_failure=False, backend_entry_failure=False,
        backend_close_failure=False, pool_close_failure=False, exit_files_failure=False, busy_gpu=False):
    events, created = [], []
    pairs = tuple(("case_"+str(case), face) for case in range(74) for face in range(8))
    entries = tuple(case+"__face_"+str(face) for case, face in pairs)
    boxes = {entry: (2, 2, 4, 4) for entry in entries}
    plans = tuple(NS(width=160, height=10, pixels=1600,
        placements=tuple((entry, 2+6*i, 2) for i, entry in enumerate(entries[offset:offset+25])))
        for offset in range(0, 592, 25))

    class Loader:
        def __init__(self): self.calls = 0
        def verify(self):
            self.calls += 1; events.append("canonical_verify")
            return dict(complete=True, mocked_native_fields=True)

    class Bundle:
        manifest = {"catalogue_sha256": subject.CATALOGUE_SHA}
        frame = {"frame_sha256": subject.FRAME_SHA}
        def __init__(self): self.file_calls = 0
        def verify_files(self):
            self.file_calls += 1; events.append("input_files")
            if exit_files_failure and self.file_calls > 1: raise RuntimeError("input file drift")
            return dict(complete=True, mocked_seven_file_boundary=True)

    class Snapshot:
        def __init__(self, *args, **kwargs):
            events.append("snapshot_constructor")
            self.bundle, self.loader = Bundle(), Loader()
        def load(self):
            events.append("snapshot_load")
            for _ in range(3): self.loader.verify()
        def verify(self): return self.loader.verify()
        def input_proof(self): events.append("input_records"); return dict(complete=True)
        def close(self): events.append("snapshot_close"); return dict(complete=True)

    class Pool:
        def __init__(self, snapshot, **options):
            created.append(self); events.append("pool_constructor")
            self.snapshot, self.stage, self.encode = snapshot, options["stage"], options["encoder"]
            self.entry_views = dict(zip(entries, pairs)); self.phase = 96
            self.max_contexts, self.max_pixels, self.tile_width = 32, 2**20, 1024
            self.render_backend, self._render_calls = None, 0
            self.s = NS(render=NS(threads_mode="FIXED", threads=2, resolution_percentage=100, use_motion_blur=False),
                cycles=NS(device="GPU", samples=64, seed=0, use_animated_seed=False, use_adaptive_sampling=False,
                    use_denoising=False, shading_system=False, filter_width=.75, pixel_filter_type="BLACKMAN_HARRIS"))
        def verify(self): events.append("pool_verify"); return self.snapshot.verify()
        def _boxes(self, requested): return boxes.copy()
        def close(self):
            events.append("pool_close")
            if pool_close_failure: raise RuntimeError("foreign pool user")
            return dict(complete=True, remaining_owned_ids=0)
        def stream_views(self, consume, **options):
            self.options = options
            assert options["plan_indices"] == (0,) and "requested" not in options
            plan = plans[0]
            options["plan_validator"](0, NS(**dict(vars(plan), width=161)) if bad_plan else plan, boxes)
            events.append("staging_complete"); self.stage("pre_render"); events.append("render_boundary")
            if render_failure: raise RuntimeError("native render boundary failure")
            self._render_calls += 1; self.render_backend.calls += 1
            rgba = np.zeros((plan.height, plan.width, 4), np.float32)
            for _, x, y in plan.placements: rgba[y+1:y+3, x+1:x+3] = [2., .5, .125, 1.]
            alpha = rgba[:, :, 3].copy()
            fields = NativeFields(rgba, alpha*np.float32(3.5), alpha, alpha*np.float32(.3))
            for array in fields: array.flags.writeable = False
            options["field_observer"](0, plan, boxes, fields)
            for entry, x, y in plan.placements:
                case, face = self.entry_views[entry]
                crop = rgba[y:y+4, x:x+4]
                weight = fields.weight[y:y+4, x:x+4]
                depth = np.divide(fields.aid[y:y+4, x:x+4], weight,
                    out=np.full((4, 4), np.inf, np.float32), where=weight > 0)
                team = fields.team[y:y+4, x:x+4]
                packet, info = self.encode(crop, depth, team, (2, 2))
                info.update(origin=[2, 2], case=case, facing=face)
                consume(case, face, packet, info, (crop, depth, team), dict(representation="pbr2x"))
            return dict(views=len(plan.placements), batches=[dict(render_seconds=.01)])

    class Backend:
        def __init__(self, cap, mode, guard):
            events.append("backend_constructor"); self.cap, self.guard = cap, guard
            self.closed, self.calls = False, 0
        def __enter__(self):
            events.append("backend_enter")
            if backend_entry_failure: raise RuntimeError("backend entry boundary failure")
            self.cap.render_backend = self; return self
        def close(self):
            events.append("backend_close")
            if backend_close_failure: raise RuntimeError("native engine remains registered")
            self.guard(); self.cap.render_backend = None; self.closed = True
            return dict(complete=True, calls=self.calls, manager_cleanup=dict(complete=True))

    def pool_factory(*, resident):
        assert resident is False
        return Pool
    def gpu_entry():
        events.append("gpu_entry")
        if busy_gpu: raise RuntimeError("GPU busy")
        return dict(queries=1, mocked_gpu_query=True)
    def planner(*args, **kwargs): return plans
    modules = {"catalogue_snapshot": NS(CatalogueSnapshot=Snapshot),
        "catalogue_pool": NS(capture_class=pool_factory), "pool_readback": NS(DirectPoolReadback=Backend),
        "view_batch": NS(plan_batches=planner)}
    return NS(events=events, created=created, pairs=pairs, plans=plans, modules=modules, gpu_entry=gpu_entry)


class SliceTests(unittest.TestCase):
    def run_case(self, root, value):
        out, scratch = root/"out", root/"scratch"; out.mkdir(); scratch.mkdir()
        with patch.dict(sys.modules, value.modules), patch.object(subject, "gpu_entry_check", value.gpu_entry):
            result = subject.run_slice(None, np, out, scratch, lambda *a, **k: None, object())
        return result, out

    def test_one_original_film_keeps_actual_cly_codec_hdr_and_six_full_guards(self):
        value = fixture()
        with tempfile.TemporaryDirectory() as directory:
            result, out = self.run_case(Path(directory), value)
            self.assertTrue(result["complete"], result)
            self.assertEqual((result["original_plan_count"], result["original_views"], result["render_calls"]), (24, 592, 1))
            self.assertEqual(len(result["packets"]), 25)
            self.assertEqual({(r["case"], r["face"]) for r in result["packets"]}, set(value.pairs[:25]))
            self.assertFalse(result["complete_phase"] or result["complete_bank"] or result["quality_equivalence_verified"])
            self.assertFalse(result["production_csharp_manifest"])
            with np.load(out/"FILM0_HDR.npz") as archive:
                self.assertEqual(archive["rgba"].dtype, np.float32)
                self.assertEqual(float(archive["rgba"][:, :, :3].max()), 2.)
            self.assertEqual(result["canonical_verification"]["calls"], 6)
            self.assertEqual(result["canonical_verification"]["guards_skipped"], 0)
            self.assertTrue(result["input_files_before"]["complete"] and result["input_files_after"]["complete"])
        events = value.events
        self.assertEqual(events.count("gpu_entry"), 1)
        self.assertLess(events.index("pool_verify"), events.index("gpu_entry"))
        self.assertLess(events.index("staging_complete"), events.index("gpu_entry"))
        self.assertLess(events.index("gpu_entry"), events.index("render_boundary"))
        self.assertLess(events.index("backend_close"), events.index("pool_close"))
        self.assertLess(events.index("pool_close"), events.index("snapshot_close"))
        self.assertEqual(events[-1], "input_files")

    def test_changed_selected_layout_refuses_before_render_but_closes_owners(self):
        value = fixture(bad_plan=True)
        with tempfile.TemporaryDirectory() as directory: result, _ = self.run_case(Path(directory), value)
        self.assertFalse(result["complete"])
        self.assertNotIn("render_boundary", value.events)
        self.assertIn("snapshot_close", value.events)
        self.assertIn("without repacking", result["errors"][0])

    def test_gpu_busy_defers_after_staging_without_entering_native_render(self):
        value = fixture(busy_gpu=True)
        with tempfile.TemporaryDirectory() as directory: result, _ = self.run_case(Path(directory), value)
        self.assertTrue(result["deferred_before_gpu"])
        self.assertIn("backend_constructor", value.events)
        self.assertNotIn("render_boundary", value.events)
        self.assertEqual(value.events.count("gpu_entry"), 1)
        self.assertIn("snapshot_close", value.events)

    def test_render_failure_preserves_backend_pool_source_close_order(self):
        value = fixture(render_failure=True)
        with tempfile.TemporaryDirectory() as directory: result, _ = self.run_case(Path(directory), value)
        self.assertFalse(result["complete"])
        self.assertEqual(value.events[-2:], ["snapshot_close", "input_files"])
        self.assertLess(value.events.index("backend_close"), value.events.index("pool_close"))

    def test_unacknowledged_backend_close_even_before_cap_link_defers_pool_and_source(self):
        value = fixture(backend_entry_failure=True, backend_close_failure=True)
        with tempfile.TemporaryDirectory() as directory: result, _ = self.run_case(Path(directory), value)
        self.assertFalse(result["complete"])
        self.assertIn("backend_close", value.events)
        self.assertNotIn("pool_close", value.events)
        self.assertNotIn("snapshot_close", value.events)
        self.assertTrue(result["cleanup_errors"])

    def test_foreign_pool_users_prevent_source_owner_close(self):
        value = fixture(pool_close_failure=True)
        with tempfile.TemporaryDirectory() as directory: result, _ = self.run_case(Path(directory), value)
        self.assertFalse(result["complete"])
        self.assertNotIn("snapshot_close", value.events)

    def test_mutated_input_file_bookend_cannot_report_complete(self):
        value = fixture(exit_files_failure=True)
        with tempfile.TemporaryDirectory() as directory: result, _ = self.run_case(Path(directory), value)
        self.assertFalse(result["complete"] or result["experiment_complete"])
        self.assertIn("input file bookend", result["errors"][-1])

    def test_sink_inherits_exact_packet_verification_and_refuses_unselected_face(self):
        with tempfile.TemporaryDirectory() as directory:
            sink = subject.SlicePacketSink(Path(directory), (("case", 3),), np, quantize_depth_mm)
            with self.assertRaisesRegex(RuntimeError, "unexpected"):
                sink("case", 2, b"not decoded", {}, (), {})
            with self.assertRaisesRegex(RuntimeError, "omitted"): sink.finish()


class NativeLogTests(unittest.TestCase):
    def log(self):
        return ("outside ignored\nCAT_CATALOGUE_FILM_BEGIN 1-2\nAll OptiX knobs on default.\nBuffer allocate: __sbt,\n"
            "Path tracing on: "+subject.GPU_NAME+" (OptiX) [device]\nRendered 64 samples in 1.25 seconds\n"
            "CAT_CATALOGUE_FILM_END 1-2\n").encode()

    def test_exact_one_native_device_sampling_receipt(self):
        result = subject.parse_native_log(self.log(), "device", "1-2")
        self.assertEqual((result["samples"], result["sampling_seconds"]), (64, 1.25))

    def test_unscoped_wrong_device_count_samples_or_nonfinite_timing_refuses(self):
        raw = self.log()
        invalid = [raw+raw, raw.replace(b"1-2", b"2-3"), raw.replace(b"(OptiX)", b"(CPU)"),
            raw.replace(b"Rendered 64", b"Rendered 32"), raw.replace(b"1.25 seconds", b"0 seconds"),
            raw.replace(b"1.25 seconds", b"nan seconds"), raw.replace(b"Buffer allocate: __sbt,", b"missing"),
            raw.replace(b"CAT_CATALOGUE_FILM_END", b"Rendered 64 samples in 2 seconds\nCAT_CATALOGUE_FILM_END")]
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(RuntimeError): subject.parse_native_log(value, "device", "1-2")

    def warm_log(self):
        first=self.log()
        warm=first.replace(b'1-2',b'1-3').replace(b'All OptiX knobs on default.\n',b'').replace(b'Buffer allocate: __sbt,\n',b'')
        return first,warm

    def test_actual_warm_depth_repeat_requires_explicit_same_log_link(self):
        # One immutable captured stderr, not a reconstructed synthetic native
        # run. Replay qualifies parser interpretation only; no engine executes.
        path=Path(os.environ['CAT_DEPTH14_NATIVE_LOG_PATH'])
        with path.open('rb')as stream:raw=stream.read(subject.MAX_LOG_BYTES+1)
        self.assertEqual(len(raw),301978)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),'e7eb45fb5446bf9734bf628130b700d7ec256bb9d7310c432f42f74d58187592')
        device='CUDA_NVIDIA GeForce RTX 3080 Ti_0000:01:00_OptiX'
        prior='27308-1796175020501002000';current='27308-1796175049312801200'
        first=subject.parse_native_log(raw,device,prior)
        self.assertEqual((first['verified'],first['samples'],first['sampling_seconds']),(True,64,.567894))
        self.assertNotIn('pipeline_initialization',first)
        with self.assertRaisesRegex(RuntimeError,'pipeline evidence absent'):
            subject.parse_native_log(raw,device,current)
        linked=subject.parse_native_log(raw,device,current,prior_nonce=prior)
        self.assertEqual((linked['verified'],linked['samples'],linked['sampling_seconds']),(True,64,.611033))
        self.assertEqual(linked['pipeline_initialization'],dict(source='strict-earlier-film-in-same-process',
            prior_nonce=prior,prior=first))
        self.assertFalse(linked['pipeline_evidence_in_current'])
        self.assertEqual((linked['log_sha256'],linked['log_bytes']),(first['log_sha256'],len(raw)))

    def test_linked_repeat_rejects_missing_strict_prior_foreign_scope_or_invalid_current_film(self):
        first,warm=self.warm_log();raw=first+warm
        linked=subject.parse_native_log(raw,'device','1-3',prior_nonce='1-2')
        self.assertTrue(linked['verified']);self.assertFalse(linked['pipeline_evidence_in_current'])
        self.assertEqual(linked['pipeline_initialization']['prior'],subject.parse_native_log(raw,'device','1-2'))
        invalid=[('prior-not-strict',first.replace(b'Buffer allocate: __sbt,',b'missing')+warm,'1-2','1-3'),
            ('wrong-prior-device',first.replace(b'[device]',b'[foreign]')+warm,'1-2','1-3'),
            ('wrong-current-device',first+warm.replace(b'[device]',b'[foreign]'),'1-2','1-3'),
            ('cross-process',first+warm.replace(b'1-3',b'2-3'),'1-2','2-3'),
            ('nonincreasing-timestamp',first.replace(b'1-2',b'1-4')+warm,'1-4','1-3'),
            ('reverse-log-order',warm+first,'1-2','1-3'),
            ('duplicate-prior',first+first+warm,'1-2','1-3'),
            ('duplicate-current',first+warm+warm,'1-2','1-3'),
            ('missing-prior',warm,'1-2','1-3'),
            ('missing-current-end',raw.replace(b'CAT_CATALOGUE_FILM_END 1-3',b'missing'),'1-2','1-3'),
            ('interleaved-film',first+first.replace(b'1-2',b'1-25')+warm,'1-2','1-3'),
            ('interleaved-marker',first+b'CAT_CATALOGUE_FILM_BEGIN 1-25\n'+warm,'1-2','1-3'),
            ('wrong-current-samples',first+warm.replace(b'Rendered 64',b'Rendered 32'),'1-2','1-3'),
            ('nonfinite-current-time',first+warm.replace(b'1.25 seconds',b'nan seconds'),'1-2','1-3'),
            ('no-current-render',first+warm.replace(b'Rendered 64 samples in 1.25 seconds',b'missing'),'1-2','1-3'),
            ('same-nonce',raw,'1-3','1-3')]
        for label,value,prior,current in invalid:
            with self.subTest(label=label),self.assertRaises((RuntimeError,ValueError)):
                subject.parse_native_log(value,'device',current,prior_nonce=prior)
        # Full current initialization also remains valid; it is observed in the
        # current span, not fabricated by a link or required for default callers.
        initialized=subject.parse_native_log(first+first.replace(b'1-2',b'1-3'),'device','1-3',prior_nonce='1-2')
        self.assertTrue(initialized['pipeline_evidence_in_current'])

    def test_actor_passes_prior_nonce_only_to_second_explicit_depth_film(self):
        path=Path(os.environ['CAT_DEPTH14_ACTOR_PATH']);tree=ast.parse(path.read_bytes())
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
        def sampling_assignment(node):
            return isinstance(node,ast.Assign)and any(isinstance(t,ast.Subscript)
                and isinstance(t.value,ast.Name)and t.value.id=='result'and isinstance(t.slice,ast.Constant)
                and t.slice.value=='native_sampling'for t in node.targets) and isinstance(node.value,ast.ListComp)
        bodies=[body for n in ast.walk(main) if isinstance(n,(ast.Try,ast.If)) for body in (n.body,n.orelse)]
        matches=[(body,i)for body in bodies for i,node in enumerate(body)if sampling_assignment(node)]
        self.assertEqual(len(matches),1,'One actual native sampling publication required')
        body,index=matches[0];nodes=[]
        if index and isinstance(body[index-1],ast.If)and 'depth_arm'in ast.unparse(body[index-1].test):
            nodes.append(body[index-1])
        nodes.append(body[index])
        code=compile(ast.fix_missing_locations(ast.Module(body=copy.deepcopy(nodes),type_ignores=[])),str(path),'exec')
        def invoke(arm,keeper=False):
            labels=('O','O2')if arm=='original'else('C','C2')if arm=='current'else('A','A2')
            jobs=[dict(label=label,nonce='10-'+str(i+1))for i,label in enumerate(labels)]
            calls=[];result={'jobs':jobs}
            def parse(*args,**kwargs):calls.append((args,kwargs));return {'explicit_parser_boundary':True}
            def need(value,message):
                if not value:raise ValueError(message)
            scope=dict(result=result,args=NS(depth_arm=arm,keeper14=keeper),active=[{'id':'device'}],raw=b'actual-log-boundary',
                parse_native_log=parse,need=need)
            exec(code,scope)
            self.assertEqual(len(calls),2)
            for i,(args,kwargs)in enumerate(calls):
                self.assertEqual(args,(b'actual-log-boundary','device',jobs[i]['nonce']))
                if arm is not None and i==1:self.assertEqual(kwargs,{'prior_nonce':jobs[0]['nonce']})
                else:self.assertEqual(kwargs,{})
        for arm,keeper in ((None,False),(None,True),('original',False),('current',False)):
            with self.subTest(arm=arm,keeper=keeper):invoke(arm,keeper)


class GPUQueryTests(unittest.TestCase):
    def test_one_fixed_executable_query_and_coherent_fresh_headroom(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = Path(directory)/"never_executed.exe"; executable.write_bytes(b"named fake executable")
            reply = NS(returncode=0, stdout=subject.GPU_NAME+", 12288, 9000, 0\n", stderr="")
            with patch.object(subject, "SMI_PATH", executable), patch.object(subject.subprocess, "run", return_value=reply) as run:
                result = subject.gpu_entry_check()
            self.assertEqual(result["queries"], 1)
            self.assertEqual(run.call_count, 1)
            self.assertEqual(run.call_args.kwargs["timeout"], 3)
            self.assertNotIn("--loop", str(run.call_args.args))

    def test_busy_incoherent_unknown_or_failed_query_never_admits(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = Path(directory)/"never_executed.exe"; executable.write_bytes(b"fake executable")
            for row in ("12288, 8191, 0", "12288, 9000, 16", "0, 9000, 0", "12288, 13000, 0", "12288, 9000, -1"):
                reply = NS(returncode=0, stdout=subject.GPU_NAME+", "+row, stderr="")
                with self.subTest(row=row), patch.object(subject, "SMI_PATH", executable), \
                        patch.object(subject.subprocess, "run", return_value=reply), self.assertRaises(RuntimeError):
                    subject.gpu_entry_check()


class EntryAndBudgetTests(unittest.TestCase):
    def test_actual_cpu_authority_refuses_before_start_inputs_output_or_native_import(self):
        import resource_safety
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); path = root/"hold.json"
            path.write_text(json.dumps(dict(schema="cat-export-resource-safety-hold/1", active=False,
                workEnvelope=dict(schema="cat-tiny-cpu-work-envelope/1", stage="tiny-cpu-api", maxJobBytes=512*2**20,
                    maxResidentBytes=256*2**20, maxTimeoutSeconds=30, blenderThreads=1,
                    allowedWorkers=[dict(path="runtime/cataphract-fast-export-20261102/bounded_mesh_cleanup_probe.py", sha256="1"*64)]))))
            arguments = ["probe", "--", "--source-ref", "a"*40, "--start-token", str(root/"START"),
                "--out", str(root/"out"), "--scratch", str(root/"scratch")]
            with patch.object(resource_safety, "HOLD_PATH", path), patch.object(subject.sys, "argv", arguments), self.assertRaises(ValueError):
                subject.main()
            self.assertEqual({p.name for p in root.iterdir()}, {"hold.json"})

    def test_allocated_output_cap_counts_cluster_size_and_never_large_test_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); out, scratch = root/"out", root/"scratch"; out.mkdir(); scratch.mkdir()
            (out/"onebyte").write_bytes(b"x")
            with patch.object(subject, "MAX_OUTPUT_BYTES", 512), self.assertRaisesRegex(RuntimeError, "allocated"):
                subject.check_output(out, scratch, 4096, reserve=0)

    def test_guard_meter_forwards_failure_and_restores_instance_attribute_exactly(self):
        calls = []
        def original(): calls.append(1); raise RuntimeError("original full guard")
        loader = NS(verify=original)
        meter = subject.CanonicalMeter(loader, lambda *a, **k: None)
        with self.assertRaisesRegex(RuntimeError, "original full guard"): loader.verify()
        result = meter.close()
        self.assertIs(loader.verify, original)
        self.assertEqual(calls, [1])
        self.assertFalse(result["rows"][0]["complete"])


if __name__ == "__main__": unittest.main()
