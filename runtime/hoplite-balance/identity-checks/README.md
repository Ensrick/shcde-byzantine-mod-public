# Hoplite identity adapter checks

This project links the actual `HopliteIdentityReader.cs`. Its owner is a separate
assembly with an internal instance `void ReadIdentity(int, out int, out bool)`
method and a private static owner field. Records, replacement, reentrancy and
exceptions are explicitly controlled. The stub reads no game memory and does not
duplicate Preview's production owner or establish its native identity rules.

Twenty-three checks cover adapter results, nonpositive global IDs, invalid slots,
missing/malformed ABI, owner replacement/restoration, ordinary target-exception
wrapping, reentrant calls, cross-assembly access and repeated calls. The widened
`long` signature is a regression: the default reflection binder accepted an `int`
lookup against that signature; explicit parameter-type validation must reject it
with `MissingMethodException`. The supported `int/out int/out bool` contract stays
unchanged. `Ready` continues to read the owner field for every call.

The driver reports same-thread allocations for 100,000 warmed calls. This is a
.NET controlled measurement, not a Unity/Mono performance or FPS claim. The
private baseline/candidate proof separately executed the exact frozen 615-byte
Preview owner method with controlled pointers on .NET and copied game Mono.
Both reproduced the malformed-ABI failure and passed the candidate's 23 checks.
.NET measured 16,800,832 baseline bytes and zero candidate bytes. Mono reported
zero for both; its reduction remains unmeasured. The private wrapper stayed FAIL
because its final collector required a Mono reduction; no wrapper PASS is claimed.

Use existing offline dependencies and a fresh ignored work directory. Build the
owner and checks independently so their generated files never share a directory.
From the repository root:

```powershell
$work = '<fresh-owned-directory>'
$ownerProject = 'runtime/hoplite-balance/identity-checks/Owner/IdentityOwner.csproj'
$project = 'runtime/hoplite-balance/identity-checks/IdentityChecks.csproj'
$common = @('-p:ImportDirectoryBuildProps=false', '-p:ImportDirectoryBuildTargets=false',
  '-p:UseSharedCompilation=false', '-p:BuildInParallel=false', '-p:NuGetAudit=false',
  '-p:AppendTargetFrameworkToOutputPath=false')
$owner = @("-p:BaseIntermediateOutputPath=$work/owner/obj/",
  "-p:MSBuildProjectExtensionsPath=$work/owner/obj/", "-p:OutputPath=$work/owner/bin/")
dotnet restore $ownerProject --disable-parallel --configfile <existing-offline-config> --packages <existing-package-cache> @common @owner
dotnet build $ownerProject -c Release --no-restore --disable-build-servers -m:1 -nr:false @common @owner
$checks = @("-p:BaseIntermediateOutputPath=$work/checks/obj/",
  "-p:MSBuildProjectExtensionsPath=$work/checks/obj/", "-p:OutputPath=$work/checks/bin/",
  "-p:ControlledOwnerAssembly=$work/owner/bin/HopliteIdentityOwner.dll")
dotnet restore $project --disable-parallel --configfile <existing-offline-config> --packages <existing-package-cache> @common @checks
dotnet build $project -c Release --no-restore --disable-build-servers -m:1 -nr:false @common @checks
dotnet "$work/checks/bin/IdentityChecks.dll" "$work/result.json"
```

Agent qualification uses the existing contained command/Job runner, private
outputs, source/compiler bookends and captured Csc/binlogs. This project adds no
process runner or SDK/cache management. The exact db6a4bed committed project
port passed 23 controls with actual Csc/binlogs; the private proof is distinct. No movement, stat,
configuration, Roster identity, game installation, native API or target changes
are part of this adapter correction. P-12 and PERF-02 remain open for their other
requirements and runtime/author acceptance.
