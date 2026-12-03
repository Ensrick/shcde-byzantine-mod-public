# Ported 2026-12-03 (Claude, medium-b2b) from Codex's medium-protected-carrier-original-binding-source-1: the APIShared pins are parameters.
# Codex pinned the #159 draft head 1fd5452f for the WorldMutation sources and a build of the #158 draft
# (public-armory-facade-combined-1) as the provider; both PRs are merged, so the default is develop ed0c11c.
# -SourceDir is Codex's postimage folder under the framework plan's .local (read only; nothing is written).
param(
    [Parameter(Mandatory)][string]$SourceDir,
    [Parameter(Mandatory)][string]$ApiSharedGit,
    [string]$ApiSharedCommit = 'ed0c11c5563bc86bfffc251db1c45da0425ca920',
    [Parameter(Mandatory)][string]$ProviderDir,
    [switch]$PriorReader,
    [switch]$CompileOnly
)
$ErrorActionPreference = 'Stop'
$DraftGit = $ApiSharedGit
$draft = $ApiSharedCommit
$a30 = Split-Path $SourceDir -Parent
$prior = Join-Path $a30 'cpu-runs/medium-public-armory-stock-read-net481-1/lifetime/compiler-inputs'
$extender = Join-Path $a30 'se2150-stage-1/candidate/BepInEx/plugins/000shcdese'
$receipt = Get-Content -LiteralPath (Join-Path $SourceDir 'SOURCE_FREEZE.json') -Raw | ConvertFrom-Json
Add-Type -Path (Join-Path $PSHOME 'Microsoft.CodeAnalysis.dll')
Add-Type -Path (Join-Path $PSHOME 'Microsoft.CodeAnalysis.CSharp.dll')

function Read-CapturedPaths([string]$name) {
    Get-Content -LiteralPath (Join-Path $prior $name) |
        ForEach-Object {[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($_))}
}
function Assert-Pin($pin) {
    $file = Get-Item -LiteralPath $pin.path
    if ($file.Length -ne $pin.bytes -or (Get-FileHash -LiteralPath $file.FullName).Hash -ine $pin.sha256) {
        throw "The frozen fixture input changed: $($pin.path)"
    }
}
Assert-Pin $receipt.dormantEmitter
foreach ($ownerSource in $receipt.ownerSources) { Assert-Pin $ownerSource }
Assert-Pin $receipt.files[0].postimage
Assert-Pin $receipt.fixture.postimage
Assert-Pin $receipt.reader.activeArchiveSource
Assert-Pin $receipt.reader.activeStateSource

$trees = [Collections.Generic.List[Microsoft.CodeAnalysis.SyntaxTree]]::new()
$options = [Microsoft.CodeAnalysis.CSharp.CSharpParseOptions]::Default.WithLanguageVersion(
    [Microsoft.CodeAnalysis.CSharp.LanguageVersion]::Latest).WithPreprocessorSymbols([string[]]@('BYZ_PROTECTED_CARRIER_BINDING'))
$sources = @(Read-CapturedPaths 'sources.before.b64')
$consumerSources = @($receipt.fixture.postimage.path, $receipt.files[0].postimage.path,
    $receipt.dormantEmitter.path) + @($receipt.ownerSources | ForEach-Object Path) + $sources[2..8]
foreach ($path in $consumerSources) {
    if (!$PriorReader) {
        switch ([IO.Path]::GetFileName($path)) {
            'MediumArchive.cs' { $path = $receipt.reader.activeArchiveSource.path }
            'MediumState.cs' { $path = $receipt.reader.activeStateSource.path }
        }
    }
    $trees.Add([Microsoft.CodeAnalysis.CSharp.CSharpSyntaxTree]::ParseText(
        [IO.File]::ReadAllText($path), $options, $path))
}
$actorFrameworkSources = @(
    'src/World/WorldMutationContracts.cs'
    'src/World/WorldMutationEvents.cs'
    'src/World/WorldMutationRegistry.cs'
    'src/World/WorldMutationRuntime.cs'
)
foreach ($path in $actorFrameworkSources) {
    $spec = $draft + ':' + $path
    $blob = & git --git-dir $DraftGit rev-parse $spec
    if ($LASTEXITCODE -ne 0) { throw "Cannot resolve the exact draft source $path" }
    $source = [string]::Join([Environment]::NewLine, (& git --git-dir $DraftGit show $spec))
    if ($LASTEXITCODE -ne 0 -or !$source) { throw "Cannot read the exact draft source $path" }
    Write-Output "SOURCE $blob $path"
    $trees.Add([Microsoft.CodeAnalysis.CSharp.CSharpSyntaxTree]::ParseText($source, $options, $path))
}

