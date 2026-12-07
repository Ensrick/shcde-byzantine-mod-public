import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from read_startup_pair import analyze, compare, read_pin, utc_ticks


CLOCK = "2026-11-03T23:35:"
HARNESS = "a" * 64
SE = "b" * 64
HEADER = "utc,launch_seconds,pid,private_bytes,working_set_bytes,process_peak_working_set_bytes,observed_phase\n"


def at(second):
    return CLOCK + second + "Z"


def fixture(run_id="synthetic"):
    game = r"C:\Game\Stronghold Crusader Definitive Edition.exe"
    run = r"C:\Retained\Test" + "\\" + run_id
    identity = {"run": run, "runId": run_id, "pid": 77, "exe": game, "runnerLaunchUtc": at("00.0000000"),
                "processStartUtc": at("00.0100001"), "attachedUtc": at("00.5000000")}
    state = {"Schema": "byz-selftest-runner/1", "Phase": "done", "Scenario": "S0", "GraphicsStartup": True,
             "Verified": True, "LockReleased": True, "StepFailures": [], "HashDiff": [], "ListDiff": [],
             "GameExitCode": 0, "MemoryFloor": None, "Run": run, "RunId": run_id, "GamePid": 77,
             "InstalledPluginSha": HARNESS, "PluginSha": HARNESS, "LaunchAtUtc": at("00.0000000"),
             "ExitAtUtc": at("08.0000000"), "PeakWs": 85, "Peak": 180}
    summary = {"schema": "dds_s0_external_measurement/1", "collectorRevision": "mode-profile-successor-1",
               "declaredMode": "G0", "collectorComplete": True, "measurementDataComplete": True,
               "sourceStable": True, "modeProfileValidated": True, "seMatchesExpected": True, "error": None,
               "runnerOverall": "OVERALL FAIL", "runnerPassed": False, "runnerGameExitCode": 0,
               "runnerMemoryFloor": None, "run": run,
               "harnessRunEvidence": {"run": run_id, "harnessSHA256": HARNESS},
               "selectedHarness": {"sha256": HARNESS}, "deployedHarnessObserved": {"sha256": HARNESS},
               "expectedSeSHA256": SE, "installedSeSHA256": SE,
               "readinessObservationIntervals": [
                   {"name": "Main menu reached", "lastAbsentUtc": at("02.0000000"),
                    "firstObservedUtc": at("03.1000000"), "launchToLastAbsentSeconds": 2,
                    "launchToObservedSeconds": 3.1}
               ],
               "sampleCount": 4, "sampledPrivatePeakBytes": 175, "sampledWorkingSetPeakBytes": 85,
               "nearestSampleToFirstMenuObservation": {
                   "utc": at("03.1000001"), "pid": 77, "privateBytes": 160, "workingSetBytes": 80,
                   "processPeakWorkingSetBytes": 84
               }}
    samples = HEADER + "\n".join([
        f"{at('01.0000001')},1.000000,77,100,61,62,startup",
        f"{at('02.1000001')},2.100000,77,150,79,81,startup",
        f"{at('03.1000001')},3.100000,77,160,80,84,graphics-after-menu",
        f"{at('04.1000001')},4.100000,77,175,85,85,graphics-after-menu",
    ]) + "\n"
    return summary, identity, state, samples


