# Guard for full preview installs: a Lord/Border Rider update must not silently undo
# Hoplite art already installed through the narrower art-only installer.
function Assert-HopliteArtPreserved($Plan, $Previous, [string]$Target, [bool]$AllowChange) {
    if (-not (Test-Path -LiteralPath $Target -PathType Container)) {
        if ($Previous -and $Previous.installed) {
            throw 'The preview receipt claims an installed plugin, but its folder is missing; refusing an unverified full install.'
        }
        return
    }
    if (-not $Previous -or -not $Previous.installed -or -not $Previous.files) {
        throw 'An existing ByzantinePreview folder has no complete install receipt; refusing to replace unverified Hoplite art.'
    }
    $prefix = 'units\Hoplite\'
    $receiptFiles = @($Previous.files | Where-Object {
        $_.path.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)
    })
    if ($receiptFiles.Count -eq 0) {
        throw 'The existing preview receipt lists no Hoplite art; refusing an unverified full install.'
    }
    $planFiles = @($Plan | Where-Object {
        $_.path.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)
    })
    $known = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
    $planned = @{}
    foreach ($item in $planFiles) {
        if ($planned.ContainsKey($item.path)) { throw "Duplicate Hoplite plan entry: $($item.path)" }
        $planned[$item.path] = $item
    }
    $changes = New-Object System.Collections.Generic.List[string]
    foreach ($item in $receiptFiles) {
        if (-not $known.Add($item.path)) { throw "Duplicate Hoplite receipt entry: $($item.path)" }
        $path = Join-Path $Target $item.path
        if (-not (Test-Path -LiteralPath $path -PathType Leaf) -or (Get-Sha $path) -cne $item.sha256) {
            throw "Installed Hoplite art differs from its receipt: $($item.path). Reconcile or roll back before a full install."
        }
        if (-not $planned.ContainsKey($item.path)) {
            $changes.Add("remove $($item.path)")
        } elseif ($planned[$item.path].sha256 -cne $item.sha256) {
            $changes.Add("replace $($item.path)")
        }
    }
    foreach ($item in $planFiles) {
        if (-not $known.Contains($item.path)) { $changes.Add("add $($item.path)") }
    }
    $hopliteFolder = Join-Path $Target 'units\Hoplite'
    if (Test-Path -LiteralPath $hopliteFolder -PathType Container) {
        foreach ($file in (Get-ChildItem -LiteralPath $hopliteFolder -Recurse -File -Force)) {
            $relative = $file.FullName.Substring($Target.Length + 1)
            if (-not $known.Contains($relative)) {
                throw "Unreceipted Hoplite art is installed: $relative. Refusing a full install."
            }
        }
    }
    if ($changes.Count -gt 0 -and -not $AllowChange) {
        $shown = @($changes | Select-Object -First 8) -join '; '
        if ($changes.Count -gt 8) { $shown += "; and $($changes.Count - 8) more" }
        throw "Full install would change installed Hoplite art ($shown). Use install_hoplite_art.ps1 for a reviewed Hoplite swap, or pass -AllowHopliteArtChange to deliberately add/replace/remove it. The game was not touched."
    }
    if ($changes.Count -gt 0) {
        Write-Warning "Explicit Hoplite art change requested: $($changes.Count) installed file(s) will be added, replaced or removed."
    }
}
