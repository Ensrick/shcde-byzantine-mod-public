param(
    [Parameter(Mandatory=$true)][string]$Scene,
    [Parameter(Mandatory=$true)][string]$SourceHash,
    [Parameter(Mandatory=$true)][string]$Script,
    [Parameter(Mandatory=$true)][string]$Out,
    [Parameter(Mandatory=$true)][string]$Tag
)
$ErrorActionPreference = 'Stop'
# Do not dispatch a dependent review while its source save is still running.
# The shared legacy runner otherwise lets Blender exit after a missing input.
if (-not (Test-Path -LiteralPath $Scene -PathType Leaf)) { throw "Source scene is not saved: $Scene" }
if (-not (Test-Path -LiteralPath $Script -PathType Leaf)) { throw "Recipe is absent: $Script" }
if (Test-Path -LiteralPath $Out) { throw "Preserve previous output; choose a fresh path: $Out" }
$actualHash = (Get-FileHash -LiteralPath $Scene -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actualHash -ne $SourceHash.ToLowerInvariant()) { throw "Source scene hash does not match selected receipt: $Scene" }
$lordRoot = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$dispatch = "$Out.dispatch"
if (Test-Path -LiteralPath $dispatch) { throw "Preserve prior recipe evidence; choose fresh output: $dispatch" }
$null = New-Item -ItemType Directory -Path $dispatch
$recipeSnapshot = Join-Path $dispatch 'recipe.py'
Copy-Item -LiteralPath $Script -Destination $recipeSnapshot
$recipeHash = (Get-FileHash -LiteralPath $recipeSnapshot -Algorithm SHA256).Hash.ToLowerInvariant()
@{ source=(Resolve-Path -LiteralPath $Scene).Path; source_sha256=$actualHash; recipe=(Resolve-Path -LiteralPath $Script).Path; recipe_snapshot=$recipeSnapshot; recipe_sha256=$recipeHash; output=$Out; tag=$Tag; wrapper_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant() } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $dispatch 'dispatch.json')
$names = @('LORD_R30_SCENE','LORD_R30_HASH','LORD_R30_RECIPE','LORD_R30_RECIPE_SNAPSHOT','LORD_R30_RECIPE_HASH')
$old = @{}
foreach ($name in $names) { $old[$name] = [Environment]::GetEnvironmentVariable($name,'Process') }
try {
    $env:LORD_R30_SCENE = (Resolve-Path -LiteralPath $Scene).Path
    $env:LORD_R30_HASH = $actualHash
    $env:LORD_R30_RECIPE = (Resolve-Path -LiteralPath $Script).Path
    $env:LORD_R30_RECIPE_SNAPSHOT = (Resolve-Path -LiteralPath $recipeSnapshot).Path
    $env:LORD_R30_RECIPE_HASH = $recipeHash
    & (Join-Path $lordRoot 'art/lord/animation_review/run_review.ps1') -Scene $Scene -Script (Join-Path $PSScriptRoot 'checked_entry.py') -Mode $Out -Tag $Tag
} finally {
    foreach ($name in $names) { [Environment]::SetEnvironmentVariable($name,$old[$name],'Process') }
}
