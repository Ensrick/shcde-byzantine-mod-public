"""Small synthetic captured-file fixtures, not a game/profiler execution."""
import copy
import contextlib
import ctypes
import io
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.dont_write_bytecode = True
SOURCE = Path(__file__).resolve().parents[1] / "art_frame_occupancy.py"
spec = importlib.util.spec_from_file_location("art_frame_occupancy_under_test", SOURCE)
reader = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = reader
spec.loader.exec_module(reader)
RUN, ROOT, ARGS = "byz-fixture-1", "captured/run-1", "-batchmode -byz-run byz-fixture-1 -byz-scenario S1"


def frame(identity=2, start=100, end=200, **changes):
    result = {"schema": "byz-selftest/1", "run": RUN, "type": "bzstat", "topic": "frame", "kind": "counter",
        "frame": identity, "driver_interval": identity - 1, "window": 7, "clock_domain": reader.DOMAIN,
        "clock_frequency": 1000, "interval_clock_valid": True,
        "interval_start_timestamp": start, "interval_end_timestamp": end,
        "interval_start_thread_id": 3, "interval_end_thread_id": 3, "sw_ms": end - start}
    result.update(changes)
    return result


def scope(identity=1, start=100, end=150, **changes):
    fields = {"schema": "1", "kind": "counter", "plugin": "fixture.owner", "ver": "1", "sha256": "a" * 64,
        "identity_known": "1", "event": "art-phase", "stage": "read", "asset": "a quoted=asset", "operation_id": identity,
        "parent_id": 0, "clock_domain": reader.DOMAIN, "clock_frequency": 1000, "clock_valid": "1",
        "start_timestamp": start, "end_timestamp": end, "start_thread_id": 3, "end_thread_id": 3,
        "elapsed_ms": end - start, "result": "ok"}
    fields.update(changes)
    return fields


def art_line(fields):
    def value(v):
        text = str(v)
        return json.dumps(text) if any(c.isspace() or c in '\\"=' for c in text) else text
    return "[Info : Fixture] BZSTAT " + " ".join(k + "=" + value(v) for k, v in fields.items())


class Capture:
    def __init__(self, root, frames=None, scopes=None):
        self.root = Path(root)
        self.state = {"Schema": "byz-selftest-runner/1", "Phase": "done", "Launched": True,
            "RunId": RUN, "Run": ROOT, "Scenario": "S1", "GamePid": 42,
            "LaunchAtUtc": "2026-10-22T01:02:03Z", "ExitAtUtc": "2026-10-22T01:03:03Z",
            "LaunchArguments": ARGS, "GameExitCode": 0}
        self.runner = "[01:02:03] Game PID 42 on private desktop ByzFixture; arguments: " + ARGS + "\n"
        self.log_header = "[Info : Harness] [ByzSelfTest] RUN " + RUN + " scenario S1 armed 2026-10-22T01:02:04Z\n"
        self.scopes = [scope()] if scopes is None else scopes
        self.frames = [frame()] if frames is None else frames
        self.extra_log = []
        self.extra_rows = []
        self.status = "FAIL"  # Reader qualification never turns this into QA PASS.

    def write(self):
        (self.root / "run-state.json").write_text(json.dumps(self.state), encoding="utf-8")
        (self.root / "runner.log").write_text(self.runner, encoding="utf-8")
        (self.root / "LogOutput.log").write_text(self.log_header + "\n".join(map(art_line, self.scopes)) + "\n" + "\n".join(self.extra_log), encoding="utf-8")
        base = {"schema": "byz-selftest/1", "run": RUN}
        rows = [dict(base, type="run", scenario="S1", run_dir=ROOT)] + self.frames + self.extra_rows + [dict(base, type="end", status=self.status)]
        (self.root / "result.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")

    def analyze(self):
        self.write()
        return reader.Analyzer(reader.FrozenFiles(self.root)).analyze()


class OccupancyTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)

    def capture(self, **kwargs):
        return Capture(self.directory.name, **kwargs)

    def test_nested_clipped_union_not_sum(self):
        result = self.capture(scopes=[scope(1, 80, 160), scope(2, 90, 130, parent_id=1),
            scope(3, 145, 180), scope(4, 190, 230)]).analyze()
        row = result["frames"][0]
        self.assertTrue(result["analysis_complete"])
        self.assertEqual(row["clipped_union"], [[100, 180], [190, 200]])
        self.assertEqual((row["observed_art_union_ticks"], row["unattributed_ticks"], row["occupancy_fraction"]), (90, 10, 0.9))
        self.assertEqual(result["provenance"]["raw_driver_status"], "FAIL")

    def test_union_against_independent_per_tick_oracle(self):
        cases = [[(2, 8), (3, 6), (8, 10)], [(0, 3), (5, 8), (4, 7)], [(0, 1), (9, 11)], [(3, 3)], []]
        for spans in cases:
            with self.subTest(spans=spans):
                actual = reader.merged([reader.Span(*s) for s in spans])
                clipped = reader.clipped_union(reader.Span(1, 10), actual, [s.end for s in actual])
                observed = {tick for s in clipped for tick in range(s.start, s.end)}
                expected = {tick for tick in range(1, 10) if any(lo <= tick < hi for lo, hi in spans)}
                self.assertEqual(observed, expected)
                self.assertEqual(sum(s.end - s.start for s in clipped), len(expected))

    def test_owner_local_ids_and_gapped_frames(self):
        result = self.capture(frames=[frame(), frame(8, 300, 400)],
            scopes=[scope(1, 120, 140), scope(1, 135, 160, plugin="other.owner"), scope(2, 310, 330)]).analyze()
        self.assertTrue(result["analysis_complete"])
        self.assertEqual([r["observed_art_union_ticks"] for r in result["frames"]], [40, 20])
        self.assertEqual(result["qualified_scope_count"], 3)

    def test_duplicate_scope_excludes_both(self):
        result = self.capture(scopes=[scope(), scope()]).analyze()
        self.assertFalse(result["analysis_complete"])
        self.assertEqual(result["frames"][0]["observed_art_union_ticks"], 0)
        self.assertIn("duplicate owner-local", str(result["flags"]))

    def test_duplicate_frame_excludes_both(self):
        result = self.capture(frames=[frame(), frame()]).analyze()
        self.assertFalse(result["analysis_complete"])
        self.assertEqual(result["frames"], [])

    def test_incompatible_or_incomplete_scopes_are_flagged(self):
        cases = [{"clock_domain": "custom-IArtClock"}, {"clock_valid": "0"}, {"end_timestamp": None},
            {"start_timestamp": 200, "end_timestamp": 100}, {"end_thread_id": 4}, {"clock_frequency": 0},
            {"clock_frequency": 2000, "elapsed_ms": 25}, {"elapsed_ms": 999}, {"sha256": "unknown"}]
        for changes in cases:
            with self.subTest(changes=changes):
                result = self.capture(scopes=[scope(**changes)]).analyze()
                self.assertFalse(result["analysis_complete"])
                self.assertEqual(result["frames"][0]["observed_art_union_ticks"], 0)

    def test_invalid_frames_never_get_occupancy(self):
        for changes in [{"clock_domain": "custom-IArtClock"}, {"interval_clock_valid": False},
            {"interval_end_timestamp": None}, {"interval_end_thread_id": 9}, {"sw_ms": 99},
            {"driver_interval": 99}, {"interval_start_timestamp": 0}, {"clock_frequency": True}]:
            with self.subTest(changes=changes):
                result = self.capture(frames=[frame(**changes)]).analyze()
                self.assertFalse(result["analysis_complete"])
                self.assertEqual(result["frames"], [])

    def test_overlapping_counter_intervals_refused(self):
        result = self.capture(frames=[frame(), frame(3, 150, 250)]).analyze()
        self.assertEqual(result["frames"], [])
        self.assertIn("overlapping/reversed", str(result["flags"]))

    def test_missing_or_mixed_provenance_refuses_join(self):
        for mutate in [lambda c: c.state.pop("RunId"), lambda c: c.state.update(Phase="launched"),
            lambda c: c.state.update(GamePid=7), lambda c: c.state.update(LaunchAtUtc="invalid"),
            lambda c: setattr(c, "runner", c.runner + c.runner),
            lambda c: setattr(c, "log_header", c.log_header.replace(RUN, "foreign")),
            lambda c: c.extra_rows.append({"schema": "byz-selftest/1", "run": "foreign", "type": "check"})]:
            with self.subTest(mutation=mutate):
                capture = self.capture();mutate(capture)
                with self.assertRaises(reader.EvidenceError):
                    capture.analyze()

    def test_missing_file_torn_record_and_duplicate_json_refused(self):
        capture = self.capture();capture.write();root = capture.root
        (root / "runner.log").unlink()
        with self.assertRaises(reader.EvidenceError):reader.FrozenFiles(root)
        capture.write();p = root / "result.jsonl";p.write_bytes(p.read_bytes().rstrip(b"\n"))
        with self.assertRaises(reader.EvidenceError):reader.FrozenFiles(root)
        capture.write();p.write_text(p.read_text(encoding="utf-8").replace('"topic": "frame"', '"topic": "frame", "topic": "frame"'), encoding="utf-8")
        with self.assertRaises(reader.EvidenceError):reader.Analyzer(reader.FrozenFiles(root)).analyze()

    def test_changed_file_bookend_refused(self):
        capture = self.capture();capture.write();files = reader.FrozenFiles(capture.root)
        with (capture.root / "LogOutput.log").open("a", encoding="utf-8") as stream:stream.write("changed\n")
        with self.assertRaises(reader.EvidenceError):reader.Analyzer(files).analyze()

    def test_lf_and_crlf_share_exact_captured_grammar(self):
        capture = self.capture();capture.write()
        windows = reader.Analyzer(reader.FrozenFiles(capture.root)).analyze()
        for name in reader.LIMITS:
            path = capture.root / name
            path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n"))
        unix = reader.Analyzer(reader.FrozenFiles(capture.root)).analyze()
        self.assertEqual(windows["frames"], unix["frames"])
        self.assertTrue(windows["analysis_complete"] and unix["analysis_complete"])

    def test_unconsumed_startup_duplicate_utc_is_not_a_frame_or_identity(self):
        capture = self.capture();capture.write();path = capture.root / "result.jsonl"
        lines = path.read_text(encoding="utf-8").splitlines()
        prefix = json.dumps({"schema": "byz-selftest/1", "run": RUN})[:-1]
        lines.insert(-1, prefix + ',"type":"bzstat","topic":"startup","utc":"emit","utc":"plugin"}')
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        result = reader.Analyzer(reader.FrozenFiles(capture.root)).analyze()
        self.assertTrue(result["analysis_complete"])
        self.assertEqual(result["unconsumed_duplicate_fields"][0]["keys"], ["utc"])
        self.assertEqual(result["frames"][0]["observed_art_union_ticks"], 50)
        path.write_text(path.read_text(encoding="utf-8").replace('"topic":"startup"', '"topic":"frame","topic":"startup"'), encoding="utf-8")
        with self.assertRaises(reader.EvidenceError):reader.Analyzer(reader.FrozenFiles(capture.root)).analyze()

    def test_duplicate_check_status_cannot_hide_raw_failure(self):
        for first, last in (("FAIL", "PASS"), ("PASS", "FAIL")):
            with self.subTest(first=first, last=last):
                capture = self.capture();capture.write();path = capture.root / "result.jsonl"
                lines = path.read_text(encoding="utf-8").splitlines()
                prefix = json.dumps({"schema": "byz-selftest/1", "run": RUN})[:-1]
                lines.insert(-1, prefix + ',"type":"check","status":"' + first + '","status":"' + last + '"}')
                path.write_text("\n".join(lines) + "\n", encoding="utf-8")
                with self.assertRaisesRegex(reader.EvidenceError, "duplicate consumed/routing JSON field"):
                    reader.Analyzer(reader.FrozenFiles(capture.root)).analyze()

    def test_legacy_flag_cap_preserves_provenance_input_hashes_and_first_flags(self):
        capture = self.capture(frames=[frame(i, clock_domain="missing-legacy") for i in range(2, 1003)])
        capture.write();output = capture.root / "incomplete.json"
        with mock.patch.object(sys, "argv", [str(SOURCE), str(capture.root), "--out", str(output)]):
            with contextlib.redirect_stdout(io.StringIO()):code = reader.main()
        report = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(code, 2)
        self.assertEqual(report["frames"], [])
        self.assertEqual(report["provenance"]["run"], RUN)
        self.assertTrue(report["input_bookends_exact"])
        self.assertEqual(len(report["inputs"]), 4)
        self.assertEqual(len(report["flags"]), 1000)

    def test_raw_failures_are_preserved_and_measured_failed_scope_counts(self):
        capture = self.capture(scopes=[scope(kind="fault", result="failed")])
        capture.extra_log.append("[Error : Actual source] original error remains")
        capture.extra_rows.append({"schema": "byz-selftest/1", "run": RUN, "type": "check", "status": "FAIL", "detail": "raw QA failure"})
        result = capture.analyze()
        self.assertEqual(len(result["raw_errors"]), 3)
        self.assertEqual(result["frames"][0]["observed_art_union_ticks"], 50)
        self.assertEqual(result["provenance"]["raw_driver_status"], "FAIL")

    def test_duplicate_bzstat_tokens_and_drops_flagged(self):
        capture = self.capture();capture.write()
        p = capture.root / "LogOutput.log";p.write_text(p.read_text(encoding="utf-8").replace("operation_id=1", "operation_id=1 operation_id=1"), encoding="utf-8")
        result = reader.Analyzer(reader.FrozenFiles(capture.root)).analyze()
        self.assertFalse(result["analysis_complete"])
        self.assertIn("duplicate evidence field", str(result["flags"]))
        capture = self.capture();capture.extra_log.append(art_line({"schema": "1", "kind": "summary", "event": "art-summary", "record_drops": 1}))
        self.assertFalse(capture.analyze()["analysis_complete"])

    def test_empty_art_is_zero_observed_not_idle_claim(self):
        result = self.capture(scopes=[]).analyze()
        self.assertEqual(result["frames"][0]["unattributed_ticks"], 100)
        self.assertIn("not CPU idle time", " ".join(result["limits"]))


