$ErrorActionPreference = 'Stop'
$original = [IO.Path]::GetFullPath('D:\SHCDE_Art_Review\hospitaller-deep-thrust-r35-20261015')
$preserved = [IO.Path]::GetFullPath('D:\CodexPreservedAssets\20261015\hospitaller-deep-thrust-r35-project')
if ($original -ne 'D:\SHCDE_Art_Review\hospitaller-deep-thrust-r35-20261015' -or $preserved -ne 'D:\CodexPreservedAssets\20261015\hospitaller-deep-thrust-r35-project') { throw 'Unexpected owned roots' }
New-Item -ItemType Directory -Path $preserved -Force | Out-Null
$media = @('.png','.jpg','.jpeg','.gif','.webp','.mp4')
$records = @()
foreach ($file in @(Get-ChildItem -LiteralPath $original -File -Recurse)) {
    if ($file.Extension.ToLowerInvariant() -in $media) { continue }
    $source = [IO.Path]::GetFullPath($file.FullName)
    if (-not $source.StartsWith($original + '\',[StringComparison]::OrdinalIgnoreCase)) { throw "Out-of-scope source: $source" }
    $relative = $source.Substring($original.Length + 1)
    $target = [IO.Path]::GetFullPath((Join-Path $preserved $relative))
    if (-not $target.StartsWith($preserved + '\',[StringComparison]::OrdinalIgnoreCase)) { throw "Out-of-scope target: $target" }
    $hash = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
    New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force | Out-Null
    if (Test-Path -LiteralPath $target) { throw "Preserved target already exists: $target" }
    Move-Item -LiteralPath $source -Destination $target
    if ((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash) { throw "Move hash mismatch: $target" }
    $records += [ordered]@{original=$source;preserved=$target;sha256=$hash;bytes=$file.Length}
}
[ordered]@{utc=[DateTime]::UtcNow.ToString('o');scope='Owned editable scenes, frozen recipes and source/evidence records only; no original assets deleted';files=$records} |
    ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $preserved 'source_map.json') -Encoding utf8
Write-Output "Preserved $($records.Count) owned project files with SHA256 readback."
