"""Controlled pure-worker tests; no Blender, executor globals or game state."""
from concurrent.futures import CancelledError
import gc
import importlib.util
from pathlib import Path
import threading
import unittest
from unittest.mock import patch
import weakref
import zlib

import numpy as np

HERE = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[name] = module  # dataclass resolves its defining module.
    spec.loader.exec_module(module)
    return module


pipeline = load("bounded_packet_pipeline_candidate", HERE/"packet_pipeline.py")
native = load("pipeline_actual_native_encoder", HERE/"native_packet.py")


def fields(tag=0., height=2, width=2):
    rgba = np.ones((height, width, 4), np.float32)
    rgba[:, :, 0] = tag
    return rgba, np.full((height, width), 29.6825008392334, np.float32), np.zeros((height, width), np.float32)


def fake_encode(rgba, depth, team, origin, *, compression_level):
    return str(int(rgba[0, 0, 0])).encode(), dict(level=compression_level, origin=origin)


def flattened(error):
    if isinstance(error, BaseExceptionGroup):
        return [leaf for child in error.exceptions for leaf in flattened(child)]
    return [error]


class PipelineTests(unittest.TestCase):
    def test_actual_queue_observer_sees_immutable_bytes_before_encoding(self):
        order = []
        owner = threading.get_ident()
        source = fields(5.)
        def observe(key, arrays):
            self.assertEqual((key, threading.get_ident()), ("target", owner))
            self.assertEqual([array.tobytes() for array in arrays],
                             [array.tobytes() for array in source])
            for array in arrays:
                with self.assertRaises(ValueError):
                    array.setflags(write=True)
            order.append("copied")
        def encode(*args, **kwargs):
            order.append("encoder")
            return fake_encode(*args, **kwargs)
        queue = pipeline.PacketEncodePipeline(encoder=encode, sink=lambda *_: order.append("spool"),
                                               observe_copied=observe)
        with queue:
            queue.submit("target", *source)
        self.assertEqual(order, ["copied", "encoder", "spool"])
        self.assert_released(queue)

    def test_observer_failure_retires_admission_without_encoding(self):
        def refuse(*_):
            raise ValueError("different coverage")
        queue = pipeline.PacketEncodePipeline(encoder=lambda *_: self.fail("Unexpected encoding"),
                                               sink=lambda *_: self.fail("Unexpected spool write"),
                                               observe_copied=refuse)
        with self.assertRaisesRegex(ValueError, "different coverage"), queue:
            queue.submit("target", *fields())
        self.assert_released(queue)

    def assert_released(self, queue):
        self.assertEqual(queue.stats["owned_input_bytes"], 0)
        self.assertEqual(queue.stats["pending"], 0)
        self.assertTrue(queue.stats["closed"])
        self.assertFalse(any(t.name.startswith(queue.thread_name_prefix) for t in threading.enumerate()))

    def coordinator(self, wait_for, action, release):
        errors = []
        def run():
            try:
                if not wait_for.wait(2):
                    raise AssertionError("Controlled test never reached its expected boundary")
                action()
            except BaseException as error:
                errors.append(error)
            finally:
                release.set()
        thread = threading.Thread(target=run, name="PacketPipelineTestCoordinator")
        thread.start()
        return thread, errors

    def test_real_encoder_l1_preserves_l6_header_depth_pixels_and_owner_sink(self):
        owner, rows = threading.get_ident(), []
        queue = pipeline.PacketEncodePipeline(encoder=native.encode,
            sink=lambda key, packet, info: rows.append((key, packet, info, threading.get_ident())), compression_level=1)
        with queue:
            for key in range(5):
                queue.submit(key, *fields(key/10), origin=(7, 13))
            self.assertEqual(queue.drain(), 5)
        self.assertEqual([r[0] for r in rows], list(range(5)))
        for key, packet, info, writer in rows:
            expected, _ = native.encode(*fields(key/10), origin=(7, 13))
            self.assertEqual(packet[:16], expected[:16])
            self.assertEqual(zlib.decompress(packet[16:], -15), zlib.decompress(expected[16:], -15))
            self.assertEqual(info["bytes"], len(packet))
            self.assertEqual(writer, owner)
        self.assert_released(queue)

    def test_admission_owned_copy_is_contiguous_truly_immutable_and_isolated(self):
        started, release, observed, refs = threading.Event(), threading.Event(), [], []
        source = tuple(a[:, ::-1] for a in fields(4.))
        expected = [a.copy() for a in source]
        def encode(rgba, depth, team, origin, *, compression_level):
            arrays = (rgba, depth, team)
            refs.extend(weakref.ref(a) for a in arrays)
            started.set()
            if not release.wait(2): raise RuntimeError("Copy test worker was not released")
            for a, value in zip(arrays, expected):
                np.testing.assert_array_equal(a, value)
                self.assertTrue(a.flags.c_contiguous)
                self.assertFalse(a.flags.writeable)
                with self.assertRaises(ValueError): a.setflags(write=True)
            observed.append(True)
            return b"immutable", {}
        queue = pipeline.PacketEncodePipeline(encoder=encode, sink=lambda *args: None)
        with queue:
            queue.submit("snapshot", *source)
            self.assertTrue(started.wait(2))
            for value in source: value[:] = 7
            release.set()
        self.assertEqual(observed, [True])
        gc.collect()
        self.assertTrue(all(ref() is None for ref in refs))
        self.assert_released(queue)

    def bounded_admission(self, *, max_pending, budget, submitted):
        release, draining = threading.Event(), threading.Event()
        copied, writes = [], []
        def encoder(*args, **kwargs):
            if not release.wait(2): raise RuntimeError("Admission worker was not released")
            return fake_encode(*args, **kwargs)
        queue = pipeline.PacketEncodePipeline(encoder=encoder, sink=lambda key, *a: writes.append(key),
            max_pending=max_pending, max_owned_input_bytes=budget)
        original_copy, original_drain = queue._copy_inputs, queue._drain_one
        def copy(values):
            copied.append(int(values[0][0, 0, 0]))
            return original_copy(values)
        def drain():
            draining.set()
            return original_drain()
        with queue, patch.object(queue, "_copy_inputs", copy), patch.object(queue, "_drain_one", drain):
            for key in range(submitted): queue.submit(key, *fields(key))
            before = queue.stats["owned_input_bytes"]
            def inspect_block():
                self.assertEqual(len(copied), submitted)
                self.assertEqual(queue.stats["pending"], submitted)
                self.assertEqual(queue.stats["owned_input_bytes"], before)
            helper, failures = self.coordinator(draining, inspect_block, release)
            queue.submit(submitted, *fields(submitted))
            helper.join(2)
            self.assertFalse(helper.is_alive())
            self.assertEqual(failures, [])
        self.assertEqual(writes, list(range(submitted+1)))
        self.assertLessEqual(queue.stats["peak_pending"], max_pending)
        self.assertLessEqual(queue.stats["peak_owned_input_bytes"], budget)
        self.assert_released(queue)

    def test_eight_job_cap_blocks_before_ninth_copy(self):
        self.bounded_admission(max_pending=8, budget=32*pipeline.MIB, submitted=8)

    def test_byte_cap_blocks_before_next_copy_independently_of_job_cap(self):
        size = sum(a.nbytes for a in fields())
        self.bounded_admission(max_pending=8, budget=2*size, submitted=2)

    def test_later_completion_never_overtakes_first_bank_write(self):
        second, completed, written = threading.Event(), [], []
        def encoder(rgba, *args, **kwargs):
            key = int(rgba[0, 0, 0])
            if key == 0:
                if not second.wait(2): raise RuntimeError("Second job did not run concurrently")
            else:
                completed.append(1)
                second.set()
            if key == 0: completed.append(0)
            return str(key).encode(), {}
        queue = pipeline.PacketEncodePipeline(encoder=encoder, sink=lambda key, *args: written.append(key))
        with queue:
            queue.submit(0, *fields(0))
            queue.submit(1, *fields(1))
        self.assertEqual(completed, [1, 0])
        self.assertEqual(written, [0, 1])
        self.assert_released(queue)

    def test_every_concurrent_encode_exception_propagates(self):
        barrier, written = threading.Barrier(2), []
        def encoder(rgba, *args, **kwargs):
            barrier.wait(2)
            if int(rgba[0, 0, 0]) == 0: raise ValueError("first encoder")
            raise RuntimeError("second encoder")
        queue = pipeline.PacketEncodePipeline(encoder=encoder, sink=lambda *args: written.append(True))
        with self.assertRaises(ExceptionGroup) as caught:
            with queue:
                queue.submit(0, *fields(0))
                queue.submit(1, *fields(1))
                queue.drain()
        self.assertEqual({str(e) for e in flattened(caught.exception)}, {"first encoder", "second encoder"})
        self.assertEqual(written, [])
        self.assert_released(queue)

    def test_caught_worker_failure_still_fails_phase_closure(self):
        def encoder(*args, **kwargs): raise ValueError("phase remains failed")
        queue = pipeline.PacketEncodePipeline(encoder=encoder, sink=lambda *args: self.fail("Unexpected write"))
        with self.assertRaisesRegex(ValueError, "phase remains failed"):
            with queue:
                queue.submit(0, *fields())
                try: queue.drain()
                except ValueError: pass
        self.assert_released(queue)

    def test_retained_exception_group_does_not_retain_owned_input_arrays(self):
        refs = []
        def nested(rgba, depth, team):
            refs.extend(weakref.ref(a) for a in (rgba, depth, team))
            raise ValueError("nested worker inputs")
        def encoder(rgba, depth, team, origin, *, compression_level):
            try: nested(rgba, depth, team)
            except ValueError as error:
                raise ExceptionGroup("worker group", [error])
        queue = pipeline.PacketEncodePipeline(encoder=encoder, sink=lambda *a: None)
        with self.assertRaises(ExceptionGroup) as caught:
            with queue: queue.submit(0, *fields())
        self.assertEqual([str(e) for e in flattened(caught.exception)], ["nested worker inputs"])
        gc.collect()
        self.assertTrue(all(ref() is None for ref in refs))
        self.assert_released(queue)

    def test_later_body_failure_preserves_earlier_caught_encoder_failure(self):
        def encoder(*args, **kwargs): raise ValueError("earlier encoder failure")
        queue = pipeline.PacketEncodePipeline(encoder=encoder, sink=lambda *a: None)
        with self.assertRaises(ExceptionGroup) as caught:
            with queue:
                queue.submit(0, *fields())
                try: queue.drain()
                except ValueError: pass
                raise RuntimeError("later body failure")
        self.assertEqual({str(e) for e in flattened(caught.exception)}, {"earlier encoder failure", "later body failure"})
        self.assert_released(queue)

    def test_invalid_encoder_return_does_not_retain_owned_inputs(self):
        refs = []
        def encoder(rgba, depth, team, origin, *, compression_level):
            refs.extend(weakref.ref(a) for a in (rgba, depth, team))
            return rgba, {}  # Deliberately violates the immutable-bytes contract.
        queue = pipeline.PacketEncodePipeline(encoder=encoder, sink=lambda *a: self.fail("Malformed result reached sink"))
        caught = []
        try:
            with queue: queue.submit(0, *fields())
        except TypeError as error:
            caught.append(error)  # assertRaises strips tracebacks and would hide this leak.
        self.assertEqual(len(caught), 1)
        self.assertIsNotNone(caught[0].__traceback__)
        self.assertIn("immutable packet bytes", str(caught[0]))
        gc.collect()
        self.assertTrue(all(ref() is None for ref in refs))
        self.assert_released(queue)

    def test_body_wrapper_does_not_duplicate_previously_propagated_worker_leaves(self):
        earlier = []
        def encoder(*args, **kwargs): raise ValueError("earlier encoder failure")
        queue = pipeline.PacketEncodePipeline(encoder=encoder, sink=lambda *a: None)
        with self.assertRaises(ExceptionGroup) as caught:
            with queue:
                queue.submit(0, *fields())
                try: queue.drain()
                except ValueError as error: earlier.append(error)
                raise ExceptionGroup("later body group", [earlier[0], RuntimeError("later body failure")])
        leaves = flattened(caught.exception)
        self.assertEqual(sum(e is earlier[0] for e in leaves), 1)
        self.assertEqual({str(e) for e in leaves}, {"earlier encoder failure", "later body failure"})
        self.assert_released(queue)

    def test_partial_executor_submit_failure_does_not_lose_running_encoder_error(self):
        started, aborting, release = threading.Event(), threading.Event(), threading.Event()
        actual_executor = pipeline.ThreadPoolExecutor
        class FailedAfterEnqueue(actual_executor):
            def submit(self, *args, **kwargs):
                super().submit(*args, **kwargs)
                if not started.wait(2): raise AssertionError("Scheduled encoder never started")
                raise RuntimeError("partial enqueue failure")
        def encoder(*args, **kwargs):
            started.set()
            if not release.wait(2): raise AssertionError("Partial enqueue worker was not released")
            raise ValueError("running encoder failure")
        queue = pipeline.PacketEncodePipeline(encoder=encoder, sink=lambda *a: self.fail("Unexpected write"))
        original_abort = queue._abort
        def abort():
            aborting.set()
            return original_abort()
        helper, failures = self.coordinator(aborting, lambda: None, release)
        with self.assertRaises(ExceptionGroup) as caught:
            with queue, patch.object(pipeline, "ThreadPoolExecutor", FailedAfterEnqueue), patch.object(queue, "_abort", abort):
                queue.submit(0, *fields())
        helper.join(2)
        self.assertFalse(helper.is_alive())
        self.assertEqual(failures, [])
        self.assertEqual({str(e) for e in flattened(caught.exception)}, {"partial enqueue failure", "running encoder failure"})
        self.assert_released(queue)

    def cancellation_case(self, kind):
        started, release, waiting_cancelled, written, encoded = threading.Event(), threading.Event(), threading.Event(), [], []
        def encoder(rgba, *args, **kwargs):
            key = int(rgba[0, 0, 0]); encoded.append(key)
            if key == (1 if kind == "sink" else 0):
                started.set()
                if not release.wait(2): raise RuntimeError("Cancellation worker was not released")
            return str(key).encode(), {}
        def sink(key, *args):
            written.append(key)
            if kind == "sink": raise OSError("sink failed")
        queue = pipeline.PacketEncodePipeline(encoder=encoder, sink=sink, max_workers=1)
        expected = OSError if kind == "sink" else CancelledError if kind == "cancel" else KeyError
        helper = failures = None
        with self.assertRaises(expected):
            with queue:
                for key in range(4): queue.submit(key, *fields(key))
                self.assertTrue(started.wait(2))
                pending = list(queue._pending)
                pending[2].future.add_done_callback(lambda f: waiting_cancelled.set() if f.cancelled() else None)
                helper, failures = self.coordinator(waiting_cancelled, lambda: None, release)
                if kind == "sink": queue.drain()
                elif kind == "cancel": queue.cancel()
                else: raise KeyError("body failed")
        helper.join(2)
        self.assertFalse(helper.is_alive())
        self.assertEqual(failures, [])
        self.assertEqual(written, [0] if kind == "sink" else [])
        self.assertTrue(set(encoded).issubset({0, 1} if kind == "sink" else {0}))
        self.assertGreaterEqual(queue.stats["cancelled"], 2)
        self.assert_released(queue)

    def test_sink_failure_cancels_waiting_work_and_joins_running_work(self):
        self.cancellation_case("sink")

    def test_body_failure_cancels_without_writing_completed_results(self):
        self.cancellation_case("body")

    def test_explicit_cancel_fails_phase_and_cleans_every_slot(self):
        self.cancellation_case("cancel")

    def test_oversized_packet_and_copy_failure_release_without_hidden_work(self):
        queue = pipeline.PacketEncodePipeline(encoder=fake_encode, sink=lambda *a: None, max_owned_input_bytes=24)
        with queue:
            with patch.object(queue, "_copy_inputs", side_effect=AssertionError("Must not copy")):
                with self.assertRaises(ValueError): queue.submit(0, *fields())
            self.assertEqual(queue.stats["owned_input_bytes"], 0)
            self.assertIsNone(queue._executor)
        self.assert_released(queue)
        queue = pipeline.PacketEncodePipeline(encoder=fake_encode, sink=lambda *a: None)
        with self.assertRaises(MemoryError):
            with queue, patch.object(queue, "_copy_inputs", side_effect=MemoryError("injected copy failure")):
                queue.submit(0, *fields())
        self.assert_released(queue)

    def test_owner_and_sink_reentry_guards(self):
        queue = pipeline.PacketEncodePipeline(encoder=fake_encode, sink=lambda *a: queue.drain())
        failures = []
        with self.assertRaisesRegex(RuntimeError, "re-enter"):
            with queue:
                def foreign():
                    try: queue.submit(9, *fields())
                    except BaseException as error: failures.append(error)
                helper = threading.Thread(target=foreign)
                helper.start(); helper.join(2)
                self.assertIsInstance(failures[0], RuntimeError)
                queue.submit(0, *fields())
        self.assert_released(queue)

    def test_config_and_context_contracts_have_no_background_side_effect(self):
        for kwargs in (dict(max_pending=9), dict(max_workers=3), dict(max_owned_input_bytes=129*pipeline.MIB),
                       dict(max_pending=True), dict(compression_level=False), dict(compression_level=2)):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                pipeline.PacketEncodePipeline(encoder=fake_encode, sink=lambda *args: None, **kwargs)
        queue = pipeline.PacketEncodePipeline(encoder=fake_encode, sink=lambda *args: None)
        with self.assertRaises(RuntimeError): queue.submit(0, *fields())
        queue.close()
        self.assert_released(queue)


if __name__ == "__main__":
    unittest.main()
