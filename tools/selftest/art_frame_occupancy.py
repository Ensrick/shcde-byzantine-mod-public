"""Join frozen art scopes to captured driver intervals; synchronous wall time only.

Usage: python -I -B tools/selftest/art_frame_occupancy.py RUN --out NEW.json
No game access. No CPU/GPU, idle-time, complete-art-coverage or sole-cause verdict.
"""
from __future__ import annotations
import argparse
from bisect import bisect_right
from dataclasses import dataclass
from datetime import datetime
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
DOMAIN = "stopwatch-gettimestamp"
MAX_I64 = (1 << 63) - 1
LIMITS = {"run-state.json": 1 << 20, "runner.log": 2 << 20,
          "LogOutput.log": 16 << 20, "result.jsonl": 8 << 20}
PARSER = Path(__file__).resolve().parents[2] / "runtime/troop-dds-20261012/loader/tests/art_log_gate.py"
spec = importlib.util.spec_from_file_location("occupancy_art_grammar", PARSER)
grammar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grammar)


class EvidenceError(ValueError):
    """Unusable provenance or malformed frozen input; never invent a join."""


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise EvidenceError("duplicate JSON field: " + key)
        result[key] = value
    return result


class EvidenceObject(dict):
    """Retain duplicate names so unrelated startup metadata cannot hide routing."""
    def __init__(self, pairs):
        super().__init__(pairs)
        seen, duplicates = set(), set()
        for key, _ in pairs:
            if key in seen:
                duplicates.add(key)
            seen.add(key)
        self.duplicate_names = duplicates


def number(value, name, minimum=0):
    if isinstance(value, str) and re.fullmatch(r"-?[0-9]{1,19}", value):
        value = int(value)
    if type(value) is not int or not minimum <= value <= MAX_I64:
        raise EvidenceError("invalid Int64 " + name)
    return value


@dataclass(frozen=True, slots=True)
class Span:
    start: int
    end: int


@dataclass(frozen=True, slots=True)
class Scope:
    identity: tuple[str, str, int]
    span: Span
    frequency: int
    thread: int
    line: int


@dataclass(frozen=True, slots=True)
class Frame:
    frame: int
    interval: int
    window: int
    span: Span
    frequency: int
    thread: int
    line: int


class FrozenFiles:
    """Bounded snapshots plus end hashes; no claim of external signature authority."""
    def __init__(self, root):
        self.root, self.text, self.pins = Path(root), {}, {}
        for name, limit in LIMITS.items():
            path = self.root / name
            try:
                with path.open("rb") as stream:
                    before = stream.fileno()
                    import os
                    first = os.fstat(before)
                    data = stream.read(limit + 1)
                    last = os.fstat(before)
                current = path.stat()
            except OSError as error:
                raise EvidenceError("missing/unreadable captured input " + name) from error
            signature = lambda s: (s.st_ino, s.st_size, s.st_mtime_ns)
            if len(data) > limit or signature(first) != signature(last) or signature(last) != signature(current):
                raise EvidenceError("oversized or changing captured input " + name)
            try:
                self.text[name] = data.decode("utf-8-sig", errors="strict")
            except UnicodeError as error:
                raise EvidenceError("invalid UTF-8 in " + name) from error
            self.pins[name] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        if not self.text["result.jsonl"].endswith("\n"):
            raise EvidenceError("incomplete terminal JSONL record")

    def verify(self):
        for name, expected in self.pins.items():
            path = self.root / name
            if path.stat().st_size != expected["bytes"]:
                raise EvidenceError("input changed during analysis: " + name)
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(65536), b""):
                    digest.update(block)
            if digest.hexdigest() != expected["sha256"]:
                raise EvidenceError("input changed during analysis: " + name)


def merged(spans):
    """Union, including adjacent ranges; parent/child durations are never added."""
    result = []
    for span in sorted(spans, key=lambda s: (s.start, s.end)):
        if result and span.start <= result[-1].end:
            result[-1] = Span(result[-1].start, max(span.end, result[-1].end))
        else:
            result.append(span)
    return result


def clipped_union(frame, spans, ends):
    result = []
    at = bisect_right(ends, frame.start)
    while at < len(spans) and spans[at].start < frame.end:
        span = Span(max(frame.start, spans[at].start), min(frame.end, spans[at].end))
        if span.end > span.start:
            result.append(span)
        at += 1
    return result


