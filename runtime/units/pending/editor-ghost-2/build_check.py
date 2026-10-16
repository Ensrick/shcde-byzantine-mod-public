"""Build the #2 pixie-preview fix on the reproduced installed-Units compile base. Offline only.

Usage: py -3 build_check.py <new empty output dir> [--repo <checkout>]

1. Reproduces the 0.1.66 compile base as docs/issues/rebaseline-20261012/scripts/repro66.py does
   (git archive 940052eb: art/vanguard/game_ready_r135/baseline_source + game_ready_r137/src overlay,
   version 0.1.60 -> 0.1.66) and reports whether its DLL is da5e9f37...
2. Copies that tree, applies overlay.py and builds ByzantineUnits (TreatWarningsAsErrors).
Acceptance is S1's editor placement-preview check (#2) after the fold and install, not this build.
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
    code, log = run([sys.executable, "-I", str(HERE / "overlay.py"), str(units)])
    print(log.strip())
    if code != 0:
        raise SystemExit("overlay failed")
    code, log = run([sys.executable, "-I", str(HERE / "overlay.py"), str(units)])
    print("second overlay run (idempotent):", log.strip())
    if code != 0 or "present:" not in log:
        raise SystemExit("overlay is not idempotent")
    build(units, out, "candidate")


if __name__ == "__main__":
    main()
