"""Build and check the #64 selection-bar port on the reproduced installed-Units compile base. Offline only.

Usage: py -3 build_check.py <new empty output dir> [--full] [--repo <checkout>]

1. Reproduces the 0.1.66 compile base exactly as docs/issues/rebaseline-20261012/scripts/repro66.py does
   (git archive 940052eb: art/vanguard/game_ready_r135/baseline_source + game_ready_r137/src overlay,
   version 0.1.60 -> 0.1.66) and reports its DLL SHA-256 (expected da5e9f37...).
2. Copies that tree, adds HEAD's runtime/units/assets (editor menu icons; the base export has none), applies
   overlay.py, builds ByzantineUnits (TreatWarningsAsErrors) and the offline checks, and runs
   UnitsChecks --selection-bar-only (with --full also the whole UnitsChecks suite in installed layout).
Never starts the game and never writes into it.
"""
import hashlib
import io
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition"
BASE_COMMIT = "940052eb1990a065a9aaa03942d5b079395fad3e"
BASE_SHA256 = "da5e9f37d73a7f6fddf15bedfc0cf4c86d665a4b9c26064d57b750b479c2c363"


def run(args, cwd=None):
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    return result.returncode, result.stdout + result.stderr


def build(units: Path, out: Path, label: str) -> str:
    code, log = run(["dotnet", "build", str(units / "ByzantineUnits.csproj"), "-c", "Release", "-nologo", "-v", "q",
                     "-p:GameDir=" + GAME, "-p:SourceRevisionId=" + BASE_COMMIT, "-p:ContinuousIntegrationBuild=true",
                     "-p:PathMap=" + str(out) + "=/_/"])
    (out / (label + "-build.log")).write_text(log, encoding="utf-8")
    dll = units / "bin" / "Release" / "net481" / "ByzantineUnits.dll"
    digest = hashlib.sha256(dll.read_bytes()).hexdigest() if code == 0 and dll.exists() else None
    summary = [line.strip() for line in log.splitlines() if "Warning(s)" in line or "Error(s)" in line]
    print(f"{label}: dotnet build exit {code}; {'; '.join(summary)}; sha256 {digest}")
    if code != 0:
        print(log)
        raise SystemExit(f"{label} build failed")
    return digest


def repo() -> Path:
    if "--repo" in sys.argv:
        return Path(sys.argv[sys.argv.index("--repo") + 1]).resolve()
    top = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=HERE, text=True).strip()
    return Path(top)


def main() -> None:
    REPO = repo()
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=False)
    raw = subprocess.check_output(["git", "archive", "--format=tar", BASE_COMMIT, "--",
                                   "art/vanguard/game_ready_r135/baseline_source", "art/vanguard/game_ready_r137/src"], cwd=REPO)
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        tar.extractall(out / "committed", filter="data")
    base = out / "base"
    shutil.copytree(out / "committed/art/vanguard/game_ready_r135/baseline_source", base)
    units = base / "runtime/units"
    for f in (out / "committed/art/vanguard/game_ready_r137/src").glob("*.cs"):
        shutil.copy2(f, units / "src" / f.name)
    for rel in ("src/UnitsPlugin.cs", "ByzantineUnits.csproj", "info.json"):
        p = units / rel
        text = p.read_text(encoding="utf-8-sig")
        assert "0.1.60" in text, rel
        p.write_text(text.replace("0.1.60", "0.1.66"), encoding="utf-8")
    base_sha = build(units, out, "base")
    print("base reproduces da5e9f37:", base_sha == BASE_SHA256)

    cand = out / "candidate"
    shutil.copytree(base, cand, ignore=shutil.ignore_patterns("bin", "obj"))
    units = cand / "runtime/units"
    assets = subprocess.check_output(["git", "archive", "--format=tar", "HEAD", "--", "runtime/units/assets"], cwd=REPO)
    with tarfile.open(fileobj=io.BytesIO(assets)) as tar:
        tar.extractall(out / "head", filter="data")
    for f in (out / "head/runtime/units/assets").glob("*.png"):
        shutil.copy2(f, units / "assets" / f.name)
    code, log = run([sys.executable, "-I", str(HERE / "overlay.py"), str(units)])
    print(log.strip())
    if code != 0:
        raise SystemExit("overlay failed")
    build(units, out, "candidate")

    checks = units / "checks"
    code, log = run(["dotnet", "build", str(checks / "UnitsChecks.csproj"), "-c", "Release", "-nologo", "-v", "q"])
    (out / "checks-build.log").write_text(log, encoding="utf-8")
    print("checks: dotnet build exit", code, "; ".join(l.strip() for l in log.splitlines() if "Warning(s)" in l or "Error(s)" in l))
    if code != 0:
        print(log)
        raise SystemExit("checks build failed")
    runner = checks / "bin" / "Release" / "net9.0" / "UnitsChecks.dll"
    code, log = run(["dotnet", str(runner), "--selection-bar-only", GAME, str(units)])
    (out / "selection-bar-checks.txt").write_text(log, encoding="utf-8")
    passed = sum(1 for l in log.splitlines() if l.startswith("PASS "))
    failed = [l for l in log.splitlines() if l.startswith("FAIL ")]
    print(f"selection-bar checks: exit {code}, {passed} PASS, {len(failed)} FAIL")
    for line in failed:
        print("  " + line)
    if "--full" in sys.argv[2:]:
        installed_units = str(Path(GAME) / "BepInEx" / "plugins" / "ByzantineUnits" / "units")
        code, log = run(["dotnet", str(runner), GAME, str(units), installed_units, "installed"])
        (out / "full-checks.txt").write_text(log, encoding="utf-8")
        passed = sum(1 for l in log.splitlines() if l.startswith("PASS "))
        failed = [l for l in log.splitlines() if l.startswith("FAIL ")]
        print(f"full UnitsChecks (installed art layout): exit {code}, {passed} PASS, {len(failed)} FAIL")
        for line in failed:
            print("  " + line)


if __name__ == "__main__":
    main()
