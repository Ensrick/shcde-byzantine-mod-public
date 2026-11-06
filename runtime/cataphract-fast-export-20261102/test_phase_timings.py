"""Real codec/queue/spool/frozen Writer; fake rendering and shadow service.

These controls qualify metadata passthrough only, not native pixels or speed.
"""
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents
            if (path / "runtime/cataphract-fast-export-20261102/phase_export.py").is_file())
FAST = ROOT / "runtime/cataphract-fast-export-20261102"
sys.path.insert(0, str(FAST))
import phase_export as baseline
import test_phase_export as fields

spec = importlib.util.spec_from_file_location("phase_timing_rebase", HERE / "phase_export.py")
candidate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(candidate)
candidate.PROJECTION = baseline.PROJECTION


def report():
    # 75 existing producer reports, covering the same 592 render views.
    batches = [dict(arm="pbr2x", width=8, height=8, entries=8 if index < 73 else 4,
                    render_seconds=.1, read_and_crop_seconds=.02,
                    transport="direct" if index else "exr",
                    render_includes_field_readback=bool(index))
               for index in range(75)]
    return dict(views=592, mode="pbr2x", pool_stage_seconds=.5,
                synchronous_encode_seconds=0., sink_callback_seconds=.75, batches=batches)


class Tests(unittest.TestCase):
    def setUp(self):
        owner = patch.object(fields, "WORK", ROOT / "_work/cataphract-fast-export-20261102/phase_timing_rebase_source/fixtures")
        owner.start()
        self.addCleanup(owner.stop)

    def fixture(self):
        value = fields.Tests("test_complete_actual80_writer640_packets_are_mapped_and_canonical_with_backpressure")
        value.setUp()
        self.addCleanup(value.tearDown)
        return value

    def test_existing_timings_preserve_all640_packet_and_index_bytes(self):
        old, new = self.fixture(), self.fixture()
        data = report()
        data["unrequested_fields"] = object()
        data["batches"][0]["unrequested_array"] = object()
        stream, calls = new.capture.stream_fields, []

        def observed(*args, **kwargs):
            calls.append(kwargs)
            result = stream(*args, **kwargs)
            result.update(data)
            return result

        new.capture.stream_fields = observed
        before = baseline.PhaseExporter(old.capture, old.writers, old.client, old.root / "spool").export_phase(0, 96)
        after = candidate.PhaseExporter(new.capture, new.writers, new.client, new.root / "spool").export_phase(0, 96)
        self.assertEqual((after["packets"], after["render_packets"], after["shadow_packets"]), (640, 592, 48))
        for key, writer in new.writers.items():
            writer.flush()
            old.writers[key].flush()
            self.assertEqual(writer.path.read_bytes(), old.writers[key].path.read_bytes())
            self.assertEqual(writer.index.read_bytes(), old.writers[key].index.read_bytes())
        self.assertEqual(after["spool_sha256"], before["spool_sha256"])
        self.assertEqual({key: value for key, value in after.items() if key != "stream_timings"}, before)
        timing = after["stream_timings"]
        self.assertEqual(timing, report())
        self.assertEqual(len(timing["batches"]), 75)
        self.assertEqual(sum(batch["entries"] for batch in timing["batches"]), 592)
        self.assertLess(len(json.dumps(timing, indent=2).encode("utf8")), 32768)
        data["batches"][0]["render_seconds"] = 99.
        data["batches"].append({})
        self.assertEqual(timing, report())
        self.assertEqual(calls, [{"mode": "pbr2x"}])
        self.assertEqual(new.capture.snapshots, [96])
        self.assertEqual(len(new.client.calls), 8)
        self.assertFalse(new.capture.closed or new.client.closed)

    def test_legacy_stream_without_timings_preserves_receipt_shape(self):
        value = self.fixture()
        result = candidate.PhaseExporter(value.capture, value.writers, value.client, value.root / "spool").export_phase(0, 96)
        self.assertNotIn("stream_timings", result)
        self.assertTrue(result["writers_flushed"])
        self.assertEqual((result["packets"], result["render_packets"], result["shadow_packets"]), (640, 592, 48))
        self.assertFalse(value.capture.closed or value.client.closed)


if __name__ == "__main__":
    unittest.main()
