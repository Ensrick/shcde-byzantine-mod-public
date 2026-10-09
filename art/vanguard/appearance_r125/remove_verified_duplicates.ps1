$ErrorActionPreference = 'Stop'
$reportPath = 'C:\CodexArtReviews\vanguard-r125\cleanup_plan.json'
$plan = Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json
$expectedRoot = 'D:\Codex-art-work\shcde-byzantine-mod\vanguard-game-r123'
if ([IO.Path]::GetFullPath($plan.allowedRoot) -ne $expectedRoot) { throw 'Unexpected root' }
$allowedNames = @('staged-plugin-1791498429954090300', 'staged-plugin-1791498470991829900', 'offline-staged-plugin')
foreach ($target in $plan.targets) {
    $absolute = [IO.Path]::GetFullPath($target)
    if (-not $absolute.StartsWith($expectedRoot + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Target escaped root' }
    if ([IO.Path]::GetFileName($absolute) -notin $allowedNames) { throw 'Unexpected staging directory' }
    if ((Get-Item -LiteralPath $absolute).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Linked target refused' }
}
# Validate every retained original and target before the first deletion.
$retainedChecked = @{}
foreach ($row in $plan.verifiedDuplicates) {
    $absolute = [IO.Path]::GetFullPath($row.path)
    if ($row.target -notin $plan.targets -or -not $absolute.StartsWith($row.target + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'File escaped approved staging scope' }
    if ((Get-Item -LiteralPath $absolute).Length -ne $row.bytes) { throw 'Target size changed' }
    if ((Get-FileHash -LiteralPath $absolute -Algorithm SHA256).Hash -ne $row.sha256) { throw 'Target bytes changed' }
    if (-not $retainedChecked.ContainsKey($row.retained)) {
        if ((Get-FileHash -LiteralPath $row.retained -Algorithm SHA256).Hash -ne $row.sha256) { throw 'Retained copy changed' }
        $retainedChecked[$row.retained] = $row.sha256
    }
}
$receiptPath = 'C:\CodexArtReviews\vanguard-r125\cleanup_receipt.json'
$receipt = @{ authorization = $plan.authorization; startedAt = [DateTime]::UtcNow.ToString('o'); removed = @(); removedBytes = 0; unmatchedFilesKept = $plan.notVerifiedKept; recursiveDeletionUsed = $false }
foreach ($row in $plan.verifiedDuplicates) {
    Remove-Item -LiteralPath $row.path -Force
    $receipt.removed += $row
    $receipt.removedBytes += $row.bytes
    $receipt | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $receiptPath
}
# Remove only individually verified empty folders. No recursive delete.
foreach ($target in $plan.targets) {
    $directories = @(Get-ChildItem -LiteralPath $target -Directory -Recurse | Sort-Object { $_.FullName.Length } -Descending)
    foreach ($directory in $directories) {
        if (@(Get-ChildItem -LiteralPath $directory.FullName -Force).Count -eq 0) { Remove-Item -LiteralPath $directory.FullName }
    }
    if (@(Get-ChildItem -LiteralPath $target -Force).Count -eq 0) { Remove-Item -LiteralPath $target }
}
$receipt.finishedAt = [DateTime]::UtcNow.ToString('o')
$receipt | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $receiptPath
Write-Output ('Removed {0} verified duplicate files; {1:N0} bytes. Kept {2} unmatched files.' -f $receipt.removed.Count, $receipt.removedBytes, $plan.notVerifiedKept.Count)
