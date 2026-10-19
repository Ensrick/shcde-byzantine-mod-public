"""Guarded, reversible trial of SE's native reporter setting; never starts the game."""
from pathlib import Path
import argparse
import datetime
import hashlib
import importlib.util
import json
import os
import re
import stat
import subprocess
import sys


def fingerprint(path):
    path = Path(path)
    return bytes_fingerprint(path, path.read_bytes())


def bytes_fingerprint(path, data):
    return {"path": str(path), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


class NativeReporterSetting:
    """Change exactly one Bootstrap value, preserving every other configuration byte."""
    @staticmethod
    def disable(data):
        text = data.decode("utf-8-sig")
        sections = list(re.finditer(r"(?m)^\[([^\r\n]+)\][ \t]*\r?$", text))
        bootstrap = [i for i, item in enumerate(sections) if item.group(1) == "Bootstrap"]
        if len(bootstrap) != 1:
            raise ValueError("Exactly one Bootstrap section required")
        i = bootstrap[0]
        start = sections[i].end()
        end = sections[i + 1].start() if i + 1 < len(sections) else len(text)
        # Count every exact-key assignment before accepting its sole value.
        matches = list(re.finditer(r"(?m)^[ \t]*EnableNativeCrashHandler[ \t]*=[ \t]*([^\r\n]*)\r?$", text[start:end]))
        if len(matches) != 1 or matches[0].group(1).strip(" \t") != "true":
            raise ValueError("Exactly one enabled Bootstrap reporter required")
        match = matches[0]
        offset = start + match.start(1)
        changed = text[:offset] + "false" + text[offset + 4:]
        encoded = changed.encode("utf-8")
        return (b"\xef\xbb\xbf" if data.startswith(b"\xef\xbb\xbf") else b"") + encoded


def game_processes():
    script = "[Console]::Write((ConvertTo-Json -InputObject @(Get-CimInstance Win32_Process -Filter \"Name = 'Stronghold Crusader Definitive Edition.exe'\" -ErrorAction Stop | Select-Object ProcessId,CreationDate) -Compress))"
    result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                            capture_output=True, check=True, timeout=20, creationflags=0x08000000)
    value = json.loads(result.stdout.decode("utf-8-sig"))
    if not isinstance(value, list):
        raise RuntimeError("Process census must be an array")
    return value


def cleanup_error(receipt, phase, error):
    receipt["cleanupErrors"].append({"phase": phase, "error": repr(error)})


def replace_config(config, data, receipt, flag):
    """Account immediately after replace; clean only our same-file, expected-prefix temp."""
    temporary = config.with_name("000shcdese.cfg.byztmp")
    owned = None
    error = None
    temporary_row = {"path": str(temporary), "created": False, "removed": False}
    receipt["temporaryFiles"].append(temporary_row)
    try:
        with temporary.open("xb") as stream:
            info = os.fstat(stream.fileno())
            owned = (info.st_dev, info.st_ino)
            temporary_row["created"] = True
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, config)
        receipt[flag] = True  # No fallible read/journal/serialization before mutation accounting.
    except BaseException as caught:
        error = caught
    finally:
        if owned is not None:
            try:
                info = temporary.lstat()
            except FileNotFoundError:
                temporary_row["removed"] = True
            except BaseException as caught:
                cleanup_error(receipt, "temporary-stat", caught)
            else:
                try:
                    if (not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400
                            or (info.st_dev, info.st_ino) != owned or info.st_size > len(data)
                            or not data.startswith(temporary.read_bytes())):
                        raise RuntimeError("Temporary ownership/content changed; preserve it")
                    temporary.unlink()
                    temporary_row["removed"] = True
                except BaseException as caught:
                    cleanup_error(receipt, "temporary-cleanup", caught)
    if error is not None:
        raise error
    if not temporary_row["removed"]:
        raise RuntimeError("Owned temporary cleanup could not be verified")


def verify_sources(root, recipe):
    for path in [Path(__file__).resolve(), root / "tools/game_install/install_lock.py"]:
        expected = recipe["sourceFiles"][path.relative_to(root).as_posix()]
        if fingerprint(path)["sha256"] != expected:
            raise RuntimeError("Committed export source changed")