class Analyzer:
    def __init__(self, files):
        self.files, self.flags, self.raw_errors = files, [], []
        self.unconsumed_duplicates, self.provenance_binding = [], None
        self.json_lines = self.files.text["result.jsonl"].splitlines()

    def flag(self, source, line, reason):
        if len(self.flags) >= 1000:
            raise EvidenceError("diagnostic flag cap exceeded")
        self.flags.append({"source": source, "line": line, "reason": reason})

    def evidence_rows(self):
        rows = []
        for line, text in enumerate(self.json_lines, 1):
            if len(text) > 65536:
                raise EvidenceError("oversized JSONL record")
            try:
                row = json.loads(text, object_pairs_hook=EvidenceObject)
            except (ValueError, TypeError) as error:
                raise EvidenceError("invalid result.jsonl line " + str(line)) from error
            if not isinstance(row, dict):
                raise EvidenceError("JSONL row is not an object")
            consumed = row.get("type") in ("run", "end", "check") or (row.get("type") == "bzstat" and row.get("topic") == "frame")
            if row.duplicate_names and (consumed or row.duplicate_names & {"schema", "run", "type", "topic"}):
                raise EvidenceError("duplicate consumed/routing JSON field at line " + str(line))
            if row.duplicate_names:
                if len(self.unconsumed_duplicates) >= 1000:
                    raise EvidenceError("unconsumed duplicate metadata cap exceeded")
                self.unconsumed_duplicates.append({"line": line, "keys": sorted(row.duplicate_names)})
            rows.append((line, row))
            if len(rows) > 100000:
                raise EvidenceError("JSONL record cap exceeded")
        return rows

    def provenance(self, rows):
        state = json.loads(self.files.text["run-state.json"], object_pairs_hook=unique_object)
        if not isinstance(state, dict):
            raise EvidenceError("runner state is not an object")
        if state.get("Schema") != "byz-selftest-runner/1" or state.get("Phase") != "done" or state.get("Launched") is not True:
            raise EvidenceError("closed launched runner state required")
        run = state.get("RunId", "")
        if not isinstance(run, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", run):
            raise EvidenceError("missing captured run identity")
        pid = number(state.get("GamePid"), "GamePid", 1)
        try:
            launch = datetime.fromisoformat(state["LaunchAtUtc"].replace("Z", "+00:00"))
            exit_at = datetime.fromisoformat(state["ExitAtUtc"].replace("Z", "+00:00"))
            if launch.tzinfo is None or exit_at.tzinfo is None or exit_at < launch:
                raise ValueError("invalid lifetime")
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            raise EvidenceError("missing captured process lifetime") from error
        launch_pattern = re.compile(r"\[[^\r\n]+\] Game PID ([0-9]+) on private desktop [^;\r\n]+; arguments: ([^\r\n]+)")
        launch_lines = [match.groups() for line in self.files.text["runner.log"].splitlines()
                        if (match := launch_pattern.fullmatch(line))]
        if len(launch_lines) != 1 or int(launch_lines[0][0]) != pid or launch_lines[0][1] != state.get("LaunchArguments"):
            raise EvidenceError("runner process/argument binding mismatch")
        if re.findall(r"(?:^|\s)-byz-run ([A-Za-z0-9_-]+)(?=\s|$)", launch_lines[0][1]) != [run]:
            raise EvidenceError("runner run argument mismatch")
        headers = re.findall(r"^\[Info\s*:[^\]\r\n]+\]\s*\[ByzSelfTest\] RUN ([A-Za-z0-9_-]+) scenario ([A-Z][0-9])\b", self.files.text["LogOutput.log"], re.MULTILINE)
        if headers != [(run, state.get("Scenario"))]:
            raise EvidenceError("captured LogOutput run header missing or mixed")
        run_rows = [r for _, r in rows if r.get("type") == "run"]
        ends = [r for _, r in rows if r.get("type") == "end"]
        if len(run_rows) != 1 or len(ends) != 1 or rows[-1][1] is not ends[0]:
            raise EvidenceError("one captured run and terminal result required")
        if run_rows[0].get("scenario") != state.get("Scenario") or run_rows[0].get("run_dir") != state.get("Run"):
            raise EvidenceError("run directory/scenario binding mismatch")
        if any(r.get("schema") != "byz-selftest/1" or r.get("run") != run for _, r in rows):
            raise EvidenceError("result evidence contains missing or foreign run identity")
        return {"run": run, "game_pid": pid, "launch_utc": state["LaunchAtUtc"],
                "exit_utc": state["ExitAtUtc"], "raw_game_exit": state.get("GameExitCode"),
                "raw_driver_status": ends[0].get("status"),
                "binding": "closed runner state + exact runner PID/argv + captured log/run rows; not independent process attestation"}

    def bounds(self, fields, start, end, frequency, start_thread, end_thread, valid, elapsed):
        if fields.get("clock_domain") != DOMAIN:
            raise EvidenceError("custom/missing clock domain")
        if fields.get(valid) not in (True, "1") or type(fields.get(valid)) is int:
            raise EvidenceError("invalid/incomplete clock interval")
        lo, hi = number(fields.get(start), start, 1), number(fields.get(end), end, 1)
        rate = number(fields.get(frequency), frequency, 1)
        thread = number(fields.get(start_thread), start_thread, 1)
        if thread != number(fields.get(end_thread), end_thread, 1) or hi < lo:
            raise EvidenceError("cross-thread or backward interval")
        duration = float(fields.get(elapsed, "nan"))
        if not math.isfinite(duration) or not math.isclose(duration, (hi - lo) * 1000.0 / rate, rel_tol=1e-12, abs_tol=1e-9):
            raise EvidenceError("elapsed/raw endpoint mismatch")
        return Span(lo, hi), rate, thread

    def analyze(self):
        rows = self.evidence_rows()
        provenance = self.provenance(rows)
        self.provenance_binding = provenance
        frames, scopes, duplicate_frames, duplicate_scopes = {}, {}, set(), set()
        for line, row in rows:
            if row.get("type") == "check" and row.get("status") == "FAIL":
                self.raw_errors.append({"source": "result.jsonl", "line": line, "record": row,
                                        "text": self.json_lines[line - 1]})
            if row.get("type") != "bzstat" or row.get("topic") != "frame":
                continue
            try:
                if row.get("kind") != "counter":
                    raise EvidenceError("unexpected frame record kind")
                identity = number(row.get("frame"), "frame", 2)
                interval = number(row.get("driver_interval"), "driver_interval", 1)
                if interval != identity - 1:
                    raise EvidenceError("frame is not the preceding driver interval")
                span, rate, thread = self.bounds(row, "interval_start_timestamp", "interval_end_timestamp", "clock_frequency", "interval_start_thread_id", "interval_end_thread_id", "interval_clock_valid", "sw_ms")
                if span.start == span.end:
                    raise EvidenceError("empty driver interval")
                if identity in frames:
                    duplicate_frames.add(identity)
                    raise EvidenceError("duplicate driver frame ID")
                frames[identity] = Frame(identity, interval, number(row.get("window"), "window", -1), span, rate, thread, line)
            except (ValueError, TypeError) as error:
                self.flag("result.jsonl", line, str(error))
        for line, text in enumerate(self.files.text["LogOutput.log"].splitlines(), 1):
            if len(text) > 65536:
                raise EvidenceError("oversized captured log line")
            if re.match(r"^\[(?:Error|Fatal)\s*:", text):
                self.raw_errors.append({"source": "LogOutput.log", "line": line, "text": text})
            if not re.search(r"\bevent=art-(?:phase|realization|summary|sample-stop)(?:\s|$)", text):
                continue
            try:
                _, _, fields = grammar.parse(text)
                if fields.get("schema") != "1" or fields.get("kind") not in ("counter", "fault", "summary"):
                    raise EvidenceError("unexpected art schema/kind")
                if fields.get("event") in ("art-summary", "art-sample-stop"):
                    if fields.get("event") == "art-sample-stop" or any(number(fields.get(k, "0"), k) for k in ("record_drops", "clock_failures", "sink_failures", "recursive_drops", "text_truncations")):
                        self.flag("LogOutput.log", line, "art diagnostics sampled, dropped or faulted; occupancy is partial")
                    continue
                plugin, digest = fields.get("plugin"), fields.get("sha256", "")
                if not plugin or not re.fullmatch(r"[0-9a-f]{64}", digest) or fields.get("identity_known") != "1":
                    raise EvidenceError("missing art owner identity")
                identity = plugin, digest, number(fields.get("operation_id"), "operation_id", 1)
                span, rate, thread = self.bounds(fields, "start_timestamp", "end_timestamp", "clock_frequency", "start_thread_id", "end_thread_id", "clock_valid", "elapsed_ms")
                if identity in scopes:
                    duplicate_scopes.add(identity)
                    raise EvidenceError("duplicate owner-local operation ID")
                scopes[identity] = Scope(identity, span, rate, thread, line)
                if fields.get("kind") == "fault" or fields.get("result") == "failed":
                    self.raw_errors.append({"source": "LogOutput.log", "line": line, "text": text})
            except (ValueError, TypeError) as error:
                self.flag("LogOutput.log", line, str(error))
        frames = [f for key, f in frames.items() if key not in duplicate_frames]
        scopes = [s for key, s in scopes.items() if key not in duplicate_scopes]
        if len(frames) > 20000 or len(scopes) > 40000 or len(self.raw_errors) > 1000:
            raise EvidenceError("bounded observation count exceeded")
        # Captured long-frame intervals may have gaps, but cannot overlap or reverse.
        ordered = sorted(frames, key=lambda f: f.frame)
        bad = set()
        for a, b in zip(ordered, ordered[1:]):
            if b.span.start < a.span.end:
                bad.update((a.frame, b.frame))
                self.flag("result.jsonl", b.line, "overlapping/reversed driver intervals")
        frames = [f for f in frames if f.frame not in bad]
        keys = {(f.thread, f.frequency) for f in frames}
        groups = {}
        for scope in scopes:
            key = scope.thread, scope.frequency
            if key not in keys:
                self.flag("LogOutput.log", scope.line, "scope has no same-thread/equal-frequency captured frame domain")
            else:
                groups.setdefault(key, []).append(scope.span)
        unions = {key: merged(value) for key, value in groups.items()}
        ends = {key: [s.end for s in spans] for key, spans in unions.items()}
        observations = []
        for frame in sorted(frames, key=lambda f: f.frame):
            key = frame.thread, frame.frequency
            spans = clipped_union(frame.span, unions.get(key, []), ends.get(key, []))
            ticks = sum(s.end - s.start for s in spans)
            total = frame.span.end - frame.span.start
            observations.append({"frame": frame.frame, "driver_interval": frame.interval, "window": frame.window,
                "thread": frame.thread, "frequency": frame.frequency, "start": frame.span.start, "end": frame.span.end,
                "interval_ms": total * 1000.0 / frame.frequency,
                "observed_art_union_ticks": ticks, "unattributed_ticks": total - ticks,
                "observed_art_union_ms": ticks * 1000.0 / frame.frequency,
                "unattributed_ms": (total - ticks) * 1000.0 / frame.frequency,
                "occupancy_fraction": ticks / total, "clipped_union": [[s.start, s.end] for s in spans]})
        if not observations:
            self.flag("result.jsonl", 0, "no qualifying raw driver intervals")
        self.files.verify()
        return {"schema": "byz-art-frame-occupancy/1", "analysis_complete": not self.flags,
            "provenance": provenance, "inputs": self.files.pins,
            "valid_scope_count": len(scopes), "qualified_scope_count": sum(len(s) for s in groups.values()),
            "frames": observations, "flags": self.flags, "raw_errors": self.raw_errors,
            "unconsumed_duplicate_fields": self.unconsumed_duplicates,
            "limits": ["Only observed synchronous art-scope wall-time union on the same captured process/thread/clock.",
                       "Unattributed time is not CPU idle time, GPU time, or proof of another cause.",
                       "Nested/overlapping scopes are unioned; owner-local IDs are never globally conflated.",
                       "This reader preserves raw driver/plugin failures and does not replace the art/runtime QA gates."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    files = analyzer = None
    try:
        files = FrozenFiles(args.run)
        analyzer = Analyzer(files)
        report = analyzer.analyze()
        code = 0 if report["analysis_complete"] else 1
    except (EvidenceError, OSError, ValueError) as error:
        report, code = {"schema": "byz-art-frame-occupancy/1", "analysis_complete": False,
                        "error": str(error), "frames": []}, 2
        if files is not None:
            report["inputs"] = files.pins
            try:
                files.verify()
                report["input_bookends_exact"] = True
            except OSError as changed:
                report["input_bookends_exact"] = False
                report["bookend_error"] = str(changed)
            except EvidenceError as changed:
                report["input_bookends_exact"] = False
                report["bookend_error"] = str(changed)
        if analyzer is not None:
            report.update(provenance=analyzer.provenance_binding, flags=analyzer.flags,
                          raw_errors=analyzer.raw_errors, unconsumed_duplicate_fields=analyzer.unconsumed_duplicates)
    with args.out.open("x", encoding="utf-8", newline="\n") as output:
        json.dump(report, output, indent=2, allow_nan=False)
        output.write("\n")
    print(json.dumps({"analysis_complete": report["analysis_complete"], "frames": len(report["frames"]), "exit": code}))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
