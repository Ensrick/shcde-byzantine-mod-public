"""Build the isolated x64 shadow raster DLL; never install or load it.

All compiler settings belong to a copied child environment. Output must be an
empty or previously owned directory beneath this repository's ignored _work.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import winreg

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OWNER = HERE.relative_to(ROOT).as_posix()
ARTIFACTS = {"BUILD.json", "build.log", "shadow_batch.dll", "shadow_batch.obj",
             "shadow_batch.lib", "shadow_batch.exp", "shadow_batch.pdb"}


def _hashes():
    return {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
            for name in ("batch.c", "pillow_polygon.inc", "LICENSE.Pillow", "build.py")}


def _registry_paths():
    result = {}
    for name, hive, key in (
            ("user", winreg.HKEY_CURRENT_USER, r"Environment"),
            ("machine", winreg.HKEY_LOCAL_MACHINE,
             r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")):
        with winreg.OpenKey(hive, key, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as handle:
            try:
                value, kind = winreg.QueryValueEx(handle, "Path")
            except FileNotFoundError:
                value, kind = None, None
            result[name] = {"value": value, "registry_type": kind}
    return result


def _toolchain():
    def version(path):
        return tuple(int(part) for part in path.name.split("."))

    program_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    candidates = list((program_files / "Microsoft Visual Studio").glob(
        "*/*/VC/Tools/MSVC/*/bin/Hostx64/x64/cl.exe"))
    candidates = [path for path in candidates if (path.parents[3] / "include/vcruntime.h").is_file()
                  and (path.parents[3] / "lib/x64/msvcrt.lib").is_file()]
    if not candidates:
        raise RuntimeError("An installed x64 MSVC compiler and CRT are required")
    compiler = max(candidates, key=lambda path: version(path.parents[3]))
    msvc = compiler.parents[3]
    kits = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Windows Kits/10"
    versions = [path for path in (kits / "Include").glob("10.*")
                if all((path / name).is_file() for name in
                       ("ucrt/stdio.h", "shared/sdkddkver.h", "um/Windows.h"))
                and all((kits / "Lib" / path.name / name).is_file()
                        for name in ("ucrt/x64/ucrt.lib", "um/x64/kernel32.lib"))]
    if not versions:
        raise RuntimeError("An installed Windows 10 SDK with x64 libraries is required")
    sdk = max(versions, key=version).name
    return compiler, msvc, kits, sdk


def build(out: Path) -> dict:
    """Compile adjacent sources and return the persisted BUILD.json receipt."""
    out = Path(out).resolve()
    work = (ROOT / "_work").resolve()
    if out == work or not out.is_relative_to(work):
        raise ValueError("--out must name a dedicated directory beneath repo/_work")
    existing = list(out.iterdir()) if out.exists() else []
    if existing:
        marker = out / "BUILD.json"
        if not marker.is_file() or json.loads(marker.read_text("utf-8")).get("owner") != OWNER:
            raise ValueError("Output must be empty or owned by this builder")
        if any(path.name not in ARTIFACTS or not path.is_file() or path.is_symlink()
               or path.resolve().parent != out for path in existing):
            raise ValueError("Output contains unrecognized files or redirected paths")
    sources = _hashes()
    compiler, msvc, kits, sdk = _toolchain()
    parent_environment = dict(os.environ)
    before = _registry_paths()
    out.mkdir(parents=True, exist_ok=True)
    reserve = 100 if out.drive.casefold() == "c:" else 20
    if shutil.disk_usage(out).free < reserve * 1024**3 + 32 * 1024**2:
        raise RuntimeError("Insufficient working reserve for this small DLL build")
    settings = {
        "PATH": os.pathsep.join((str(compiler.parent), str(kits / "bin" / sdk / "x64"),
                                 parent_environment.get("PATH", ""))),
        "INCLUDE": os.pathsep.join(map(str, (msvc / "include", *(
            kits / "Include" / sdk / part for part in ("ucrt", "shared", "um"))))),
        "LIB": os.pathsep.join(map(str, (msvc / "lib/x64", *(
            kits / "Lib" / sdk / part for part in ("ucrt/x64", "um/x64"))))),
        "TEMP": str(out), "TMP": str(out), "VSLANG": "1033",
        "CL": "", "_CL_": "", "LINK": "", "_LINK_": "",
        "DOTNET_ADD_GLOBAL_TOOLS_TO_PATH": "false",
        "DOTNET_GENERATE_ASPNET_CERTIFICATE": "false",
    }
    command = [str(compiler), "/LD", "/TC", "/O2", "/fp:precise", "/W4", "/WX", "/MD",
               "/Bv", f"/Fo{out / 'shadow_batch.obj'}", f"/Fe{out / 'shadow_batch.dll'}",
               str(HERE / "batch.c"), "/link", "/INCREMENTAL:NO",
               f"/IMPLIB:{out / 'shadow_batch.lib'}", f"/PDB:{out / 'shadow_batch.pdb'}"]
    receipt = {"owner": OWNER, "source_sha256": sources, "compiler": str(compiler),
               "msvc_version": msvc.name, "sdk_version": sdk, "command": command,
               "cwd": str(out), "child_environment": settings, "success": False,
               "registry_path_before": before}
    marker = out / "BUILD.json"
    marker.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    try:
        with (out / "build.log").open("w", encoding="utf-8") as log:
            run = subprocess.run(command, cwd=out, env={**parent_environment, **settings},
                                 stdout=log, stderr=subprocess.STDOUT, timeout=120, check=False)
        receipt["exit_code"] = run.returncode
        receipt["compiler_version"] = (out / "build.log").read_text("utf-8", errors="replace")
        if run.returncode:
            raise RuntimeError(f"MSVC failed ({run.returncode}); inspect {out / 'build.log'}")
        if _hashes() != sources:
            raise RuntimeError("Build inputs changed during compilation")
        receipt["binary_sha256"] = hashlib.sha256((out / "shadow_batch.dll").read_bytes()).hexdigest()
        receipt["success"] = True
    finally:
        receipt["registry_path_after"] = _registry_paths()
        receipt["environment_unchanged"] = (
            receipt["registry_path_after"] == before and dict(os.environ) == parent_environment)
        receipt["success"] = receipt["success"] and receipt["environment_unchanged"]
        marker.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    if not receipt["environment_unchanged"]:
        raise RuntimeError("Environment changed during build; receipt preserves both snapshots")
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    print(json.dumps(build(parser.parse_args().out), indent=2))
