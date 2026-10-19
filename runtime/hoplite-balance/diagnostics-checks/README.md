# Hoplite diagnostic-counter regression

This separate project tests the actual Hoplite plugin's `Awake`, library-loaded
callback, `Start`, movement callback, and `Diagnostics` subscription. It preserves
the existing Hoplite check project and its concurrently edited fixture.
Twelve checks cover movement-only configuration, zero applications, a controlled
movement write, the 400-tick bound, null/zero-HP combat, and absent runtimes.
Counter zeros and runtime presence do not assert a working native writer.

The engine fixture is the existing committed Hoplite fixture plus four explicit
controlled repairs: projectile event type and hook, two projectile names used by
the shared runtime, and constructed Pikeman=2 / Spearman=1 delays. These values
are not live default-speed evidence. The existing roster BepInEx lifecycle
fixture is linked; production identity, movement and shared stat sources are
linked directly. No foreign working fixture is copied into the source.

The preparation helper only captures the source and replaces exactly one
`VerifyBuild();` call with `DiagnosticBoundary.VerifyBuild();`. It verifies the
whole inverse and writes both hashes. The original guard body remains present
but is not executed. The helper does not build, start processes, manage SDKs or
caches, or execute native code.

From the repository root, use existing offline dependencies and a fresh ignored
work directory. Keep all properties identical for restore and build:

```powershell
$work = '<fresh-owned-directory>'
$project = 'runtime/hoplite-balance/diagnostics-checks/DiagnosticsChecks.csproj'
python runtime/hoplite-balance/diagnostics-checks/prepare_controlled_source.py --out "$work/controlled"
$properties = @(
  "-p:ControlledPluginSource=$work/controlled/controlled-plugin.cs",
  "-p:BaseIntermediateOutputPath=$work/obj/",
  "-p:MSBuildProjectExtensionsPath=$work/obj/",
  "-p:OutputPath=$work/bin/",
  '-p:AppendTargetFrameworkToOutputPath=false',
  '-p:ImportDirectoryBuildProps=false', '-p:ImportDirectoryBuildTargets=false',
  '-p:UseSharedCompilation=false', '-p:BuildInParallel=false', '-p:NuGetAudit=false'
)
dotnet restore $project --disable-parallel --configfile <existing-offline-config> --packages <existing-package-cache> @properties
dotnet build $project -c Release --no-restore --disable-build-servers -m:1 -nr:false @properties
dotnet "$work/bin/DiagnosticsChecks.dll" "$work/result.json"
```

Agent qualification uses the existing contained command/Job runner with bounded
logs and deadlines, private outputs, source/compiler input bookends and captured
actual Csc/binlog. The recorded private proof used SDK 9.0.311, 30 seconds per
command, and 2/3-GiB process/Job limits. This project adds no process controller.

The old production path failed five of twelve checks; the Diagnostics-only
candidate passed twelve. The first compile-only fixture failure is preserved
separately: the old committed fixture lacked a projectile event contract already
required by the shared runtime. This is a managed control, not a genuine game
reference build. Comprehensive BZSTAT, travel speed, gait, performance,
installation and author acceptance remain unproven. P-12 stays open.
