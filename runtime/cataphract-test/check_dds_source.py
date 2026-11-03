"""Export committed Cat DDS loader sources and run bounded managed fixtures.

This is an offline boundary test, never a game/Unity/native graphics launch.
The default invocation builds and runs only after an exact Git export. Use
--prepare-only for a source/command manifest without invoking dotnet.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time
import traceback
import xml.etree.ElementTree as ET


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
QUALIFIED = (
    "runtime/troop-dds-20261012/loader/DdsHeader.cs",
    "runtime/troop-dds-20261012/loader/DdsTexture.cs",
    "runtime/troop-dds-20261012/loader/ArtEvidence.cs",
    "runtime/troop-dds-20261012/loader/ArtTimeCapability.cs",
    "runtime/startup-hash-20261012/FastHash.cs",
)
OWN = (
    "runtime/cataphract-test/CataphractTest.csproj",
    "runtime/cataphract-test/info.json",
    "runtime/cataphract-test/src/ArtBank.cs",
    "runtime/cataphract-test/src/CatDdsBank.cs",
    "runtime/cataphract-test/src/Plugin.cs",
    "runtime/cataphract-test/dds-checks/Checks.csproj",
    "runtime/cataphract-test/dds-checks/Program.cs",
    "runtime/cataphract-test/dds-checks/BoundaryStubs.cs",
    "runtime/cataphract-test/check_session.py",
    "runtime/cataphract-test/check_dds_source.py",
)
SOURCE_INVENTORY_SHA = "f7f2654a554d0c5271d03263c65f318e4acccea310132a9d5117d57fcad9bee6"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


def child_environment(out: Path) -> dict[str, str]:
    """Copy caller settings; do not replace PATH or mutate the caller process."""
    env = dict(os.environ)
    env.update(
        DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false",
        DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
        DOTNET_CLI_HOME=str(out / "dotnet-home"),
        DOTNET_CLI_TELEMETRY_OPTOUT="1",
        MSBUILDDISABLENODEREUSE="1",
        TEMP=str(out / "temp"),
        TMP=str(out / "temp"),
    )
    return env


def persistent_environment() -> list[list[object]]:
    import winreg

    values = []
    for label, hive, path in (
        ("user", winreg.HKEY_CURRENT_USER, "Environment"),
        ("machine", winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
    ):
        with winreg.OpenKey(hive, path) as key:
            for name in ("Path", "DOTNET_ADD_GLOBAL_TOOLS_TO_PATH", "DOTNET_GENERATE_ASPNET_CERTIFICATE"):
                try:
                    value, kind = winreg.QueryValueEx(key, name)
                    values.append([label, name, kind, digest(str(value).encode("utf-8"))])
                except FileNotFoundError:
                    values.append([label, name, None, None])
    return values


def git(*arguments: str) -> bytes:
    result = subprocess.run(
        ["git", "-C", str(ROOT), *arguments], capture_output=True, timeout=30, check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if result.returncode:
        raise RuntimeError("Git source export failed: " + result.stderr.decode("utf-8", errors="replace")[-2000:])
    return result.stdout


def export_sources(source_ref: str, out: Path) -> dict[str, str]:
    if not re.fullmatch("[0-9a-f]{40}", source_ref):
        raise ValueError("An exact 40-character lowercase Git commit is required")
    if git("rev-parse", source_ref + "^{commit}").decode("ascii").strip() != source_ref:
        raise ValueError("Source ref does not resolve to that exact commit")
    result = {}
    for relative in (*OWN, *QUALIFIED):
        data = git("show", source_ref + ":" + relative)
        if len(data) > 1024 * 1024:
            raise ValueError("Unexpectedly large source file: " + relative)
        target = out / "source" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        result[relative] = digest(data)
    return result


def verify_export(out: Path, expected: dict[str, str]) -> None:
    for relative, wanted in expected.items():
        if digest((out / "source" / relative).read_bytes()) != wanted:
            raise RuntimeError("Exported source changed: " + relative)


def shipping_contract(source: Path) -> dict[str, object]:
    project = source / "runtime/cataphract-test/CataphractTest.csproj"
    xml = ET.parse(project).getroot()
    info = json.loads((project.parent / "info.json").read_text(encoding="utf-8"))
    if (info.get("Version") != "0.1.1" or info.get("GUID") != "ByzantineCataphractTest"
            or info.get("Name") != "Cataphract first art test"):
        raise ValueError("The shipping package metadata must match the 0.1.1 plugin identity")
    versions = [node.text for node in xml.iter("Version")]
    if versions != ["0.1.1"]:
        raise ValueError("The shipping DDS loader must have explicit assembly version 0.1.1")
    definitions = [node.text or "" for node in xml.iter("DefineConstants")]
    if not any("CAT_DDS" in value.split(";") for value in definitions):
        raise ValueError("The shipping project must enable CAT_DDS explicitly")
    linked = {(project.parent / node.attrib["Include"].replace("\\", "/")).resolve()
              for node in xml.iter("Compile") if "Include" in node.attrib}
    if not all((source / name).resolve() in linked for name in QUALIFIED):
        raise ValueError("The shipping project must compile-link all five qualified sources unchanged")
    fixture = ET.parse(source / "runtime/cataphract-test/dds-checks/Checks.csproj").getroot()
    if not any("CAT_DDS" in (node.text or "").split(";") for node in fixture.iter("DefineConstants")):
        raise ValueError("The actual fixture must enable the same CAT_DDS feature")
    # Entrypoint wiring needs source review and actual activation evidence. Do
    # not substitute string matching against a second copy of its implementation.
    return {"schema": "cat-dds-shipping-source-contract/2",
            "shipping_CAT_DDS": True, "fixture_CAT_DDS": True,
            "qualified_compile_links": list(QUALIFIED),
            "shipping_assembly_version": "0.1.1", "shipping_package_metadata_version": "0.1.1",
            "entrypoint_review": {"method": "manual source review", "automated": False,
                                  "required_before_promotion": True, "native_verified": False},
            "behavior_verification": "Managed fixture results are recorded only after execution; not inferred from C# source text.",
            "native_DDS_activation_and_counters_verified": False,
            "session_checker_source_pinned": True}


def run_logged(command: list[str], out: Path, label: str) -> dict[str, object]:
    started = time.monotonic()
    log = out / (label + ".log")
    with log.open("xb") as stream:
        result = subprocess.run(
            command, cwd=ROOT, env=child_environment(out), stdout=stream, stderr=subprocess.STDOUT,
            timeout=600, check=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    row = {"command": command, "exit_code": result.returncode, "seconds": time.monotonic() - started,
           "log": str(log), "safe_child_dotnet_defaults": True}
    return row


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--source-art", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--dotnet", type=Path, default=Path("C:/Program Files/dotnet/dotnet.exe"))
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    out, art = args.out.resolve(), args.source_art.resolve()
    work = (ROOT / "_work").resolve()
    if out == work or not out.is_relative_to(work) or out.exists():
        raise ValueError("A fresh, owned project _work child directory is required")
    if out == art or out.is_relative_to(art) or art.is_relative_to(out):
        raise ValueError("Source bank and fixture outputs must be separate")
    inventory = art / "sha256.tsv"
    if inventory.stat().st_size > 1024 * 1024 or digest(inventory.read_bytes()) != SOURCE_INVENTORY_SHA:
        raise ValueError("The unchanged accepted first-test source bank is required")
    out.mkdir(parents=True)
    for name in ("dotnet-home", "temp", "empty-feed"):
        (out / name).mkdir()
    report: dict[str, object] = {
        "schema": "cat-first-test-dds-source-checks/1", "complete": False,
        "source_ref": args.source_ref, "source_art": str(art), "source_inventory_sha256": SOURCE_INVENTORY_SHA,
        "actual_game_or_Unity_executed": False, "commands": [], "managed_fixture_executed": False,
        "quality_equivalence_verified": False,
    }
    before = None
    pins = None
    try:
        pins = export_sources(args.source_ref, out)
        report["source_sha256"] = pins
        report["shipping_contract"] = shipping_contract(out / "source")
        project = out / "source/runtime/cataphract-test/dds-checks/Checks.csproj"
        build_work = out / "managed"
        commands = [
            [str(args.dotnet), "build", str(project), "-c", "Release", "--nologo", "-m:1", "-nodeReuse:false",
             "-p:TestWork=" + str(build_work), "-p:RestoreSources=" + str(out / "empty-feed"),
             "-p:NuGetAudit=false", "-p:UseSharedCompilation=false", "-p:ImportDirectoryBuildProps=false",
             "-p:ImportDirectoryBuildTargets=false", "-p:SourceRevisionId=" + args.source_ref,
             "-p:ContinuousIntegrationBuild=true"],
            [str(args.dotnet), str(build_work / "bin/CatDdsChecks.dll"), str(art), str(out / "fixture")],
        ]
        report["planned_commands"] = commands
        if args.prepare_only:
            verify_export(out, pins)
            report["state"] = "PREPARED_SOURCE_ONLY_NOT_BUILT"
            return
        before = persistent_environment()
        report["persistent_environment_before"] = before
        built_digest = None
        for label, command in zip(("build", "fixture"), commands):
            row = run_logged(command, out, label)
            report["commands"].append(row)
            after = persistent_environment()
            report["persistent_environment_after"] = after
            if after != before:
                raise RuntimeError("Persistent environment changed; preserve evidence without restoring an old PATH")
            verify_export(out, pins)
            if row["exit_code"]:
                raise RuntimeError(label + " failed with exit " + str(row["exit_code"]) + "; see " + str(row["log"]))
            assembly = build_work / "bin/CatDdsChecks.dll"
            if not 0 < assembly.stat().st_size <= 64 * 1024 * 1024:
                raise RuntimeError("Managed fixture assembly is missing or exceeds its bound")
            actual_digest = digest(assembly.read_bytes())
            if built_digest is None:
                built_digest = actual_digest
                report["fixture_assembly_sha256"] = built_digest
            elif actual_digest != built_digest:
                raise RuntimeError("Managed fixture assembly changed during execution")
        fixture_report = json.loads((out / "fixture/RESULT.json").read_text(encoding="utf-8"))
        report["managed_fixture_executed"] = True
        report["fixture"] = fixture_report
        if fixture_report.get("complete") is not True:
            raise RuntimeError("Managed fixture did not report complete success")
        if fixture_report.get("assemblySha256") != built_digest:
            raise RuntimeError("Executed fixture assembly digest does not match the built artifact")
        report["complete"] = True
        report["state"] = "OFFLINE_MANAGED_BOUNDARIES_PASSED_NOT_GAME_VERIFIED"
    except BaseException:
        report["error"] = traceback.format_exc()[-65536:]
        raise
    finally:
        closing_failure = None
        if before is not None:
            try:
                after = persistent_environment()
                report["persistent_environment_after"] = after
                report["persistent_environment_unchanged"] = before == after
                if before != after:
                    raise RuntimeError("Persistent environment changed after the final child; preserve evidence without restoring an old PATH")
            except Exception as error:
                closing_failure = error
                report["closing_environment_error"] = traceback.format_exc()[-65536:]
                report["complete"] = False
        if pins is not None:
            try:
                verify_export(out, pins)
                report["exported_sources_preserved"] = True
            except Exception as error:
                closing_failure = closing_failure or error
                report["exported_sources_preserved"] = False
                report["closing_source_error"] = traceback.format_exc()[-65536:]
                report["complete"] = False
        write_json(out / "RESULT.json", report)
        if closing_failure is not None and "error" not in report:
            raise closing_failure


if __name__ == "__main__":
    main()
