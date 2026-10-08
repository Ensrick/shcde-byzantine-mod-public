"""Reject false/empty release evidence even when Python runs with -O.

Synthetic files exercise the receipt schema, not game behavior. The production
startup and installer suites separately cover those paths.
"""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HELPER = Path(__file__).with_name("fire_release_receipts.py")
spec = importlib.util.spec_from_file_location("fire_release_receipts", HELPER)
receipts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(receipts)


class ReceiptChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="fire-receipt-check-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.candidate = self.root / "candidate.dll"
        self.extender = self.root / "SE.dll"
        self.producer = self.root / "check.dll"
        self.candidate.write_bytes(b"synthetic candidate")
        self.extender.write_bytes(b"synthetic SE")
        self.producer.write_bytes(b"synthetic producer")
        self.raw = self.root / "raw.json"
        self.out = self.root / "receipt.json"
        self.valid = dict(schema="fire_production_startup_checks/1", passed=True,
                          actualProductionConstructorSucceeded=True,
                          actualRegisteredSESubject=True,
                          candidateSha256=receipts.sha(self.candidate),
                          scriptExtenderSha256=receipts.sha(self.extender),
                          scenarios=[dict(name="actual route", passed=True), dict(name="actual planner", passed=True)],
                          startupScenarios=[dict(name="actual route", passed=True)],
                          plannerScenarios=[dict(name="actual planner", passed=True)])
        self.write_raw(self.valid)

    def write_raw(self, data):
        self.raw.write_text(json.dumps(data), encoding="utf-8")

    def command(self, **overrides):
        opts = dict(producer=str(self.producer), command=json.dumps(["dotnet", str(self.producer)]), exit="0")
        opts.update(overrides)
        return [sys.executable, "-O", str(HELPER), "check", "startup", str(self.candidate),
                "synthetic-source-commit", str(self.extender), str(self.raw), str(self.out),
                "--scenario", "actual route", "--limits", "synthetic schema fixture",
                "--producer", opts["producer"], "--command-json", opts["command"], "--exit-code", opts["exit"]]

    def test_valid_receipt_binds_raw_producer_and_actual_argv(self):
        # Actual execution interleaves startup/lifecycle and planner cases;
        # named partitions represent the same complete set, not execution order.
        self.write_raw({**self.valid, "scenarios": list(reversed(self.valid["scenarios"]))})
        argv = self.command()
        argv += ["--command-json", json.dumps(["dotnet", str(self.producer), "--second"])]
        run = subprocess.run(argv, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(self.out.read_text())
        self.assertEqual(result["producer"], [dict(path=str(self.producer.resolve()), sha256=receipts.sha(self.producer))])
        self.assertEqual(result["raw"]["sha256"], receipts.sha(self.raw))
        self.assertEqual(result["command"], ["dotnet", str(self.producer)])
        self.assertEqual(result["commands"], [dict(argv=["dotnet", str(self.producer)], exitCode=0),
                                              dict(argv=["dotnet", str(self.producer), "--second"], exitCode=0)])

    def test_failed_constructor_and_identity_rejected_under_optimization(self):
        edits = [dict(schema="unknown"), dict(passed=False), dict(actualProductionConstructorSucceeded=False),
                 dict(actualRegisteredSESubject=False), dict(candidateSha256="wrong"),
                 dict(scriptExtenderSha256="wrong"), dict(scenarios=[]),
                 dict(scenarios=[dict(name="failed", passed=False)]), dict(scenarios=["not an object"])]
        for edit in edits:
            with self.subTest(edit=edit):
                self.write_raw({**self.valid, **edit})
                run = subprocess.run(self.command(), capture_output=True, text=True)
                self.assertNotEqual(run.returncode, 0, run.stdout)
                self.assertFalse(self.out.exists())

    def test_failed_or_missing_producer_invocation_rejected(self):
        edits = [dict(exit="1"), dict(producer=str(self.root / "missing.dll")),
                 dict(command="[]"), dict(command='"scalar"'), dict(command='[42]'),
                 dict(command='[""]'), dict(command='["   "]')]
        for edit in edits:
            with self.subTest(edit=edit):
                run = subprocess.run(self.command(**edit), capture_output=True, text=True)
                self.assertNotEqual(run.returncode, 0, run.stdout)
                self.assertFalse(self.out.exists())

    def test_unexecuted_duplicate_or_mismatched_scenarios_rejected(self):
        edits = [dict(startupScenarios=[]),
                 dict(startupScenarios=[dict(name="unexecuted", passed=True)]),
                 dict(startupScenarios=[dict(name="actual route", passed=True)] * 2),
                 dict(scenarios=[dict(name="actual route", passed=True)] * 2),
                 dict(plannerScenarios=[dict(name="", passed=True)])]
        for edit in edits:
            with self.subTest(edit=edit):
                self.write_raw({**self.valid, **edit})
                run = subprocess.run(self.command(), capture_output=True, text=True)
                self.assertNotEqual(run.returncode, 0, run.stdout)
                self.assertFalse(self.out.exists())
        self.write_raw(self.valid)
        argv = self.command()
        argv[argv.index("--scenario") + 1] = "required scenario never executed"
        run = subprocess.run(argv, capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0, run.stdout)
        self.assertFalse(self.out.exists())

    def test_other_raw_gate_failure_markers_rejected(self):
        cases = [("scope", dict(candidateSha256=receipts.sha(self.candidate), preservedMethods=0, preservedTypes=1)),
                 ("native-range", dict(native_sha256="wrong", cases=1, results=[{}])),
                 ("native-burn", dict(native_sha256="wrong", tests=[{}]))]
        for name, raw in cases:
            with self.subTest(name=name):
                self.write_raw(raw)
                with self.assertRaises(ValueError):
                    receipts.validate_raw(name, self.raw, self.candidate, self.extender)
        for name, raw in [("production", "FAIL one\nALL CHECKS PASSED"),
                          ("incident", "FAIL one\nproduction-binary handoff and production-geometry assertions"),
                          ("candidate-abi", "PASS: one\nPASS: two\nBROKEN plugin")]:
            with self.subTest(name=name):
                self.raw.write_text(raw, encoding="utf-8")
                with self.assertRaises(ValueError):
                    receipts.validate_raw(name, self.raw, self.candidate, self.extender)


if __name__ == "__main__":
    unittest.main()
