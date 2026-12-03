# Garrison rally save candidate

The candidate adds Garrison-owned persistence and identity matching for rally destinations. It stores targets by owner slot, origin GlobalId and stable offer key. It checks exact unit-to-origin identity through `GarrisonIdentityStore`, matches the live unit and building owners supplied by the selector, and checks current map bounds again before returning a saved tile. An unset destination has no row. Save output is ordered, reads and writes share the same 32,000-destination limit, and malformed input leaves the current state intact. The limit preserves the prior draft’s intended allocation of up to 4,000 origins with eight offers each, expressed as a total destination budget.

The proposed wire block is private and no save handler is registered. The recovered Garrison documentation identifies the sibling rally source as a preserved draft outside the recovered installed behavior. Keep that source and its save ID intact. Verify separately whether a deployed preview ever wrote that draft format before choosing a migration or registering a save handler. This candidate leaves all existing identity and plugin files untouched.

## Native admission gate

The exact paired SDK `GameBarracksVariantAPI.RouteRallyCore` performs its live unit slot and origin building checks before running the private formation routine. The origin lease is the only known current point where the first generated training tile belongs to the exact validated origin. The previous fork read its coordinate pair from offset zero of that formation scratch. The public `VariantRegistration` exposes no training anchor. Its existing post-load origin fallback binds a unit GlobalId through the registered origin resolver.

The preceding readback pins the historical PCL entry, context and component grid on the retained image. To use shared connectivity for final flag admission, qualify the training coordinate from inside the existing lease and the same-origin building exception. Check mode zero and any effect of the path result on the surrounding native query bookkeeping. A live caller must validate the origin slot and GlobalId and apply the stock path rules before calling `TryStoreAdmitted` and before supplying a saved point to the native selector. The current candidate contains no connectivity call, selector ingress, mapper hook, editor or pending selection write, or preview. [Retained path and selector evidence](../garrison-rally-destination-evidence-1/README.md)

## Bounded offline checks

The project links the actual `runtime/garrison/src/GarrisonIdentityStore.cs` from the qualified Garrison tree at `ba97590d74b6d2b5018005e02c935308d94f01b3`. Its Git blob is `8f01ce1be7996411ccfa451b134ed208b72018fa`, also present at the current canonical branch head. The retained Windows source file SHA-256 is `365c74f51f9019d60a4dc93f011dcf331f7579144fc26339732ba2a34f80c9a3`. Compile it by reference without making a backup copy.

Use the existing bounded CPU worker with the project directory as its working directory, child-only `.NET` settings, 1 GiB job memory and an owned output folder. `global.json` selects SDK `9.0.311`. The project has no packages. The four cases cover stable offer/order and load order, live owner/origin/map revalidation, atomic rejection of malformed input, and the read/write capacity boundary. The raw source and fixture project are staged. No build or run has occurred.

```powershell
$sha = [Security.Cryptography.SHA256]::Create()
try {
    $actual = [BitConverter]::ToString($sha.ComputeHash([IO.File]::ReadAllBytes($identity))).Replace('-', '').ToLowerInvariant()
    if ($actual -ne '365c74f51f9019d60a4dc93f011dcf331f7579144fc26339732ba2a34f80c9a3') { throw 'Unexpected Garrison identity input' }
} finally { $sha.Dispose() }
$common = @(
    "-p:GarrisonIdentitySource=$identity"
    "-p:BaseIntermediateOutputPath=$out/obj/"
    "-p:MSBuildProjectExtensionsPath=$out/obj/"
    "-p:BaseOutputPath=$out/bin/"
    '-p:ImportDirectoryBuildProps=false'
    '-p:ImportDirectoryBuildTargets=false'
    '-p:NuGetAudit=false'
    '-p:UseSharedCompilation=false'
    '-m:1'
    '-nr:false'
)
dotnet restore ./GarrisonRallyDestinationChecks.csproj --configfile ../garrison-reservation-origin-fixture-1/OfflineNuGet.Config @common
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
dotnet build ./GarrisonRallyDestinationChecks.csproj --no-restore -c Release @common
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
dotnet exec --fx-version 9.0.13 "$out/bin/Release/net9.0/GarrisonRallyDestinationChecks.dll"
exit $LASTEXITCODE
```
