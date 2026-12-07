"""Read closed G0 evidence and report process-start timing and startup memory samples."""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path, PureWindowsPath

TICKS_PER_SECOND = 10_000_000
MAX_INPUT_BYTES = 4 * 1024 * 1024
UTC = re.compile(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d{1,7}))?Z\Z")
CSV_FIELDS = ["utc", "launch_seconds", "pid", "private_bytes", "working_set_bytes",
              "process_peak_working_set_bytes", "observed_phase"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def utc_ticks(value):
    match = UTC.fullmatch(value) if isinstance(value, str) else None
    require(match, "Expected an exact UTC timestamp")
    delta = datetime.fromisoformat(match[1]) - datetime(1970, 1, 1)
    return (delta.days * 86400 + delta.seconds) * TICKS_PER_SECOND + int((match[2] or "0").ljust(7, "0"))


def read_small(path):
    with path.open("rb") as stream:
        raw = stream.read(MAX_INPUT_BYTES + 1)
    require(len(raw) <= MAX_INPUT_BYTES, "Evidence file exceeds 4 MiB")
    return raw


def read_pin(pin, base):
    path = base / pin["path"]
    expected_size = pin["bytes"]
    expected_hash = pin["sha256"]
    require(type(expected_size) is int and 0 <= expected_size <= MAX_INPUT_BYTES and
            re.fullmatch(r"[0-9a-f]{64}", expected_hash), "Invalid evidence pin")
    raw = read_small(path)
    require(len(raw) == expected_size and hashlib.sha256(raw).hexdigest() == expected_hash,
            "Evidence file hash or size does not match")
    return raw.decode("utf-8-sig")


@dataclass(frozen=True)
class Sample:
    utc: int
    private: int
    working_set: int
    process_peak_ws: int
    phase: str


def parse_memory(raw, pid, launch):
    reader = csv.DictReader(io.StringIO(raw, newline=""))
    require(reader.fieldnames == CSV_FIELDS, "Unexpected memory CSV fields")
    result = []
    for row in reader:
        require(None not in row and all(value is not None for value in row.values()), "Incomplete memory row")
        require(row["pid"] == str(pid), "Sample PID drift")
        t = utc_ticks(row["utc"])
        seconds = row["launch_seconds"]
        require(re.fullmatch(r"\d+\.\d{6}", seconds), "Invalid rounded launch seconds")
        require(abs(Decimal(seconds) * TICKS_PER_SECOND - (t - launch)) <= 5,
                "CSV clock disagrees with runner launch intent")
        metrics = [row[k] for k in CSV_FIELDS[3:6]]
        require(all(re.fullmatch(r"\d+", metric) for metric in metrics), "Invalid byte sample")
        private, ws, peak = map(int, metrics)
        require(private > 0 and 0 < ws <= peak, "Invalid memory counters")
        require(not result or (t > result[-1].utc and peak >= result[-1].process_peak_ws),
                "Sample clock or cumulative working-set peak regressed")
        result.append(Sample(t, private, ws, peak, row["observed_phase"]))
    require(result, "No memory samples")
    return result


def analyze(summary, identity, state, raw_csv):
    require(summary["schema"] == "dds_s0_external_measurement/1" and
            summary["collectorRevision"] == "mode-profile-successor-1" and summary["declaredMode"] == "G0",
            "Expected maintained G0 collector output")
    require(all(summary[k] is True for k in ("collectorComplete", "measurementDataComplete", "sourceStable",
                "modeProfileValidated", "seMatchesExpected")) and summary["error"] is None,
            "Collector measurement incomplete")
    require(state["Schema"] == "byz-selftest-runner/1" and state["Phase"] == "done" and
            state["Scenario"] == "S0" and state["GraphicsStartup"] is True and
            state["Verified"] is True and state["LockReleased"] is True and
            all(state[k] == [] for k in ("StepFailures", "HashDiff", "ListDiff")),
            "Runner closure and protected-file verification required")
    raw_verdict = summary["runnerOverall"]
    require(raw_verdict in ("OVERALL PASS", "OVERALL FAIL") and
            summary["runnerPassed"] is (raw_verdict == "OVERALL PASS"), "Raw runner verdict mismatch")
    require(state["GameExitCode"] == 0 and summary["runnerGameExitCode"] == 0 and
            state["MemoryFloor"] is None and summary["runnerMemoryFloor"] is None,
            "Expected natural closure without the memory-floor guard")
    require(state["Run"] == identity["run"] == summary["run"] and state["RunId"] == identity["runId"] ==
            summary["harnessRunEvidence"]["run"] and type(identity["pid"]) is int and
            state["GamePid"] == identity["pid"] > 0,
            "Run and process identity mismatch")
    require(PureWindowsPath(identity["exe"]).name == "Stronghold Crusader Definitive Edition.exe",
            "Unexpected process executable")
    harness = summary["selectedHarness"]["sha256"]
    se = summary["expectedSeSHA256"]
    require(all(re.fullmatch(r"[0-9a-f]{64}", x) for x in (harness, se)) and
            summary["installedSeSHA256"] == se and
            harness == summary["deployedHarnessObserved"]["sha256"] ==
            summary["harnessRunEvidence"]["harnessSHA256"] == state["InstalledPluginSha"] == state["PluginSha"],
            "Runtime and selected harness or Script Extender identity mismatch")
    launch = utc_ticks(state["LaunchAtUtc"])
    start = utc_ticks(identity["processStartUtc"])
    attached = utc_ticks(identity["attachedUtc"])
    exit_ticks = utc_ticks(state["ExitAtUtc"])
    require(launch == utc_ticks(identity["runnerLaunchUtc"]) and launch <= start <= attached < exit_ticks,
            "Process creation, attachment or launch-intent order is invalid")
    menu = [item for item in summary["readinessObservationIntervals"] if item["name"] == "Main menu reached"]
    require(len(menu) == 1, "Expected one menu observation interval")
    lower = utc_ticks(menu[0]["lastAbsentUtc"])
    upper = utc_ticks(menu[0]["firstObservedUtc"])
    require(attached <= lower < upper < exit_ticks, "Menu observation is outside the process window")
    for key, ticks in (("launchToLastAbsentSeconds", lower), ("launchToObservedSeconds", upper)):
        seconds = menu[0][key]
        require(type(seconds) in (int, float, Decimal) and Decimal(str(seconds)).is_finite() and
                Decimal(str(seconds)) * TICKS_PER_SECOND == ticks - launch,
                "Readiness scalar disagrees with raw UTC fields")

    samples = parse_memory(raw_csv, identity["pid"], launch)
    require(samples[0].utc >= attached and samples[-1].utc < exit_ticks and len(samples) == summary["sampleCount"],
            "Samples outside the measured lifetime or sample count discrepancy")
    require(all(row.phase == ("startup" if row.utc < upper else "graphics-after-menu") for row in samples),
            "Collector phase disagrees with menu observation")
    require(max(row.private for row in samples) == summary["sampledPrivatePeakBytes"] and
            max(row.working_set for row in samples) == summary["sampledWorkingSetPeakBytes"] and
            samples[-1].process_peak_ws <= state["PeakWs"], "Retained memory summaries disagree")

    pre = [row for row in samples if row.utc <= lower]
    ambiguous = [row for row in samples if lower < row.utc < upper]
    post = [row for row in samples if row.utc >= upper]
    require(pre and post, "Memory readings do not bracket the menu interval")
    adjacent = min(samples, key=lambda row: abs(row.utc - upper))
    recorded = summary["nearestSampleToFirstMenuObservation"]
    require(utc_ticks(recorded["utc"]) == adjacent.utc and recorded["pid"] == identity["pid"] and
            (recorded["privateBytes"], recorded["workingSetBytes"], recorded["processPeakWorkingSetBytes"]) ==
            (adjacent.private, adjacent.working_set, adjacent.process_peak_ws), "Nearest-menu receipt does not match CSV")

    return {"runId": identity["runId"], "rawRunnerVerdict": raw_verdict, "harnessSha256": harness,
            "scriptExtenderSha256": se, "launchIntentToProcessStartTicks": start - launch,
            "processStartToFirstMemorySampleTicks": samples[0].utc - start,
            "menuPollFromLaunchIntentTicks": [lower - launch, upper - launch],
            "menuPollFromProcessStartTicks": [lower - start, upper - start],
            "pollSpanTicks": upper - lower,
            "sampleCounts": {"beforeLastAbsence": len(pre), "insidePollInterval": len(ambiguous),
                             "atOrAfterFirstObservation": len(post)},
            "largestGapBetweenMemorySamplesTicks": max(right.utc - left.utc for left, right in zip(samples, samples[1:])),
            "beforeLastAbsenceSampledMaxBytes": {"private": max(row.private for row in pre),
                                                 "workingSet": max(row.working_set for row in pre)},
            "cumulativeProcessPeakWsSamplesBracketingMenuBytes": [pre[-1].process_peak_ws, post[0].process_peak_ws],
            "nearestSampleOffsetFromFirstObservationTicks": adjacent.utc - upper,
            "nearestSampleBytes": {"private": adjacent.private, "workingSet": adjacent.working_set},
            "wholeRunPeakBytes": {"gameWorkingSet": state["PeakWs"], "jobCommit": state["Peak"]}}


def read_run(pins, base):
    require(set(pins) == {"summary", "identity", "state", "csv"}, "Expected four evidence roles")
    return analyze(json.loads(read_pin(pins["summary"], base), parse_float=Decimal),
                   json.loads(read_pin(pins["identity"], base)), json.loads(read_pin(pins["state"], base)),
                   read_pin(pins["csv"], base))


def compare(before, after):
    require(before["runId"] != after["runId"], "Comparison requires two runs")
    require(all(before[k] == after[k] for k in ("harnessSha256", "scriptExtenderSha256")),
            "Comparison has different harness or Script Extender versions")
    low, high = before["menuPollFromProcessStartTicks"]
    next_low, next_high = after["menuPollFromProcessStartTicks"]
    return {"firstMinusSecondProcessStartPollRangeTicks": [low - next_high, high - next_low],
            "resolvedByObservationIntervals": high < next_low or next_high < low}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pinned_input_manifest", type=Path)
    args = parser.parse_args()
    path = args.pinned_input_manifest
    try:
        manifest = json.loads(read_small(path).decode("utf-8-sig"))
        if "closure" in manifest:
            read_pin(manifest["closure"], path.parent)
        first, second = [read_run(manifest[key], path.parent) for key in ("first", "second")]
        verdict = compare(first, second)
    except (KeyError, TypeError, ValueError, OSError) as error:
        print(f"Startup evidence refused: {error}", file=sys.stderr)
        return 2

    print(json.dumps({"schema": "byz-g0-bounded-startup-readback/1", "clockUnits": "100ns",
                      "first": first, "second": second, "difference": verdict,
                      "limits": ["Menu polling observes the logged readiness row.",
                                 "Private and WS maxima cover collected samples through last absence. Sampling may miss spikes.",
                                 "Cumulative WS values belong to the two bracketing sample times.",
                                 "Causal conclusions require matched work and repeated observations."]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