if __name__ == "__main__":
    started = time.monotonic()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(OccupancyTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    elapsed = time.monotonic() - started
    # Self-read only: record actual Windows fixture peak instead of a claimed cap.
    peak = None
    if sys.platform == "win32":
        class Counters(ctypes.Structure):
            _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [(n, ctypes.c_size_t) for n in
                ("peakWorkingSet", "workingSet", "pagedQuotaPeak", "pagedQuota", "nonPagedQuotaPeak", "nonPagedQuota", "pageFile", "peakPageFile", "privateUsage")]
        counters = Counters();counters.cb = ctypes.sizeof(counters)
        kernel = ctypes.WinDLL("kernel32");kernel.GetCurrentProcess.restype = ctypes.c_void_p
        psapi = ctypes.WinDLL("psapi");psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
        if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
            raise RuntimeError("fixture memory readback failed")
        peak = max(counters.peakWorkingSet, counters.peakPageFile)
        if peak >= 128 * 1024**2:raise RuntimeError("fixture exceeded128MiB")
    if elapsed >= 90:raise RuntimeError("fixture exceeded90s")
    print(json.dumps({"tests": result.testsRun, "failures": len(result.failures), "errors": len(result.errors), "seconds": elapsed, "peakBytes": peak}))
    raise SystemExit(0 if result.wasSuccessful() else 1)
