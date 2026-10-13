"""Read existing evidence only. Require capabilities, not aggregate PASS counts.

This gate does not start a game or establish a complete gameplay verdict. A
startup success is only startup; release/contact/approach require their own trace.
"""
import argparse
import hashlib
import json
import pathlib
import re


def assess(log, expected_version, plugin_hash, expected_hash, required, plugin_newer_than_log=False):
    # Avoid accepting successes from a preceding appended session.
    starts = list(re.finditer(r"(?m)^\[Message:\s*BepInEx\] BepInEx ", log))
    if starts:
        log = log[starts[-1].start():]
    # Identity is the DLL SHA-256. The BepInEx loader line carries the BepInPlugin version that an
    # install patch sets; IL-patched scoped deltas keep an older "waiting" log literal (2026-10-12:
    # loader 0.1.71, literal 0.1.68), so the literal is only reported, unless the loader line is absent.
    loaded = re.findall(r"Loading \[Byzantine units ([0-9.]+)\]", log)
    literal = re.findall(r"Byzantine units ([0-9.]+) waiting for the Script Extender", log)
    versions = loaded or literal
    identity_ok = bool(versions) and (expected_version is None or all(v == expected_version for v in versions))
    stale_literals = sorted(set(v for v in literal if loaded and v not in loaded))
    bytes_ok = plugin_hash.upper() == expected_hash.upper() and not plugin_newer_than_log
    errors = [line.strip() for line in log.splitlines() if
              "Fire Siphoner stream combat unavailable" in line or
              "Fire Siphoner flame preview unavailable" in line or
              "Fire Siphoner exact-range check failed" in line or
              "Release replacement failed; this shot retains the native attack" in line]
    ready = "Fire Siphoner combat ready: exact-tag grenades suppressed" in log
    replaced = bool(re.search(r"Fire Siphoner: grenade replaced by stream for global \d+", log))
    contacts = re.findall(r"(?m)^.*fire_contact .*\bhp_removed=(\d+)", log)
    approach = bool(re.search(r"fire_approach .*\bnative_plan=[1-9]\d*\b.*\bcommand_preserved=4\b", log))
    capabilities = dict(startup=ready and not errors,
                        release=ready and replaced and not errors,
                        contact=ready and replaced and any(int(n) > 0 for n in contacts) and not errors,
                        approach=ready and approach and not errors)
    failures = []
    if not identity_ok: failures.append("Session version missing or differs from expected release")
    if not bytes_ok: failures.append("Captured plugin bytes differ from expected release"
                                     + (" (plugin replaced after the session log)" if plugin_newer_than_log else ""))
    if errors: failures.append("Terminal/degraded Fire Siphoner runtime reason in session")
    if not capabilities[required]: failures.append("Required capability not observed: " + required)
    return dict(gatePassed=not failures, required=required, capabilities=capabilities,
                sessionVersions=versions, staleLiteralVersions=stale_literals,
                pluginMatches=bytes_ok, pluginNewerThanLog=plugin_newer_than_log, failures=failures,
                runtimeErrors=len(errors),
                visualWithoutCombat=("Fire Siphoner visual armed:" in log and not ready),
                limits="Read-only evidence gate; startup/release/contact/path-request observations do not establish live gameplay acceptance or completed map traversal.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", type=pathlib.Path, required=True)
    parser.add_argument("--plugin", type=pathlib.Path, required=True)
    parser.add_argument("--expected-version", help="optional; the DLL SHA-256 is the identity")
    parser.add_argument("--expected-dll-sha256", required=True)
    parser.add_argument("--require", choices=["startup", "release", "contact", "approach"], default="startup")
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-fA-F0-9]{64}", args.expected_dll_sha256):
        parser.error("Expected DLL SHA-256 must contain exactly 64 hex characters")
    raw = args.log.read_bytes()
    plugin_hash = hashlib.sha256(args.plugin.read_bytes()).hexdigest().upper()
    newer = args.plugin.stat().st_mtime > args.log.stat().st_mtime
    result = assess(raw.decode("utf-8-sig", errors="replace"), args.expected_version,
                    plugin_hash, args.expected_dll_sha256, args.require, newer)
    result.update(schema="fire_session_capability_gate/1",
                  logSha256=hashlib.sha256(raw).hexdigest().upper(), pluginSha256=plugin_hash,
                  expectedVersion=args.expected_version)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if result["gatePassed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
