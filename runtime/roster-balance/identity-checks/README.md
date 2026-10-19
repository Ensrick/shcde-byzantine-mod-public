# Roster identity Preview adapter checks

The executable links the actual `RosterIdentity.cs`. A separate managed owner
assembly exposes two internal `ReadIdentity(int, out int, out bool)` methods and
the structurally unknown Units variant through its five-parameter ABI and named
properties. Owner fields, readiness, records and exceptions are controlled.
A named `StatProfile` stub only accepts the four labels needed by these cases;
no native profile values, game pointers or stat/movement callbacks execute.

Forty-one cases cover both Preview owners, exact and mismatched/nonpositive
globals, priority, all three owner replacements, restoration/rebind, readiness,
malformed parameters/out flags, exceptions without fallthrough, reentrancy,
Units key/loadout fallback and unknown/null variants. Two malformed `long` slot
signatures reproduce the default binder's old acceptance. The corrected factory
must explicitly refuse them with `MissingMethodException` before binding a
closed delegate. `Ready` and the entire unknown-variant Units path stay unchanged.

The private actual-source .NET pair reproduced two old failures and passed all
41 candidate cases. At 100,000 warmed calls, allocations were 19,200,832 -> 2,400,000
bytes for a Hoplite hit; 36,001,664 -> 2,400,000 for a Border hit; 61,603,328 -> 28,000,832
for a Units miss. These are controlled .NET measurements: reflected readiness
and Units allocations remain. No Mono, Unity, FPS or live unit-count claim is
made. The earlier closed-delegate Mono proof is separate; it was not repeated.
The exact ea8feab7 committed project port passed all 41 controls; see the
dated [identity report](../../../docs/issues/unit-speed-20261012/REPORT.md).

Use existing offline dependencies and a fresh ignored directory. Build the owner
and checks independently with private output/obj directories. From repo root:

```powershell
$work = '<fresh-owned-directory>'
$ownerProject = 'runtime/roster-balance/identity-checks/Owner/RosterIdentityOwner.csproj'
$project = 'runtime/roster-balance/identity-checks/RosterIdentityChecks.csproj'
$common = @('-p:ImportDirectoryBuildProps=false', '-p:ImportDirectoryBuildTargets=false',
  '-p:UseSharedCompilation=false', '-p:BuildInParallel=false', '-p:NuGetAudit=false',
  '-p:AppendTargetFrameworkToOutputPath=false')
$owner = @("-p:BaseIntermediateOutputPath=$work/owner/obj/",
  "-p:MSBuildProjectExtensionsPath=$work/owner/obj/", "-p:OutputPath=$work/owner/bin/")
dotnet restore $ownerProject --disable-parallel --configfile <existing-offline-config> --packages <existing-package-cache> @common @owner
dotnet build $ownerProject -c Release --no-restore --disable-build-servers -m:1 -nr:false @common @owner
$checks = @("-p:BaseIntermediateOutputPath=$work/checks/obj/",
  "-p:MSBuildProjectExtensionsPath=$work/checks/obj/", "-p:OutputPath=$work/checks/bin/",
  "-p:ControlledOwnerAssembly=$work/owner/bin/RosterIdentityOwner.dll")
dotnet restore $project --disable-parallel --configfile <existing-offline-config> --packages <existing-package-cache> @common @checks
dotnet build $project -c Release --no-restore --disable-build-servers -m:1 -nr:false @common @checks
dotnet "$work/checks/bin/RosterIdentityChecks.dll" "$work/result.json"
```

Agent qualification uses the existing contained runner, bounded logs/deadlines,
source/compiler bookends and actual Csc/binlogs. No new process framework or
SDK/cache manager is added. Existing full roster checks and their concurrently
edited Hoplite fixture remain untouched. This is an adapter allocation/ABI
correction; P-12/PERF-02 remain open for their other requirements and author QA.
