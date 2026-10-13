"""Strict art-only BZSTAT evidence gate. No game launch or stat/profile verdict."""
import sys
sys.dont_write_bytecode = True
import argparse
import datetime
import hashlib
import json
import math
import re
from pathlib import Path

PREFIX = re.compile(r"^\[(Info|Warning)\s*:\s*([^\]]+)\]\s*(BZSTAT .*)$")
TOKEN = re.compile(r'([A-Za-z_][A-Za-z_0-9]*)=("(?:\\.|[^"\\])*"|[^\s"]+)(?:\s+|$)')
FAULTS = ("unbound", "identity_failures", "tick_unknown", "sink_failures", "recursive_drops",
          "clock_failures", "config_failures", "record_drops", "text_truncations", "detail_failures")
PREINIT_STAGES = frozenset(("metadata", "read", "hash", "frame-parse"))
GUARD_SUFFIX = re.compile(r";guard_faults=([0-9]+);guard_unreported=([0-9]+)$")
INT64_MAX = 9223372036854775807
TIME_CAPABILITY = "existing-constructed-time-provider;initialization-attempt-observed"


def parse(line):
    if "BZSTAT " not in line:
        return None
    prefix = PREFIX.fullmatch(line)
    if not prefix:
        raise ValueError("BZSTAT art evidence is not on Info/Warning ManualLogSource")
    text = prefix[3]
    fields, offset = {}, len("BZSTAT ")
    while offset < len(text):
        match = TOKEN.match(text, offset)
        if not match:
            raise ValueError("malformed evidence token")
        key, value = match[1], match[2]
        if key in fields:
            raise ValueError("duplicate evidence field: " + key)
        fields[key] = json.loads(value) if value.startswith('"') else value
        offset = match.end()
    return prefix[1], prefix[2].strip(), fields


def integer(fields, key):
    value = fields.get(key, "")
    if not re.fullmatch(r"-?[0-9]+", value):
        raise ValueError("invalid integer: " + key)
    return int(value)


def guard_counts(fields):
    # Guard accounting is mandatory even when Summary mode samples every fast
    # operation. The unchanged Core helper emits this caller-owned context last.
    context = fields.get("context", "")
    if not isinstance(context, str) or context.count(";guard_faults=") != 1 or context.count(";guard_unreported=") != 1:
        raise ValueError("exactly one terminal guard accounting suffix required")
    match = GUARD_SUFFIX.search(context)
    if not match or match.end() != len(context):
        raise ValueError("malformed terminal guard accounting suffix")
    values = []
    for key, text in zip(("guard_faults", "guard_unreported"), match.groups()):
        # Bound conversion before int(): arbitrarily long decimal input remains
        # an explicit refusal, including when Python's integer limit is disabled.
        significant = text.lstrip("0") or "0"
        if len(significant) > 19 or (len(significant) == 19 and significant > str(INT64_MAX)):
            raise ValueError("guard accounting Int64 overflow: " + key)
        value = int(significant)
        if value != 0:
            raise ValueError("diagnostic guard counter: " + key)
        values.append(value)
    return tuple(values)


