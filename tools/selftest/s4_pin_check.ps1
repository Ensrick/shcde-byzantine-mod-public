<#
.SYNOPSIS
    Read-only check of S4's installed-cohort pins (runtime/selftest/src/S4GarrisonBindings.cs) against the installed game:
    the exact reviewed SE/RedBird/preloader tuple and every other literal Pin must equal the selected files, and every pinned Field/Method/ResolveType
    token of the Garrison (StrongholdStaticPreview), ByzantineSdk, SHCDESE and Assembly-CSharp modules must resolve, BY
    TOKEN, to the declaring type + member name the source names. Run it after re-pinning S4 for a new install (README S4).
    Reads target assembly metadata only (System.Reflection.Metadata, pwsh 7); compiles the pure production cohort selector in this process.
    Writes nothing, launches nothing. This limited source/token check is not full-signature, IL or live placement proof. Exit 0 when all hold.
.EXAMPLE
    pwsh -NoProfile -File tools/selftest/s4_pin_check.ps1
#>
param([string]$Source = (Join-Path (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)) 'runtime/selftest/src/S4GarrisonBindings.cs'),
      [string]$Game = 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition',
      [string]$ExtenderDirectory = '', [string]$PreloaderPath = '')
$ErrorActionPreference = 'Stop'
if (-not $ExtenderDirectory) { $ExtenderDirectory = Join-Path $Game 'BepInEx/plugins/000shcdese' }
if (-not $PreloaderPath) { $PreloaderPath = Join-Path $Game 'BepInEx/patchers/SHCDESE.KillSwitch/SHCDESE.KillSwitch.Preloader.dll' }
$cohortPath = Join-Path (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)) 'runtime/selftest/src/S4GarrisonCohort.cs'
$typeDefinition = @'
using System; using System.IO; using System.Reflection.Metadata; using System.Reflection.Metadata.Ecma335; using System.Reflection.PortableExecutable;
public static class TokenProbe {
  static string TypeName(MetadataReader r, TypeDefinitionHandle h) { var t = r.GetTypeDefinition(h); string n = r.GetString(t.Name); var d = t.GetDeclaringType();
    if (!d.IsNil) return TypeName(r, d) + "+" + n; string ns = r.GetString(t.Namespace); return ns.Length > 0 ? ns + "." + n : n; }
  public static string Describe(string path, int token) {
    using (var pe = new PEReader(File.OpenRead(path))) { var r = pe.GetMetadataReader(); int table = token >> 24;
      try {
        if (table == 0x02) { var h = (TypeDefinitionHandle)MetadataTokens.EntityHandle(token); return TypeName(r, h); }
        if (table == 0x04) { var h = (FieldDefinitionHandle)MetadataTokens.EntityHandle(token); var f = r.GetFieldDefinition(h); return TypeName(r, f.GetDeclaringType()) + "::" + r.GetString(f.Name); }
        if (table == 0x06) { var h = (MethodDefinitionHandle)MetadataTokens.EntityHandle(token); var m = r.GetMethodDefinition(h); return TypeName(r, m.GetDeclaringType()) + "::" + r.GetString(m.Name); }
      } catch (Exception ex) { return "<" + ex.GetType().Name + ">"; }
      return "<unsupported table>"; } }
  public static string Sha(string p) { using (var s = System.Security.Cryptography.SHA256.Create()) using (var f = File.OpenRead(p)) return BitConverter.ToString(s.ComputeHash(f)).Replace("-", "").ToLowerInvariant(); }
  public static string Mvid(string p) { using (var pe = new PEReader(File.OpenRead(p))) { var r = pe.GetMetadataReader(); return r.GetGuid(r.GetModuleDefinition().Mvid).ToString(); } }
}
'@
# This shim compiles the same internal pure selector as the harness/tests. It
# never loads a provider or executes target code; tokens still resolve through
# the metadata reader, and mixed or unknown tuples throw before member checks.
$shim = @'
public static class S4CohortProbe {
  static ByzantineSelfTest.S4GarrisonCohort selected;
  public static string Select(string seSha,string seMvid,string redBirdSha,string redBirdMvid,string preloaderSha,string preloaderMvid) {
    selected=ByzantineSelfTest.S4GarrisonCohort.Select(seSha,Guid.Parse(seMvid),redBirdSha,Guid.Parse(redBirdMvid),preloaderSha,Guid.Parse(preloaderMvid));
    return selected.Name;
  }
  public static int Token(int canonical) { return selected.Token(canonical); }
}
'@
Add-Type -TypeDefinition ($typeDefinition + "`n" + (Get-Content -LiteralPath $cohortPath -Raw) + "`n" + $shim)
$selected = [S4CohortProbe]::Select([TokenProbe]::Sha((Join-Path $ExtenderDirectory 'SHCDESE.dll')),[TokenProbe]::Mvid((Join-Path $ExtenderDirectory 'SHCDESE.dll')),
    [TokenProbe]::Sha((Join-Path $ExtenderDirectory 'RedBird.Core.dll')),[TokenProbe]::Mvid((Join-Path $ExtenderDirectory 'RedBird.Core.dll')),
    [TokenProbe]::Sha($PreloaderPath),[TokenProbe]::Mvid($PreloaderPath))