class StartupReadbackTests(unittest.TestCase):
    def test_records_distinct_clock_and_peak_scopes(self):
        result = analyze(*fixture())
        self.assertEqual(result["rawRunnerVerdict"], "OVERALL FAIL")
        self.assertEqual(result["launchIntentToProcessStartTicks"], 100001)
        self.assertEqual(result["menuPollFromProcessStartTicks"], [19899999, 30899999])
        self.assertEqual(result["menuPollFromLaunchIntentTicks"], [20000000, 31000000])
        self.assertEqual(result["nearestSampleOffsetFromFirstObservationTicks"], 1)
        self.assertEqual(result["sampleCounts"], {"beforeLastAbsence": 1, "insidePollInterval": 1,
                                                  "atOrAfterFirstObservation": 2})
        self.assertEqual(result["beforeLastAbsenceSampledMaxBytes"], {"private": 100, "workingSet": 61})
        self.assertEqual(result["cumulativeProcessPeakWsSamplesBracketingMenuBytes"], [62, 84])
        self.assertEqual(result["wholeRunPeakBytes"], {"gameWorkingSet": 85, "jobCommit": 180})

    def test_bound_comparison(self):
        first = analyze(*fixture("first"))
        second = analyze(*fixture("second"))
        self.assertEqual(compare(first, second), {
            "firstMinusSecondProcessStartPollRangeTicks": [-11000000, 11000000],
            "resolvedByObservationIntervals": False,
        })
        second["menuPollFromProcessStartTicks"] = [0, 19000000]
        self.assertTrue(compare(first, second)["resolvedByObservationIntervals"])
        with self.assertRaisesRegex(ValueError, "requires two runs"):
            compare(first, first)
        second["harnessSha256"] = "c" * 64
        with self.assertRaisesRegex(ValueError, "different harness"):
            compare(first, second)

    def test_rejects_untrustworthy_run_data(self):
        changes = [
            (0, lambda d: d.update(measurementDataComplete=False), "measurement incomplete"),
            (0, lambda d: d.update(runnerPassed=True), "verdict mismatch"),
            (0, lambda d: d.update(sampleCount=5), "sample count discrepancy"),
            (0, lambda d: d["readinessObservationIntervals"].append(d["readinessObservationIntervals"][0]),
             "Expected one menu"),
            (0, lambda d: d["readinessObservationIntervals"][0].update(launchToObservedSeconds=2.2),
             "scalar disagrees"),
            (0, lambda d: d["readinessObservationIntervals"][0].update(launchToObservedSeconds="3.1"),
             "scalar disagrees"),
            (0, lambda d: d["nearestSampleToFirstMenuObservation"].update(privateBytes=10), "Nearest-menu"),
            (1, lambda d: d.update(pid=78), "identity mismatch"),
            (1, lambda d: d.update(processStartUtc=at("04.0000000")), "creation"),
            (2, lambda d: d.update(LockReleased=False), "Runner closure"),
        ]
        for index, change, expected in changes:
            with self.subTest(expected=expected):
                trial = fixture()
                change(trial[index])
                with self.assertRaisesRegex(ValueError, expected):
                    analyze(*trial)

    def test_rejects_bad_csv_and_timestamps(self):
        summary, identity, state, raw = fixture()
        invalid = [
            (raw.replace(",77,100", ",88,100"), "Sample PID drift"),
            (raw.replace(",1.000000,", ",1.010000,"), "CSV clock"),
            (raw.replace(",79,81,", ",61,61,"), "peak regressed"),
            (raw.replace(",85,85,graphics-after-menu", ",85,85,startup"), "phase disagrees"),
            (raw.replace(",80,84,graphics-after-menu", ",80,84"), "Incomplete memory row"),
        ]
        for candidate, expected in invalid:
            with self.subTest(expected=expected):
                with self.assertRaisesRegex(ValueError, expected):
                    analyze(summary, identity, state, candidate)
        self.assertEqual(utc_ticks(at("00.0000002")) - utc_ticks(at("00.0000001")), 1)
        with self.assertRaisesRegex(ValueError, "exact UTC"):
            utc_ticks(at("00.0000001")[:-1])

    def test_portable_read_only_cli_and_pin_refusal(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = {}
            for side in ("first", "second"):
                manifest[side] = {}
                for role, value in zip(("summary", "identity", "state", "csv"), fixture(side)):
                    path = root / f"{side}-{role}"
                    raw = (value if role == "csv" else json.dumps(value)).encode()
                    path.write_bytes(raw)
                    manifest[side][role] = {"path": path.name, "bytes": len(raw),
                                           "sha256": hashlib.sha256(raw).hexdigest()}
            path = root / "PAIR.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            before = {p.name: p.read_bytes() for p in root.iterdir()}
            argv = [sys.executable, "-I", "-S", "-B", str(Path(__file__).with_name("read_startup_pair.py")), str(path)]
            run = subprocess.run(argv, capture_output=True, check=True)
            self.assertFalse(json.loads(run.stdout)["difference"]["resolvedByObservationIntervals"])
            self.assertEqual({p.name: p.read_bytes() for p in root.iterdir()}, before)
            wrong = dict(manifest["first"]["csv"], sha256="0" * 64)
            with self.assertRaisesRegex(ValueError, "Evidence file hash"):
                read_pin(wrong, root)
            manifest["first"]["csv"] = wrong
            path.write_text(json.dumps(manifest), encoding="utf-8")
            refused = subprocess.run(argv, capture_output=True)
            self.assertEqual(refused.returncode, 2)
            self.assertIn(b"Evidence file hash", refused.stderr)


if __name__ == "__main__":
    unittest.main()
