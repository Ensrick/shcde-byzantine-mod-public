$ErrorActionPreference = 'Stop'
$oldRoot = [IO.Path]::GetFullPath('D:\SHCDE_Art_Review\hospitaller-deep-thrust-r35-20261015')
$review = [IO.Path]::GetFullPath('C:\CodexArtReviews\hospitaller-thrust-r35')
$project = 'D:\CodexPreservedAssets\20261015\hospitaller-deep-thrust-r35-project'
$removed = @()
$manifest = Join-Path $project 'cleanup_manifest.json'
if (Test-Path -LiteralPath $manifest) { $removed = @((Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json).removed) }
$targets = @((Join-Path $oldRoot 'body_e_render'),(Join-Path $review 'body_t_render'))
foreach ($target in $targets) {
    $absolute = [IO.Path]::GetFullPath($target)
    if (-not ($absolute.StartsWith($oldRoot + '\',[StringComparison]::OrdinalIgnoreCase) -or $absolute.StartsWith($review + '\',[StringComparison]::OrdinalIgnoreCase))) { throw "Out-of-scope removal: $absolute" }
    if (-not (Test-Path -LiteralPath $absolute)) { continue }
    $files = @(Get-ChildItem -LiteralPath $absolute -Recurse -File)
    if (@($files | Where-Object {$_.Extension.ToLowerInvariant() -notin @('.png','.json')}).Count) { throw "Unexpected non-render file in $absolute" }
    foreach ($file in $files) { $removed += [ordered]@{path=$file.FullName;sha256=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant();bytes=$file.Length} }
    Remove-Item -LiteralPath $absolute -Recurse -Force
}
foreach ($root in @((Join-Path $oldRoot 'body_e_proof'),(Join-Path $review 'body_t_proof'))) {
    $absolute = [IO.Path]::GetFullPath($root)
    if (-not ($absolute.StartsWith($oldRoot + '\',[StringComparison]::OrdinalIgnoreCase) -or $absolute.StartsWith($review + '\',[StringComparison]::OrdinalIgnoreCase))) { throw 'Unexpected proof root' }
    if (-not (Test-Path -LiteralPath $absolute)) { continue }
    foreach ($file in @(Get-ChildItem -LiteralPath $absolute -Filter '*.png' -File -Recurse)) {
        $removed += [ordered]@{path=$file.FullName;sha256=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant();bytes=$file.Length}
        Remove-Item -LiteralPath $file.FullName -Force
    }
}
[ordered]@{utc=[DateTime]::UtcNow.ToString('o');scope='Reproducible full-frame render/composite intermediates only; editable scenes and frozen records preserved separately';removed=$removed} |
    ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $project 'cleanup_manifest.json') -Encoding utf8
Write-Output "Removed $($removed.Count) verified derived intermediates."
