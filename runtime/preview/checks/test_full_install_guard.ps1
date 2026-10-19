<# Offline fixture for the full install's Hoplite preservation guard. Never touches game files. #>
$ErrorActionPreference = 'Stop'
$preview = Split-Path $PSScriptRoot -Parent
. (Join-Path $preview 'common.ps1')
. (Join-Path $preview 'install_guard.ps1')
$outRoot = [IO.Path]::GetFullPath((Join-Path $preview 'out'))
$root = [IO.Path]::GetFullPath((Join-Path $outRoot 'full-install-guard-test'))
if (-not $root.StartsWith($outRoot + [IO.Path]::DirectorySeparatorChar,
    [StringComparison]::OrdinalIgnoreCase)) { throw 'Unsafe fixture path.' }
if (Test-Path -LiteralPath $root) { throw "Fixture already exists: $root" }
function Expect-Blocked([scriptblock]$action, [string]$fragment) {
    $failure = $null
    try { & $action } catch { $failure = $_ }
    if ($null -eq $failure) { throw "Expected guard refusal: $fragment" }
    if ($failure.Exception.Message -notlike "*$fragment*") { throw $failure }
}
try {
    $target = Join-Path $root 'ByzantinePreview'
    $main = 'units\Hoplite\body_pikeman\page0.png'
    $alert = 'units\Hoplite\body_pikeman_alert\page0.png'
    foreach ($relative in @($main, $alert)) {
        $path = Join-Path $target $relative
        New-Item -ItemType Directory -Path (Split-Path $path -Parent) -Force | Out-Null
        [IO.File]::WriteAllText($path, $relative)
    }
    $receipt = [pscustomobject]@{ installed = $true; files = @(
        [pscustomobject]@{ path = $main; sha256 = Get-Sha (Join-Path $target $main) },
        [pscustomobject]@{ path = $alert; sha256 = Get-Sha (Join-Path $target $alert) }
    ) }
    $plan = @($receipt.files | ForEach-Object {
        [pscustomobject]@{ path = $_.path; sha256 = $_.sha256 }
    })
    Assert-HopliteArtPreserved $plan $receipt $target $false
    Expect-Blocked { Assert-HopliteArtPreserved @($plan[0]) $receipt $target $false } 'remove'
    $added = @($plan) + [pscustomobject]@{
        path = 'units\Hoplite\body_pikeman_ladder\page0.dds'; sha256 = ('A' * 64)
    }
    Expect-Blocked { Assert-HopliteArtPreserved $added $receipt $target $false } 'add units\Hoplite'
    Assert-HopliteArtPreserved $added $receipt $target $true
    $changed = @($plan | ForEach-Object { [pscustomobject]@{ path = $_.path; sha256 = $_.sha256 } })
    $changed[0].sha256 = 'DIFFERENT'
    Expect-Blocked { Assert-HopliteArtPreserved $changed $receipt $target $false } 'replace'
    Assert-HopliteArtPreserved $changed $receipt $target $true
    [IO.File]::WriteAllText((Join-Path $target $main), 'unreceipted drift')
    Expect-Blocked { Assert-HopliteArtPreserved $plan $receipt $target $true } 'differs from its receipt'
    [IO.File]::WriteAllText((Join-Path $target $main), $main)
    $extra = Join-Path $target 'units\Hoplite\body_pikeman\extra.png'
    [IO.File]::WriteAllText($extra, 'unknown')
    Expect-Blocked { Assert-HopliteArtPreserved $plan $receipt $target $true } 'Unreceipted Hoplite art'
    Write-Host 'Full-install Hoplite preservation guard: matching, removal, addition, replacement, explicit override, drift, and extra-file checks passed.'
}
finally {
    if (Test-Path -LiteralPath $root) {
        $resolved = [IO.Path]::GetFullPath($root)
        if (-not $resolved.StartsWith($outRoot + [IO.Path]::DirectorySeparatorChar,
            [StringComparison]::OrdinalIgnoreCase)) { throw 'Unsafe fixture cleanup path.' }
        Remove-Item -LiteralPath $resolved -Recurse -Force
    }
}
