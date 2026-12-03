# Medium drained-save preflight (Codex, medium-drained-checkpoint-reader-source-1, 2026-12-02), ported
# 2026-12-03 by Claude (medium-b2b) into this branch: sources resolve inside the checkout, the Script
# Extender libraries come from -ScriptExtenderDir, and the fixture save goes to the temp folder. Codex's
# original pinned exact files under the framework plan's .local folder (SE 2.15.0 E4E4694D, Byzantine
# 057c0c73); the branch commit now pins the sources. See README.md for use and exit codes.
[CmdletBinding(DefaultParameterSetName = 'Save')]
param(
    [Parameter(Mandatory, ParameterSetName = 'Save')][string]$Save,
    [Parameter(ParameterSetName = 'Save')][ValidatePattern('^[a-fA-F0-9]{64}$')][string]$ExpectedSaveSha256,
    [Parameter(Mandatory, ParameterSetName = 'Fixture')][switch]$Fixture,
    # The 000shcdese folder whose archive reader opens the save (installed or a staged official package).
    [Parameter(Mandatory)][string]$ScriptExtenderDir
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$economy = Join-Path $repo 'runtime/economy/armorer-ui'
$sources = @(
    (Join-Path $PSScriptRoot 'MediumDrainSaveProbe.cs'),
    (Join-Path $economy 'ArmorerSelection.cs'),
    (Join-Path $economy 'MediumArchive.cs'),
    (Join-Path $economy 'MediumState.cs'),
    (Join-Path $economy 'MediumOwnerPolicy.cs'))
if ($Fixture) { $sources += Join-Path $PSScriptRoot 'MediumDrainSaveChecks.cs' }
# name -> compile reference (true) or runtime-only dependency (false), as in Codex's freeze.
$libraryNames = [ordered]@{ 'SHCDESE' = $true; 'ICSharpCode.SharpZipLib' = $true; 'Serilog' = $true; 'System.Text.Json' = $false;
    'System.Text.Encodings.Web' = $false; 'Microsoft.Bcl.AsyncInterfaces' = $false; 'Microsoft.Bcl.TimeProvider' = $false; 'System.IO.Pipelines' = $false }
Add-Type -Path (Join-Path $PSHOME 'Microsoft.CodeAnalysis.dll')
Add-Type -Path (Join-Path $PSHOME 'Microsoft.CodeAnalysis.CSharp.dll')

$trees = [Collections.Generic.List[Microsoft.CodeAnalysis.SyntaxTree]]::new()
foreach ($path in $sources) {
    $trees.Add([Microsoft.CodeAnalysis.CSharp.CSharpSyntaxTree]::ParseText([IO.File]::ReadAllText($path), $null, $path))
}
$references = [Collections.Generic.List[Microsoft.CodeAnalysis.MetadataReference]]::new()
foreach ($name in 'mscorlib', 'netstandard', 'System.Runtime', 'System.Collections', 'System.Console',
    'System.Linq', 'System.IO', 'System.Threading', 'System.Text.Encoding.Extensions', 'System.Security.Cryptography') {
    $references.Add([Microsoft.CodeAnalysis.MetadataReference]::CreateFromFile((Join-Path $PSHOME "ref/$name.dll")))
}
$libraries = @{}
foreach ($entry in $libraryNames.GetEnumerator()) {
    $path = Join-Path $ScriptExtenderDir ($entry.Key + '.dll')
    if (!(Test-Path -LiteralPath $path)) { throw "Missing Script Extender library: $path" }
    Write-Verbose ("LIBRARY " + (Get-FileHash -LiteralPath $path).Hash + " " + $path)
    if ($entry.Value) { $references.Add([Microsoft.CodeAnalysis.MetadataReference]::CreateFromFile($path)) }
    $libraries[$entry.Key] = $path
}
$options = [Microsoft.CodeAnalysis.CSharp.CSharpCompilationOptions]::new(
    [Microsoft.CodeAnalysis.OutputKind]::DynamicallyLinkedLibrary)
$compiled = [Microsoft.CodeAnalysis.CSharp.CSharpCompilation]::Create(
    'ByzantineMediumDrainSaveProbe', $trees, $references, $options)
$context = [Runtime.Loader.AssemblyLoadContext]::new('MediumDrainSaveReader', $false)
$resolver = [Func[Runtime.Loader.AssemblyLoadContext, Reflection.AssemblyName, Reflection.Assembly]] {
    param($loader, $assemblyName)
    if ($libraries.ContainsKey($assemblyName.Name)) { return $loader.LoadFromAssemblyPath($libraries[$assemblyName.Name]) }
    return $null
}
$assemblyImage = [IO.MemoryStream]::new()
$context.add_Resolving($resolver)
try {
    $built = $compiled.Emit($assemblyImage)
    if (!$built.Success) {
        foreach ($diagnostic in $built.Diagnostics) { Write-Output $diagnostic.ToString() }
        throw 'Medium save preflight compilation failed.'
    }
    $assemblyImage.Position = 0
    $assembly = $context.LoadFromStream($assemblyImage)
    if ($Fixture) {
        $file = Join-Path ([IO.Path]::GetTempPath()) ("medium-drain-fixture-" + [Guid]::NewGuid().ToString('N') + ".sav")
        try {
            $check = $assembly.GetType('ByzantineArmorerUI.MediumDrainSaveChecks', $true)
            $count = $check::Run($file)
            Write-Output "Medium persisted-checkpoint tests passed: $count."
            Write-Output "Peak working set bytes: $([Diagnostics.Process]::GetCurrentProcess().PeakWorkingSet64)"
        } finally {
            if ([IO.File]::Exists($file)) { Remove-Item -LiteralPath $file }
        }
        return
    }
    $probe = $assembly.GetType('ByzantineArmorerUI.MediumDrainSaveProbe', $true)
    $savePath = (Resolve-Path -LiteralPath $Save).ProviderPath
    $checkpoint = $probe::Inspect($savePath)
    if ($ExpectedSaveSha256 -and $ExpectedSaveSha256 -ine $checkpoint.SaveSha256) {
        throw 'The selected save no longer matches the exact checkpoint fingerprint.'
    }
    $checkpoint | ConvertTo-Json
    if (!$checkpoint.HasDrainedBatches) { exit 2 }
} finally {
    $context.remove_Resolving($resolver)
    $assemblyImage.Dispose()
}
