#requires -Version 7.0
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Out)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$source=Join-Path $PSScriptRoot 'run_host.ps1'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($source,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'Parse error'}
$functions=@($ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst]},$true))
$requireText=($functions | Where-Object Name -eq 'Require').Extent.Text
$readText=($functions | Where-Object Name -eq 'ReadSmallJson').Extent.Text
Invoke-Expression $requireText
$clockLine='$retryClock = [Diagnostics.Stopwatch]::StartNew()'
$guard="            Require (`$retryClock.Elapsed.TotalMilliseconds -le 250) 'Dynamic JSON read exceeded250ms'"
if(-not $readText.Contains($clockLine) -or $readText.IndexOf($clockLine) -ne $readText.LastIndexOf($clockLine) -or
    -not $readText.Contains($guard)){throw 'Exact production clock/guard seam differs'}
$controlled=$readText.Replace($clockLine,'$retryClock = $script:ControlledClock')
$baseline=$controlled.Replace($guard + "`n",'')
if($baseline -eq $controlled){$baseline=$controlled.Replace($guard + "`r`n",'')}
if($baseline.Contains('Dynamic JSON read exceeded250ms')){throw 'Baseline guard removal failed'}
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..\..\..\..'))
$owned=Join-Path $repo '.codex-tmp\lord-greeting-preview-20261208'
$outPath=[IO.Path]::GetFullPath($Out)
if(-not $outPath.StartsWith($owned+'\',[StringComparison]::OrdinalIgnoreCase) -or [IO.Directory]::Exists($outPath)){throw 'Fresh owned output required'}
[void][IO.Directory]::CreateDirectory($outPath)
$path=Join-Path $outPath 'handshake.json'
[IO.File]::WriteAllText($path,'{"nonce":"n","utc_ms":1000}')
$rows=[Collections.Generic.List[object]]::new()
Invoke-Expression $baseline
$script:ControlledClock=@{Elapsed=@{TotalMilliseconds=260}}
$row=ReadSmallJson $path
if($row.utc_ms -ne 1000){throw 'Baseline payload changed'}
$rows.Add(@{case='BASELINE_ACCEPTS_CONTROLLED_LATE260MS_RED';accepted=$true})
Invoke-Expression $controlled
foreach($milliseconds in @(249,250,260)){
    $script:ControlledClock=@{Elapsed=@{TotalMilliseconds=$milliseconds}}
    $accepted=$false;$message=$null
    try{$row=ReadSmallJson $path;$accepted=$true}catch{$message=$_.Exception.Message}
    if($milliseconds -le 250){if(-not $accepted -or $row.utc_ms -ne 1000){throw 'On-time production read refused'}}
    else{if($accepted -or $message -notlike '*Dynamic JSON read exceeded250ms*'){throw 'Late successful read was not refused by its actual guard'}}
    # The real file stream must close even when the post-success guard rejects.
    $exclusive=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    $exclusive.Dispose()
    $rows.Add(@{case='PRODUCTION_POST_SUCCESS_BOUND';milliseconds=$milliseconds;accepted=$accepted;stream_closed=$true})
}
$receipt=@{schema='lord_r43_dynamic_read_success_deadline/1';status='PASS_CONTROLLED_CLOCK_ACTUAL_PRODUCTION_READ';
    source_sha256=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant();checks=@($rows);
    clock_injected=$true;actual_small_file_read=$true;worker_launches=0;AddType_calls=0;fixtures_run=0;
    scope='Actual production ReadSmallJson function with only its stopwatch creation replaced by a controlled clock. No host body, Job or Blender.'}
$result=Join-Path $outPath 'REGRESSION.json'
$receipt|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $result -Encoding utf8NoBOM
@{receipt=$result;sha256=(Get-FileHash -LiteralPath $result -Algorithm SHA256).Hash.ToLowerInvariant();status=$receipt.status}|ConvertTo-Json