$paths = @{ garrison = "$Game\BepInEx\plugins\StrongholdStaticPreview\StrongholdStaticPreview.dll"; sdk = "$Game\BepInEx\plugins\ByzantineSdk\ByzantineSdk.dll"; se = "$ExtenderDirectory\SHCDESE.dll"; m = "$ExtenderDirectory\SHCDESE.dll" }
$pinPaths = @{ StrongholdStaticPreview = $paths.garrison; ByzantineSdk = $paths.sdk; SHCDESE = $paths.se; R3 = "$ExtenderDirectory\R3.dll"; 'RedBird.Core' = "$ExtenderDirectory\RedBird.Core.dll"; 'Noesis.NoesisGUI' = "$Game\Stronghold Crusader Definitive Edition_Data\Managed\Noesis.NoesisGUI.dll" }
$text = Get-Content -LiteralPath $Source -Raw
$fail = 0; $n = 3
"PASS reviewed SE/RedBird/preloader tuple: $selected"
foreach ($mm in [regex]::Matches($text, 'Pin\("([^"]+)","([0-9a-f]{64})","([0-9a-f-]{36})"\)')) {
    $name = $mm.Groups[1].Value; $p = $pinPaths[$name]; $n++
    $ok = $p -and (Test-Path $p) -and [TokenProbe]::Sha($p) -eq $mm.Groups[2].Value -and [TokenProbe]::Mvid($p) -eq $mm.Groups[3].Value
    if (-not $ok) { $fail++ }; '{0} pin {1}' -f $(if ($ok) { 'PASS' } else { 'FAIL' }), $name
}
# Field(garrison,0x...,"Type","name",...) / Method(sdk,0x...,"Type","name",...) with literal types; closure.FullName / *.FullName resolved below.
$closure = ([regex]::Match($text, 'closure\.FullName=="([^"]+)"')).Groups[1].Value
$typeVars = @{ 'closure.FullName' = $closure; 'buttonType.FullName' = 'StrongholdStaticPreview.GarrisonBuildButton'; 'actionType.FullName' = 'StrongholdStaticPreview.GarrisonPlacementAction'; 'nativeType.FullName' = 'RangerPrototype.NativeRangerPlacement'; 'barracksApi.FullName' = 'ByzantineSdk.GameBarracksVariantAPI'; 'buildings.FullName' = 'SHCDESE.API.GameBuildingManagerAPI'; 'tiles.FullName' = 'SHCDESE.API.GameTileManagerAPI'; 'typeof(EventHookBase).FullName' = 'SHCDESE.EventAPI.EventHookBase'; 'hooks.FullName' = 'SHCDESE.EventAPI.BuildingR3EventHooks'; 'build.FullName' = 'SHCDESE.EventAPI.Buildings.BuildStructureEventArgs' }
foreach ($mm in [regex]::Matches($text, '(?:Field|Method)\((garrison|sdk|se|m),(0x[0-9a-f]{8}),("[^"]+"|[A-Za-z().]+FullName),"([^"]+)"')) {
    $mod = $mm.Groups[1].Value; $tok = [Convert]::ToInt32($mm.Groups[2].Value, 16); $t = $mm.Groups[3].Value; $member = $mm.Groups[4].Value
    $qStart = $text.IndexOf('private void QualifyManagedBodies()'); $qEnd = $text.IndexOf('private void Il(MethodInfo method')
    $asm = if ($mod -eq 'm' -and $mm.Index -gt $qStart -and $mm.Index -lt $qEnd) { "$Game\Stronghold Crusader Definitive Edition_Data\Managed\Assembly-CSharp.dll" } else { $paths[$mod] }   # QualifyManagedBodies' m = Assembly-CSharp (canonical disk tokens)
    $type = if ($t.StartsWith('"')) { $t.Trim('"') } else { $typeVars[$t] }
    if (-not $type) { continue }
    $runtimeToken = if (($mod -eq 'se' -or $mod -eq 'm') -and $asm -eq $paths.se) { [S4CohortProbe]::Token($tok) } else { $tok }
    $got = [TokenProbe]::Describe($asm, $runtimeToken); $want = "$type::$member"; $n++
    if ($got -ne $want) { $fail++ }; '{0} {1} {2} -> {3}' -f $(if ($got -eq $want) { 'PASS' } else { 'FAIL' }), $mod, $mm.Groups[2].Value, $(if ($got -eq $want) { $got } else { "$got (want $want)" })
}
$ct = ([regex]::Match($text, 'closure=garrison\.ResolveType\((0x[0-9a-f]{8})\)')).Groups[1].Value
$gotType = [TokenProbe]::Describe($paths.garrison, [Convert]::ToInt32($ct, 16)); $n++
if ($gotType -ne $closure) { $fail++ }; '{0} closure type {1} -> {2}' -f $(if ($gotType -eq $closure) { 'PASS' } else { 'FAIL' }), $ct, $gotType
"verify: $($n - $fail) PASS, $fail FAIL"
exit $(if ($fail) { 1 } else { 0 })
