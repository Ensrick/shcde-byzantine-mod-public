param([Parameter(Mandatory=$true)][ValidateSet('C','D')][string]$Batch, [switch]$VerifyOnly)
$ErrorActionPreference = 'Stop'
$auditDir = $PSScriptRoot
$repoRoot = [IO.Path]::GetFullPath((Join-Path $auditDir '../../..'))
$tempRoot = [IO.Path]::GetFullPath($env:TEMP)
$artRoot = 'D:\CodexArtReviews'
$plan = Get-Content -LiteralPath (Join-Path $auditDir ($Batch + '_plan.json')) -Raw | ConvertFrom-Json -AsHashtable
$roots = @($plan.roots | ForEach-Object {[IO.Path]::GetFullPath($_)})
$rootSet = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
foreach ($r in $roots) {$null = $rootSet.Add($r)}
$checkedParents = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
$pathsFile = Join-Path $auditDir ($Batch + '_files.jsonl')
$resultFile = Join-Path $auditDir ($Batch + '_removed.jsonl')
$failFile = Join-Path $auditDir ($Batch + '_failures.jsonl')
$deletedCount = 0; [long]$deletedBytes = 0; $skippedCount = 0
function Assert-Boundary([string]$path) {
    $absolute = [IO.Path]::GetFullPath($path)
    $allowed = if ($Batch -eq 'C') { @($repoRoot, $tempRoot) } else { @($artRoot) }
    if (-not (@($allowed | Where-Object {$absolute.StartsWith($_ + '\', [StringComparison]::OrdinalIgnoreCase)}).Count)) {throw "Outside batch boundary: $absolute"}
    if (-not (@($roots | Where-Object {$absolute -eq $_ -or $absolute.StartsWith($_ + '\', [StringComparison]::OrdinalIgnoreCase)}).Count)) {throw "Outside verified roots: $absolute"}
    $node = $absolute
    while ($node) {
        if ([IO.File]::Exists($node) -or [IO.Directory]::Exists($node)) {
            if (([IO.File]::GetAttributes($node) -band [IO.FileAttributes]::ReparsePoint) -ne 0) {throw "Reparse point: $node"}
        }
        $node = [IO.Path]::GetDirectoryName($node)
    }
    return $absolute
}
# Preflight every target root before deleting any file. Never recursively remove a directory.
foreach ($r in $roots) { $null = Assert-Boundary $r }
if ($VerifyOnly) {
    @{batch=$Batch;state='PREFLIGHT_PASSED';roots=$roots.Count;files=$plan.files;writes=0} | ConvertTo-Json -Compress
    return
}
$writer = [IO.StreamWriter]::new($resultFile, $true, [Text.UTF8Encoding]::new($false))
$failure = [IO.StreamWriter]::new($failFile, $true, [Text.UTF8Encoding]::new($false))
try {
    foreach ($line in [IO.File]::ReadLines($pathsFile)) {
        $row = $line | ConvertFrom-Json
        $path = [string]$row[0]
        try {
            # Validated roots are immutable, exact untracked historical scopes; validate each leaf and its metadata again.
            $absolute = [IO.Path]::GetFullPath($path)
            $scope = [IO.Path]::GetFullPath([string]$row[4])
            if (-not $rootSet.Contains($scope) -or -not ($absolute -eq $scope -or $absolute.StartsWith($scope + '\', [StringComparison]::OrdinalIgnoreCase))) {throw 'Leaf escaped verified roots'}
            $parent = [IO.Path]::GetDirectoryName($absolute)
            if (-not $checkedParents.Contains($parent)) {
                $node = $parent
                while ($node -and $node.Length -ge $scope.Length) {
                    if (([IO.File]::GetAttributes($node) -band [IO.FileAttributes]::ReparsePoint) -ne 0) {throw "Parent is a reparse point: $node"}
                    $node = [IO.Path]::GetDirectoryName($node)
                }
                $null = $checkedParents.Add($parent)
            }
            if (-not [IO.File]::Exists($absolute)) {$skippedCount++; continue}
            $info = [IO.FileInfo]::new($absolute)
            if (($info.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {throw 'Leaf is a reparse point'}
            if ($info.Length -ne [long]$row[1]) {throw 'File size changed after audit'}
            # Python nanoseconds and Windows 100ns ticks share a Unix epoch after conversion.
            $expectedTicks = [long]([decimal]$row[2] / 100) + 621355968000000000
            if ([math]::Abs($info.LastWriteTimeUtc.Ticks - $expectedTicks) -gt 1) {throw 'File mtime changed after audit'}
            [IO.File]::Delete($absolute)
            $writer.WriteLine($line)
            $deletedCount++; $deletedBytes += [long]$row[1]
            if (($deletedCount % 10000) -eq 0) {$writer.Flush(); Write-Output "Removed $deletedCount files, $([math]::Round($deletedBytes/1GB,3)) GiB"}
        } catch {
            $failure.WriteLine((@{path=$path;reason=$_.Exception.Message}|ConvertTo-Json -Compress))
            $skippedCount++
        }
    }
} finally {$writer.Dispose(); $failure.Dispose()}
$receipt = @{batch=$Batch;state='REMOVED_VERIFIED_FILES';deletedFiles=$deletedCount;deletedBytes=$deletedBytes;deletedGiB=[math]::Round($deletedBytes/1GB,3);skipped=$skippedCount;completedUtc=[DateTime]::UtcNow.ToString('o');directoriesRecursivelyDeleted=0}
$receipt | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $auditDir ($Batch + '_receipt.json')) -Encoding utf8
$receipt | ConvertTo-Json -Compress
