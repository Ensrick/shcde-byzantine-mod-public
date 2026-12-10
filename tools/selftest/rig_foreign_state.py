"""Does the test rig hold another session's temporary state? (run_all_suites.ps1 L3 preflight)

Why: on 2026-12-10 the scorecard's L3 runs (S1, T1, H1) ran on a CrusaderDETweaker 2.12.2 TEST build that another
session had installed into D:\\SHCDE-rig\\game by receipt. Its install lock was already released and no runner held
the runner lock, so every lock check passed (WORK_LOG SCORECARD-RIG-20261210 correction row).

Two independent signals, either one blocks:

1. Install journal (<game>\\BepInEx\\byzantine-install-journal.jsonl). An install is an entry
   {"action": "change", "summary": "installed BepInEx/plugins/<Plugin>/...", "receipt": <receipt>} as
   install_abi_migration.py writes it; it is undone by a later {"action": "rollback", "summary": "restored receipt
   <receipt>"}. An install still open (never rolled back) that is newer than the rig's last profile composition
   (<rig>\\state\\active-profile.json "composedAt", the declared baseline) is foreign state. Open installs older than
   the composition are part of the baseline. The self-test runner's own harness entries (session "byz-selftest ...")
   are excluded: the runner restores them itself and its runner lock covers them.
2. WORK_LOG.md. A line "CLAIM <ID>" (any case) that names the rig (SHCDE-rig) and is still open: not struck through
   (~~) and no other line names <ID> together with DONE, RESULT, RELEASED, CLOSED, "closes the claim", WITHDRAWN,
   ABANDONED or CANCELLED. Your own claim (--own-claim) is excluded. Claims dated more than --claim-max-age-days before
   today are reported as stale and do not block (some old rig claims were never closed).

CLI: py -3 -I rig_foreign_state.py --game D:\\SHCDE-rig\\game --worklog <WORK_LOG.md> [--own-claim TEXT]
Prints one JSON object; exit 0 clear, 1 foreign state found, 2 cannot decide (journal or profile missing/unreadable).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys

CLAIM_RE = re.compile(r"\bCLAIMS?\s+([A-Za-z0-9][A-Za-z0-9._-]*[A-Za-z0-9])", re.I)
CLOSE_RE = re.compile(r"\b(DONE|RESULT|RELEASED?|CLOSED?|closes the claim|WITHDRAWN|ABANDONED|CANCELL?ED)\b", re.I)
RIG_RE = re.compile(r"SHCDE-rig", re.I)
DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")
PLUGIN_RE = re.compile(r"BepInEx[/\\]plugins[/\\]([^/\\\s,]+)[/\\]")
RESTORED_RE = re.compile(r"^restored receipt\s+(.+?)\s*$", re.I)


def parse_time(text: str) -> dt.datetime:
    """ISO 8601 with an offset; .NET writes 7 fractional digits, Python takes at most 6."""
    t = text.strip()
    m = re.match(r"^(.*?\.\d{6})\d+(.*)$", t)
    if m:
        t = m.group(1) + m.group(2)
    if t.endswith("Z"):
        t = t[:-1] + "+00:00"
    value = dt.datetime.fromisoformat(t)
    if value.tzinfo is None:
        value = value.astimezone()
    return value


def norm_receipt(path: str) -> str:
    return os.path.normcase(path.strip().replace("/", "\\")).rstrip("\\")


def read_journal(path: str) -> tuple[list[dict], int]:
    rows, malformed = [], 0
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except ValueError:
                malformed += 1
                continue
            if isinstance(row, dict):
                rows.append(row)
            else:
                malformed += 1
    return rows, malformed


def open_installs(rows: list[dict], baseline_at: dt.datetime) -> list[dict]:
    """Installs newer than the baseline that no later rollback undid, oldest first."""
    installs: list[dict] = []
    for row in rows:
        action = row.get("action")
        summary = str(row.get("summary") or "")
        session = str(row.get("session") or "")
        if action == "change" and summary.lower().startswith("installed ") and row.get("receipt"):
            if session.startswith("byz-selftest"):
                continue
            plugins = sorted(set(PLUGIN_RE.findall(summary)))
            if not plugins:
                continue
            try:
                at = parse_time(str(row.get("at")))
            except (TypeError, ValueError):
                continue
            installs.append({"at": row.get("at"), "when": at, "session": session, "receipt": str(row["receipt"]),
                             "key": norm_receipt(str(row["receipt"])), "plugins": plugins, "open": True})
        elif action == "rollback":
            m = RESTORED_RE.match(summary)
            if not m:
                continue
            key = norm_receipt(m.group(1))
            for item in installs:
                if item["key"] == key:
                    item["open"] = False
    return [
        {"at": i["at"], "session": i["session"], "receipt": i["receipt"], "plugins": i["plugins"]}
        for i in installs if i["open"] and i["when"] > baseline_at
    ]


def own_ids(own_claim: str) -> set[str]:
    ids = {m.group(1).upper() for m in CLAIM_RE.finditer(own_claim or "")}
    if not ids and own_claim:
        ids = {w.upper() for w in re.findall(r"[A-Za-z0-9][A-Za-z0-9._-]*-\d{6,8}\b", own_claim)}
    return ids


def open_rig_claims(lines: list[str], own: set[str], today: dt.date, max_age_days: int) -> tuple[list[dict], list[dict]]:
    """(blocking, stale) open claims on the rig that are not ours."""
    claims: dict[str, list[int]] = {}
    for index, line in enumerate(lines):
        for m in CLAIM_RE.finditer(line):
            cid = m.group(1)
            if re.search(r"\d", cid):
                claims.setdefault(cid.upper(), []).append(index)
    blocking, stale = [], []
    for cid, where in claims.items():
        if cid in own:
            continue
        rig_lines = [i for i in where if RIG_RE.search(lines[i])]
        if not rig_lines:
            continue
        struck = any(lines[i].lstrip().startswith("~~") or f"~~{cid}" in lines[i].upper() for i in where)
        if struck:
            continue
        cid_re = re.compile(r"(?<![A-Za-z0-9._-])" + re.escape(cid) + r"(?![A-Za-z0-9._-])", re.I)
        closed = False
        for index, line in enumerate(lines):
            if index in where:
                continue
            for m in cid_re.finditer(line):
                # the closing word next to the ID ("<ID> RESULT", "result <ID>", "DONE <ID>"), or "closes the claim"
                window = line[max(0, m.start() - 30):m.end() + 30]
                if CLOSE_RE.search(window) or re.search(r"closes the claim", line, re.I):
                    closed = True
                    break
            if closed:
                break
        if closed:
            continue
        first = rig_lines[0]
        dm = DATE_RE.search(lines[first][:40])
        claimed = None
        if dm:
            try:
                claimed = dt.date.fromisoformat(dm.group(1))
            except ValueError:
                claimed = None
        item = {"id": cid, "line": first + 1, "date": dm.group(1) if dm else None, "text": lines[first].strip()[:200]}
        if claimed is not None and (today - claimed).days > max_age_days:
            stale.append(item)
        else:
            blocking.append(item)
    return blocking, stale


def check(game: str, worklog: str, own_claim: str = "", today: dt.date | None = None, max_age_days: int = 1,
          profile: str | None = None) -> dict:
    today = today or dt.date.today()
    result: dict = {"schema": "rig-foreign-state/1", "game": game, "foreignInstalls": [], "openClaims": [],
                    "staleClaims": [], "errors": [], "notes": []}
    journal = os.path.join(game, "BepInEx", "byzantine-install-journal.jsonl")
    profile = profile or os.path.join(os.path.dirname(os.path.abspath(game)), "state", "active-profile.json")
    baseline = None
    try:
        with open(profile, encoding="utf-8-sig") as handle:
            data = json.load(handle)
        baseline = parse_time(str(data["composedAt"]))
        result["baseline"] = {"profile": data.get("profile"), "composedAt": data.get("composedAt"), "file": profile}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        result["errors"].append(f"rig baseline unknown: {profile}: {exc.__class__.__name__}: {exc}")
    if os.path.isfile(journal):
        rows, malformed = read_journal(journal)
        if malformed:
            result["notes"].append(f"{malformed} unreadable journal line(s) skipped in {journal}")
        if baseline is not None:
            result["foreignInstalls"] = open_installs(rows, baseline)
    else:
        result["errors"].append(f"install journal missing: {journal}")
    try:
        with open(worklog, encoding="utf-8", errors="replace") as handle:
            lines = handle.read().splitlines()
        result["openClaims"], result["staleClaims"] = open_rig_claims(lines, own_ids(own_claim), today, max_age_days)
    except OSError as exc:
        result["errors"].append(f"WORK_LOG unreadable: {worklog}: {exc}")
    reasons = []
    for item in result["foreignInstalls"]:
        reasons.append(f"open install {', '.join(item['plugins'])} by '{item['session']}' at {item['at']} after the rig "
                       f"baseline (receipt {item['receipt']}, not rolled back)")
    for item in result["openClaims"]:
        reasons.append(f"open rig claim {item['id']} (WORK_LOG line {item['line']}, {item['date']})")
    result["reasons"] = reasons
    result["verdict"] = "ERROR" if result["errors"] else ("FOREIGN" if reasons else "CLEAR")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--game", required=True)
    parser.add_argument("--worklog", required=True)
    parser.add_argument("--own-claim", default="")
    parser.add_argument("--profile", default=None)
    parser.add_argument("--today", default=None, help="YYYY-MM-DD (tests)")
    parser.add_argument("--claim-max-age-days", type=int, default=1)
    args = parser.parse_args(argv)
    today = dt.date.fromisoformat(args.today) if args.today else None
    result = check(args.game, args.worklog, args.own_claim, today, args.claim_max_age_days, args.profile)
    sys.stdout.write(json.dumps(result, indent=2, default=str) + "\n")
    return {"CLEAR": 0, "FOREIGN": 1}.get(result["verdict"], 2)


if __name__ == "__main__":
    sys.exit(main())