$references = [Collections.Generic.List[Microsoft.CodeAnalysis.MetadataReference]]::new()
$runtimeLibraries = @{}
foreach ($path in Read-CapturedPaths 'refs.before.b64') {
    $leaf = [IO.Path]::GetFileName($path)
    $actual = $path
    if ($leaf -eq 'APIShared.dll' -or $leaf -eq 'APIShared.Content.dll') { $actual = Join-Path $ProviderDir $leaf }
    if ($leaf -eq 'SHCDESE.dll' -or $leaf -eq 'R3.dll' -or $leaf -eq 'Iced.dll' -or $leaf -like 'RedBird.*.dll') {
        $actual = Join-Path $extender $leaf
    }
    $references.Add([Microsoft.CodeAnalysis.MetadataReference]::CreateFromFile($actual))
    if ($actual -notlike '*Reference Assemblies*') {
        $runtimeLibraries[[IO.Path]::GetFileNameWithoutExtension($actual)] = $actual
    }
}
$ownerLogging = $receipt.additionalBindingReference
Assert-Pin $ownerLogging
$references.Add([Microsoft.CodeAnalysis.MetadataReference]::CreateFromFile($ownerLogging.path))
$runtimeLibraries['Microsoft.Extensions.Logging.Abstractions'] = $ownerLogging.path
$diagnosticPolicy = [Collections.Immutable.ImmutableDictionary[string,Microsoft.CodeAnalysis.ReportDiagnostic]]::Empty
# Exact draft actor sources intentionally shadow older world types in the real Armory provider.
$diagnosticPolicy = $diagnosticPolicy.Add('CS0436', [Microsoft.CodeAnalysis.ReportDiagnostic]::Suppress)
# Managed startup assigns the monitor in a production build. This fixture never invokes startup.
$diagnosticPolicy = $diagnosticPolicy.Add('CS0649', [Microsoft.CodeAnalysis.ReportDiagnostic]::Suppress)
$settings = [Microsoft.CodeAnalysis.CSharp.CSharpCompilationOptions]::new(
    [Microsoft.CodeAnalysis.OutputKind]::ConsoleApplication).WithAllowUnsafe($true).WithSpecificDiagnosticOptions($diagnosticPolicy)
$compilation = [Microsoft.CodeAnalysis.CSharp.CSharpCompilation]::Create(
    'APISharedTests', $trees, $references, $settings)
$image = [IO.MemoryStream]::new()
try {
    $emitted = $compilation.Emit($image)
    foreach ($entry in $emitted.Diagnostics) {
        if ($entry.Severity -ne [Microsoft.CodeAnalysis.DiagnosticSeverity]::Hidden) {
            Write-Output $entry.ToString()
        }
    }
    if ($PriorReader) {
        $errors = @($emitted.Diagnostics | Where-Object Severity -eq ([Microsoft.CodeAnalysis.DiagnosticSeverity]::Error))
        if ($emitted.Success -or $errors.Count -ne 1 -or $errors[0].Id -ne 'CS1061' -or
            $errors[0].GetMessage() -notmatch 'RequiredReader') {
            throw 'The predecessor reader must fail on the absent opaque-reader contract.'
        }
        Write-Output 'PASS_PRIOR_READER_REJECTED'
        return
    }
    if (!$emitted.Success) { throw 'The in-memory C# fixture did not compile.' }
    Write-Output "PASS_COMPILE_MEDIUM_CARRIER_ORIGINAL_BINDING $($image.Length) bytes"
    if ($CompileOnly) { return }

    $context = [Runtime.Loader.AssemblyLoadContext]::Default
    $resolver = [Func[Runtime.Loader.AssemblyLoadContext,Reflection.AssemblyName,Reflection.Assembly]] {
        param($loader, $name)
        if ($runtimeLibraries.ContainsKey($name.Name)) {
            return $loader.LoadFromAssemblyPath($runtimeLibraries[$name.Name])
        }
        return $null
    }
    $context.add_Resolving($resolver)
    try {
        $image.Position = 0
        $compiled = $context.LoadFromStream($image)
        $exitCode = $compiled.EntryPoint.Invoke($null, $null)
        if ($exitCode -ne 0) { throw "The managed fixture failed ($exitCode)." }
    }
    finally { $context.remove_Resolving($resolver) }
}
finally { $image.Dispose() }