def verify_dependencies(recipe):
    for dependency in recipe["installedDependencies"] + [recipe["abiCheck"]]:
        if fingerprint(dependency["path"]) != dependency:
            raise RuntimeError("Installed dependency changed")


def native_abi(recipe, game, evidence, receipt, phase):
    row = {"phase": phase, "exit": None}
    receipt["abi"].append(row)
    try:
        if fingerprint(recipe["abiCheck"]["path"]) != recipe["abiCheck"]:
            raise RuntimeError("ABI executable changed")
        command = [recipe["dotnet"], recipe["abiCheck"]["path"], "--game", str(game), "--native"]
        result = subprocess.run(command, capture_output=True, timeout=120, creationflags=0x08000000)
        row["exit"] = result.returncode
        (evidence / (phase + ".abi.stdout")).write_bytes(result.stdout)
        (evidence / (phase + ".abi.stderr")).write_bytes(result.stderr)
        if result.returncode != 0:
            raise RuntimeError("Native ABI check failed: " + phase)
    except BaseException as error:
        row["error"] = repr(error)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recipe", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--restore-from", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    recipe = json.loads(args.recipe.read_text(encoding="utf-8"))
    root = Path(__file__).resolve().parents[2]
    verify_sources(root, recipe)
    if not re.fullmatch(r"[0-9a-f]{40}", recipe["sourceCommit"]):
        raise ValueError("Exact source commit required")
    game = Path(recipe["game"]).resolve()
    config = game / "BepInEx/config/000shcdese.cfg"
    evidence = args.evidence.resolve()
    if evidence == game or evidence.is_relative_to(game):
        raise ValueError("Evidence must stay outside the game")
    before = config.read_bytes()
    before_pin = bytes_fingerprint(config, before)
    if before_pin["sha256"] != recipe["baselineConfigSha256"]:
        raise RuntimeError("Configuration changed")
    verify_dependencies(recipe)
    if game_processes():
        raise RuntimeError("Close game before changing its settings")
    if args.restore_from:
        original = json.loads(args.restore_from.read_text(encoding="utf-8"))
        after = Path(original["backup"]["path"]).read_bytes()
        if (not original["changed"] or original["after"] != before_pin
                or original["before"] != bytes_fingerprint(config, after)
                or fingerprint(original["backup"]["path"]) != original["backup"]
                or NativeReporterSetting.disable(after) != before):
            raise RuntimeError("Exact original trial receipt/backup required")
    else:
        after = NativeReporterSetting.disable(before)
    after_pin = bytes_fingerprint(config, after)
    if evidence.exists():
        raise RuntimeError("Fresh evidence directory required")
    evidence.mkdir(parents=True)
    (evidence / "candidate.cfg").write_bytes(after)
    if not args.apply:
        print(json.dumps({"planned": True, "applied": False, "bytes": len(after)}))
        return
    spec = importlib.util.spec_from_file_location("byzantine_install_lock", root / "tools/game_install/install_lock.py")
    locks = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(locks)
    receipt = {"schema": "native_reporter_configuration_trial/1", "sourceCommit": recipe["sourceCommit"],
               "before": before_pin, "after": after_pin, "changed": False, "passed": False,
               "gameLaunched": False, "restoring": args.restore_from is not None, "abi": [],
               "cleanupErrors": [], "temporaryFiles": []}
    receipt_path = evidence / "RECEIPT.json"
    def save():
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    token = None
    primary = None
    operation_passed = False
    try:
        token = locks.acquire(game, recipe["session"], "Native reporter configuration trial", minutes=15)
        if token is None:
            raise RuntimeError("Install lock unavailable")
        if game_processes():
            raise RuntimeError("Game started before mutation")
        verify_sources(root, recipe)
        verify_dependencies(recipe)  # Exact identity revalidated under the acquired lock.
        if fingerprint(config) != before_pin:
            raise RuntimeError("Configuration changed under lock")
        backup = evidence / "before.cfg"
        backup.write_bytes(before)
        receipt["backup"] = fingerprint(backup)
        if receipt["backup"] != bytes_fingerprint(backup, before):
            raise RuntimeError("Backup differs")
        save()
        native_abi(recipe, game, evidence, receipt, "before")
        save()
        if game_processes():
            raise RuntimeError("Game started before mutation")
        verify_sources(root, recipe)
        verify_dependencies(recipe)
        if fingerprint(config) != before_pin:
            raise RuntimeError("Configuration changed before mutation")
        locks.journal(game, {"session": recipe["session"], "action": "change-intent",
            "summary": "Native reporter one-setting configuration trial", "receipt": str(receipt_path),
            "before": before_pin, "after": after_pin})
        replace_config(config, after, receipt, "changed")
        if fingerprint(config) != after_pin:
            raise RuntimeError("Post-write configuration differs")
        save()
        locks.journal(game, {"session": recipe["session"], "action": "change",
            "summary": "Native reporter configuration trial bytes written; ABI pending", "receipt": str(receipt_path)})
        native_abi(recipe, game, evidence, receipt, "after")
        save()
        verify_sources(root, recipe)
        verify_dependencies(recipe)  # Final acceptance is still the same exact dependency cohort.
        if fingerprint(config) != after_pin or game_processes():
            raise RuntimeError("Configuration/game state changed before acceptance")
        locks.journal(game, {"session": recipe["session"], "action": "change", "summary":
            "Restored exact pre-trial native reporter configuration" if args.restore_from else
            "Native reporter disabled for startup mitigation trial; managed logging retained; no DLL update",
            "receipt": str(receipt_path), "abicheck": "Native ABI before/after exits 0"})
        operation_passed = True
    except BaseException as error:
        primary = error
        receipt["failure"] = repr(error)
        if receipt["changed"]:
            safe = False
            try:
                if game_processes():
                    receipt["rollbackDeferred"] = "Game started; preserve that session"
                elif fingerprint(config) != after_pin:
                    receipt["rollbackDeferred"] = "Configuration changed after our write; preserve foreign changes"
                else:
                    safe = True
            except BaseException as cleanup:
                receipt["rollbackDeferred"] = "Process/config census unavailable; no rollback write"
                cleanup_error(receipt, "rollback-census", cleanup)
            if safe:
                try:
                    replace_config(config, before, receipt, "rollbackWritten")
                    if fingerprint(config) != before_pin:
                        raise RuntimeError("Rollback configuration readback differs")
                    receipt["rolledBack"] = True
                    locks.journal(game, {"session": recipe["session"], "action": "rollback",
                        "summary": "Native reporter trial failure; exact pre-write configuration restored",
                        "receipt": str(receipt_path)})
                except BaseException as cleanup:
                    cleanup_error(receipt, "rollback-write", cleanup)
                if receipt.get("rollbackWritten"):
                    try:
                        native_abi(recipe, game, evidence, receipt, "rollback")
                    except BaseException as cleanup:
                        cleanup_error(receipt, "rollback-abi", cleanup)
    finally:
        if token is not None:
            try:
                receipt["lockReleased"] = locks.release(game, token)
                if receipt["lockReleased"] is not True:
                    raise RuntimeError("Install lock release refused; foreign lock preserved")
            except BaseException as cleanup:
                receipt["lockReleased"] = False
                cleanup_error(receipt, "lock-release", cleanup)
                if receipt["changed"] and not receipt.get("rolledBack"):
                    receipt["rollbackDeferred"] = "Lock ownership unavailable after release failure; no further write"
        receipt["passed"] = operation_passed and primary is None and not receipt["cleanupErrors"]
        receipt["utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        try:
            save()
        except BaseException as cleanup:
            receipt["passed"] = False
            cleanup_error(receipt, "receipt-final", cleanup)
            try:
                save()  # One bounded attempt to retain the secondary error; never masks primary.
            except BaseException as cleanup:
                cleanup_error(receipt, "receipt-final-retry", cleanup)
    if primary is not None or not receipt["passed"]:
        print(json.dumps({"passed": False, "failure": receipt.get("failure"),
                          "cleanupErrors": receipt["cleanupErrors"], "receipt": str(receipt_path)}), file=sys.stderr)
        if primary is not None:
            raise primary
        raise RuntimeError("Native reporter trial cleanup failed")
    print(json.dumps({"passed": True, "changed": receipt["changed"], "receipt": fingerprint(receipt_path)}))


if __name__ == "__main__":
    main()
