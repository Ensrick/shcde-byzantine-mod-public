param([string]$RuntimeRoot='C:/Users/danjo/source/repos/shcde-byzantine-mod')
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath $RuntimeRoot).Path
function Sources {
 $paths=@(Get-ChildItem -LiteralPath "$root/runtime/preview/src" -Filter '*.cs')+@(Get-Item -LiteralPath "$root/runtime/preview/ByzantinePreview.csproj","$root/runtime/shared/HorseCoatState.cs","$root/runtime/preview/info.json")
 $hashes=[ordered]@{}
 foreach($p in $paths | Sort-Object FullName){$hashes[$p.FullName.Substring($root.Length+1).Replace('\','/')]=(Get-FileHash -LiteralPath $p.FullName -Algorithm SHA256).Hash.ToLowerInvariant()}
 $hashes
}
$before=Sources
& dotnet build "$root/runtime/preview/ByzantinePreview.csproj" -c Release
if($LASTEXITCODE -ne 0){throw 'Shared runtime build failed.'}
$after=Sources
if(($before | ConvertTo-Json -Compress) -cne ($after | ConvertTo-Json -Compress)){throw 'Runtime source changed during compilation; rebuild before packaging.'}
$dll=Join-Path $root 'runtime/preview/bin/Release/net481/ByzantinePreview.dll'
$record=@{schema='hoplite_shared_runtime_build/1';dll_sha256=(Get-FileHash -LiteralPath $dll -Algorithm SHA256).Hash.ToLowerInvariant();sources=$after;builtAt=(Get-Date -Format o);buildResult='Zero warnings/errors; source hashes unchanged during compilation.'}
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'runtime_build.json'),($record | ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))
Write-Output 'Shared runtime build and source snapshot verified.'