def validate(lines, expected, policy="full"):
    if policy not in ("full", "partial-preinit"):
        raise ValueError("explicit art evidence policy must be full or partial-preinit")
    if expected.get("schema") != "troop_art_log_expected/1":
        raise ValueError("expected identity contract schema")
    providers = expected.get("providers", [])
    if not providers or len({p["plugin"] for p in providers}) != len(providers):
        raise ValueError("unique expected provider identities required")
    registry = {p["plugin"]: p for p in providers}
    streams = {key: [] for key in registry}
    for line in lines:
        # Other owners' registry/profile/movement streams have their own gate.
        # Missing own art events are still caught by terminal accounting below.
        if "event=art-" not in line:
            continue
        parsed = parse(line)
        if parsed is None:
            continue
        level, source, fields = parsed
        plugin = fields.get("plugin")
        if plugin not in registry:
            continue
        want = registry[plugin]
        if fields.get("schema") != "1" or fields.get("kind") not in ("counter", "fault", "summary"):
            raise ValueError("art grammar/schema mismatch")
        for field in ("ver", "sha256", "owner_kind"):
            if fields.get(field) != want[field]:
                raise ValueError("art runtime identity mismatch: " + field)
        if not re.fullmatch("[0-9a-f]{64}", fields["sha256"]) or fields.get("identity_known") != "1":
            raise ValueError("unknown actual DLL identity")
        if source != want["source_name"] or source == "Console":
            raise ValueError("wrong own source channel")
        phase = fields.get("phase")
        if fields.get("subscriber_completion_verified") != "0":
            raise ValueError("subscriber completion must remain explicitly unverified")
        expected_capability = TIME_CAPABILITY if phase == "ready" else "unknown"
        if fields.get("tick_capability") != expected_capability:
            raise ValueError("narrow tick capability/phase mismatch")
        tick_reason = fields.get("tick_context_reason", "")
        if not isinstance(tick_reason, str) or not tick_reason or len(tick_reason) > 128:
            raise ValueError("bounded actual tick reason required")
        if phase == "preinit":
            if policy != "partial-preinit" or fields.get("tick") != "unknown" or level != "Warning":
                raise ValueError("preinit tick requires explicit partial-preinit policy and Warning")
        elif phase == "ready":
            integer(fields, "tick")
        else:
            raise ValueError("unknown art initialization phase")
        utc = fields.get("utc", "")
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{7}Z", utc):
            raise ValueError("missing UTC timestamp")
        datetime.datetime.fromisoformat(utc[:-1] + "+00:00")
        if fields["kind"] == "fault" or fields.get("state") == "faulted":
            raise ValueError("faulted art evidence")
        event = fields.get("event")
        if fields["kind"] != ("counter" if event in ("art-phase", "art-realization") else "summary"):
            raise ValueError("art event/kind mismatch")
        if fields.get("frame_observed") != "0" or fields.get("pixels_observed") != "0":
            raise ValueError("unsupported art frame/pixel claim")
        streams[plugin].append((level, fields))
    observed = {}
    for plugin, entries in streams.items():
        want = registry[plugin]
        if not entries or entries[0][1].get("event") != "art-bootstrap":
            raise ValueError("required art bootstrap missing: " + plugin)
        bootstrap = entries[0][1]
        ready_context = bootstrap.get("phase") == "ready"
        if bootstrap.get("tick_context_ready") != ("1" if ready_context else "0"):
            raise ValueError("bootstrap readiness/phase mismatch")
        if entries[-1][1].get("event") != "art-summary":
            raise ValueError("terminal art summary missing: " + plugin)
        operations, stages, ready = {}, set(), set()
        preinit_records = int(not ready_context)
        preinit_operations, transitions, observed_slow = 0, 0, 0
        allowed_preinit = set(want.get("preinit_stages", []))
        if not allowed_preinit <= PREINIT_STAGES:
            raise ValueError("contract contains an unsupported preinit stage")
        sampled = False
        sample_stops = 0
        for index, (level, fields) in enumerate(entries):
            event = fields.get("event")
            if event in ("art-phase", "art-realization"):
                if fields.get("clock_valid") != "1" or fields.get("frame_observed") != "0" or fields.get("pixels_observed") != "0":
                    raise ValueError("unsupported timing/frame/pixel claim")
                elapsed = float(fields["elapsed_ms"])
                if not math.isfinite(elapsed) or elapsed < 0 or fields.get("slow") != ("1" if elapsed > 100 else "0"):
                    raise ValueError("elapsed or precise slow classification mismatch")
                if elapsed > 100 and level != "Warning":
                    raise ValueError("slow operation not retained as warning")
                if integer(fields, "bytes") < 0 or integer(fields, "payload_bytes") < 0:
                    raise ValueError("invalid byte accounting")
                identity = integer(fields, "operation_id")
                if identity <= 0 or identity in operations:
                    raise ValueError("duplicate/missing operation")
                operations[identity] = integer(fields, "parent_id")
                observed_slow += int(elapsed > 100)
                if fields["phase"] == "preinit":
                    if event != "art-phase" or fields["stage"] not in allowed_preinit or fields["stage"] not in PREINIT_STAGES:
                        raise ValueError("preinit stage cannot claim native upload/realization")
                    preinit_operations += 1
                    preinit_records += 1
                else:
                    if not ready_context:
                        raise ValueError("ready operation precedes a proven ready transition")
                    stages.add(fields["stage"])
                if event == "art-realization":
                    if fields.get("result") != "ready" or fields["stage"] != "realization":
                        raise ValueError("realization is not published ready")
                    ready.add(fields["asset"])
                elif fields.get("result") != "ok":
                    raise ValueError("failed phase")
            elif event == "art-sample-stop":
                if fields["phase"] != "ready" or not ready_context:
                    raise ValueError("preinit records cannot be sampled away")
                sampled = True
                sample_stops += 1
                if fields.get("slow_retained") != "1" or fields.get("faults_retained") != "1" or integer(fields, "sample_limit") != 0:
                    raise ValueError("sample stream lacks retained slow/fault contract")
            elif event == "art-summary":
                guard_counts(fields)
                for field in FAULTS:
                    wanted = preinit_records if field == "tick_unknown" and policy == "partial-preinit" else 0
                    if integer(fields, field) != wanted:
                        raise ValueError("diagnostic fault counter: " + field)
                if fields["phase"] != "ready" or not ready_context:
                    raise ValueError("terminal summary requires proven ready context")
                if integer(fields, "preinit_ticks") != preinit_records or integer(fields, "preinit_operations") != preinit_operations:
                    raise ValueError("preinit accounting mismatch")
                if integer(fields, "identity_reads") != 1 or integer(fields, "pending_bindings") < 0:
                    raise ValueError("runtime identity cache/binding accounting mismatch")
                if integer(fields, "slow") != observed_slow:
                    raise ValueError("slow operation accounting mismatch")
                if integer(fields, "sample_stops") != sample_stops or integer(fields, "suppressed") < 0:
                    raise ValueError("sample operation accounting mismatch")
                if fields.get("state") != ("partial-preinit" if preinit_records else "observed") or fields.get("full_art_tick_coverage") != ("0" if preinit_records else "1"):
                    raise ValueError("partial evidence cannot claim full art tick coverage")
                if integer(fields, "started") != integer(fields, "completed"):
                    raise ValueError("uncompleted operation")
                if integer(fields, "failed") != 0 or integer(fields, "emitted") != index:
                    raise ValueError("failure/emission accounting mismatch")
            elif event == "art-tick-ready":
                if ready_context or fields["phase"] != "ready" or fields.get("tick_context_ready") != "1":
                    raise ValueError("duplicate/unknown tick-ready transition")
                ready_context = True
                transitions += 1
            elif event != "art-bootstrap" or index != 0:
                raise ValueError("unexpected art event")
        end = entries[-1][1]
        if integer(end, "completed") != len(operations) + integer(end, "suppressed"):
            raise ValueError("missing/extra operation records")
        if integer(end, "suppressed") > 0 and not sampled:
            raise ValueError("silent sampling")
        # Summary can omit a fast parent; required stages still need real records.
        if not sampled and any(parent != 0 and parent not in operations for parent in operations.values()):
            raise ValueError("incomplete nested operation identity")
        if not set(want.get("required_stages", [])) <= stages or not set(want.get("realizations", [])) <= ready:
            raise ValueError("required phase/realization missing")
        if bootstrap["phase"] == "preinit" and transitions != 1:
            raise ValueError("partial preinit evidence lacks one later ready transition")
        observed[plugin] = {"lines": len(entries), "operations": len(operations), "realizations": len(ready),
                            "preinit_records": preinit_records, "preinit_operations": preinit_operations}
    return {"providers": observed, "policy": policy,
            "full_art_tick_coverage": not any(p["preinit_records"] for p in observed.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", required=True, type=Path)
    parser.add_argument("--identity", required=True, type=Path)
    parser.add_argument("--policy", choices=("full", "partial-preinit"), default="full",
                        help="Full coverage is strict; partial preinit acceptance must be explicitly selected.")
    args = parser.parse_args()
    try:
        result = validate(args.log.read_text(encoding="utf-8-sig").splitlines(), json.loads(args.identity.read_text(encoding="utf-8")), args.policy)
        print(json.dumps({"schema": "troop_art_log_gate/1", "passed": True,
                          "log_sha256": hashlib.sha256(args.log.read_bytes()).hexdigest(),
                          "identity_sha256": hashlib.sha256(args.identity.read_bytes()).hexdigest(),
                          "observed": result, "full_art_tick_coverage": result["full_art_tick_coverage"],
                          "policy": args.policy, "stat_profile_frame_pixel_acceptance": False}))
    except (ValueError, KeyError, TypeError, OSError) as error:
        print(json.dumps({"schema": "troop_art_log_gate/1", "passed": False, "reason": str(error)}))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
