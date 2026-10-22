# Standing colour-buffer regression checks

This finite fixture compiles the actual `StandingPreview`, `SpriteArtwork`,
`TeamArtworkPolicy`, `DdsTexture`, `DdsHeader`, `FastHash` and `ArtScopeGuard`
source. `RecordingBoundary.cs` supplies managed Unity shells, a controlled SE
upload boundary and recording diagnostics. It does not replace `Ready`,
`CaptureBytes`, DDS guards or the identity decision with a rewritten algorithm.

The Windows BCrypt hash path is real. Pfim/GPU execution, actual Unity native
ownership/destruction, the production logger, Mono and installed activation
are outside this fixture. No game launch or performance conclusion follows.

## Run from a reviewed source tree

Use an existing compatible .NET 9 SDK, reused NuGet cache and CLI home, and a
new owned output directory. Supply absolute source paths explicitly. The
project keeps `obj` and `bin` below `TestWork`; the generated tiny DDS inputs
also remain below that owned output. No production source is copied into the
test directory. Run under the current approved shared build/resource controller;
the example below only documents the child invocation and is not an independent
resource-admission or Job-cleanup operator. Do not run while another owner holds
the shared SDK window.

Run this Python example with the five path values filled for the admitted job.
Every child gets a copied environment with both safe .NET defaults forced false.
No persistent or parent-shell environment settings are changed.

```python
import os
import pathlib
import subprocess

repo = pathlib.Path(r"<absolute reviewed repository or committed export>")
work = pathlib.Path(r"<new absolute owned output directory>")
cli_home = pathlib.Path(r"<existing compatible shared CLI home>")
nuget_cache = pathlib.Path(r"<existing compatible NuGet cache>")
restore_config = pathlib.Path(r"<reviewed NuGet.Config>")
dotnet = r"C:\Program Files\dotnet\dotnet.exe"
work.mkdir(parents=True, exist_ok=False)
(work / "temp").mkdir()

def run(name, argv):
    child = os.environ.copy()
    child.update({
        "DOTNET_CLI_HOME": str(cli_home),
        "DOTNET_ADD_GLOBAL_TOOLS_TO_PATH": "false",
        "DOTNET_GENERATE_ASPNET_CERTIFICATE": "false",
        "NUGET_PACKAGES": str(nuget_cache),
        "TEMP": str(work / "temp"),
        "TMP": str(work / "temp"),
        "MSBUILDDISABLENODEREUSE": "1",
        "DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER": "1",
    })
    with (work / (name + ".stdout.txt")).open("wb") as out, \
         (work / (name + ".stderr.txt")).open("wb") as err:
        subprocess.run(argv, cwd=repo, env=child, stdout=out, stderr=err,
                       timeout=90, check=True)

run("build", [dotnet, "build",
    str(repo / "runtime/team-heraldry/tests/StandingBufferChecks.csproj"),
    "-c", "Release", "--disable-build-servers", "--nologo",
    "--verbosity", "minimal", "-m:1", "-p:UseSharedCompilation=false",
    "-p:BuildInParallel=false", "-p:NuGetAudit=false",
    "-p:RestoreConfigFile=" + str(restore_config),
    "-p:Repo=" + str(repo),
    "-p:StandingSource=" + str(repo / "runtime/team-heraldry/StandingPreview.cs"),
    "-p:DdsSource=" + str(repo / "runtime/troop-dds-20261012/loader/DdsTexture.cs"),
    "-p:TestWork=" + str(work / "build")])

modes = ("mutation", "parity", "apply", "latch", "colour-hash", "mask-hash",
         "mask-dimensions", "frame-bounds", "capture-failure", "mask-upload",
         "mask-contract", "gc-success", "gc-failure", "factory")
for mode in modes:
    # Each dotnet exec is a fresh process: no production static-reset hooks.
    run(mode, [dotnet, "exec",
        str(work / "build/bin/StandingBufferChecks.dll"), mode])
```

All 14 candidate cases must exit zero and print `FIXTURE_JSON` with `PASS`.
Stop at the first unexpected failure and preserve outputs. The mutation case
must show verified/uploaded A and actual captured pair A even though the file
has become B. Failure cases separately check guard ordering, acquired-texture
cleanup and publication; only the independent public Apply case proves the
existing failure latch. GC cases clear boundary/callback/reflection references
before bounded collections and treat inconclusive collection as failure.

`parity` emits `TRACE_JSON`. Comparing to a separately admitted exact baseline
must remove only the guarded post-mask colour-read begin/complete/dispose
triple: DDS factory `FileReads` remains two and original-context observations
remain five. `apply` warms the yellow companion before repeated-path checks.
The candidate alone cannot establish a baseline comparison.

The historical baseline RED uses the same fixture against separately pinned
old production sources: upload A, file B, captured pair B, expected exit two.
Keep that historical receipt and the exact source pins; do not check in copies
of old production source or accept an arbitrary nonzero result as the RED.

The narrowly updated `ArtEvidenceApiChecks --standing-buffer-seam <fixture.dll>`
checks the internal seam and exact public Load forwarding/caller identity. Its
five checks do not replace the full metadata gate on the actual net481 Heraldry
helper, unchanged public/protected API comparison, projected cohort ABI, or
later actual installed silent launch and author acceptance.
