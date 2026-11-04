"""Actual cold entry/wire/failure orchestration; native semantics remain open."""
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import pose_mesh_probe as subject
from pose_update_channel import PoseDelta


class NativeMeshWorkerTests(unittest.TestCase):
    def test_actual_isolated_file_entry_reaches_pin_gate_before_start_native_or_output(self):
        worker = Path(subject.__file__).resolve()
        environment = dict(os.environ)
        environment.pop("PYTHONPATH", None); environment.pop("PYTHONHOME", None)
        code = "import runpy,sys; worker=sys.argv.pop(1); runpy.run_path(worker,run_name='__main__')"
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            result = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(worker), "--",
                "--source-ref", "deliberately-invalid", "--start-token", str(directory/"START.json"),
                "--out", str(directory/"output")], cwd=directory, env=environment,
                capture_output=True, text=True, timeout=20)
            self.assertEqual(list(directory.iterdir()), [])
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("ModuleNotFoundError", result.stderr)
        self.assertIn("A complete committed source reference is required", result.stderr)
        self.assertIn("hybrid_batch_probe.py", result.stderr)

    def test_actual_wire_roundtrip_is_exact_and_tiny_bound_precedes_native(self):
        delta = PoseDelta(1, "synthetic/B", "a"*64, "b"*64, "c"*64, (("mesh/A/x", b"\x00\xff\x80"),))
        restored, count = subject.wire_roundtrip(delta)
        self.assertEqual(restored, delta)
        self.assertGreater(count, 3)
        huge = PoseDelta(1, "synthetic/B", "a"*64, "b"*64, "c"*64, (("mesh/A/x", b"x"*2**20),))
        with self.assertRaisesRegex(RuntimeError, "Tiny native fixture"):
            subject.wire_roundtrip(huge)

    def test_actual_owner_entry_failure_has_durable_failed_result_and_no_allocations(self):
        import frozen_pose
        stages = []
        with patch.object(frozen_pose, "_Owner", side_effect=RuntimeError("owner entry refused")):
            result = subject.run_native(None, None, lambda *a, **k: stages.append(a))
        self.assertFalse(result["complete"])
        self.assertIn("owner entry refused", result["errors"][0])
        self.assertFalse(result["cleanup"]["complete"])
        self.assertEqual(result["poses"], [])
        self.assertEqual(stages, [])


if __name__ == "__main__": unittest.main()
