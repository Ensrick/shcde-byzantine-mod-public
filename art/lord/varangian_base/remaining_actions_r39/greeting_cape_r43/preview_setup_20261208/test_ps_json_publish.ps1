#requires -Version 7.0
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Out)

# Actual production Publish functions, extracted without executing either host
# body. No Add-Type, process, native Job, fixture or Blender is started.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..\..\..\..'))
$owned = Join-Path $repo '.codex-tmp\lord-greeting-preview-20261208'
$outRoot = [IO.Path]::GetFullPath($Out)
if (-not $outRoot.StartsWith($owned + '\', [StringComparison]::OrdinalIgnoreCase) -or
    [IO.Directory]::Exists($outRoot)) { throw 'Fresh explicit owned test output required' }
[void][IO.Directory]::CreateDirectory($outRoot)
$old = Join-Path $PSScriptRoot 'failed_natural1_sources\run_host.ps1'
$new = Join-Path $PSScriptRoot 'run_host.ps1'
if ((Get-FileHash -LiteralPath $old -Algorithm SHA256).Hash.ToLowerInvariant() -ne
    '82a684c6f5904fd0c0b437766548bcd0cac0ef8405b262af8698b5df9403ffd3') { throw 'Failed baseline changed' }
$rows = [Collections.Generic.List[object]]::new()
foreach ($case in @(@{label='OLD_MOVE_ON_OPEN_DESTINATION_RED'; source=$old; expectFailure=$true},
                     @{label='NEW_REPLACE_ON_OPEN_DESTINATION_GREEN'; source=$new; expectFailure=$false})) {
    & {
        param($case)
        $tokens = $null; $errors = $null
        $ast = [Management.Automation.Language.Parser]::ParseFile($case.source,[ref]$tokens,[ref]$errors)
        if ($errors.Count) { throw 'Source parser error' }
        foreach ($fn in $ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst]},$true)) {
            Invoke-Expression $fn.Extent.Text
        }
        $outPath = Join-Path $outRoot $case.label
        [void][IO.Directory]::CreateDirectory($outPath)
        $nonce = 'a' * 32
        $request = @{fixture=$true}
        $path = Join-Path $outPath 'HOST_HEARTBEAT.json'
        [IO.File]::WriteAllText($path, '{"version":0}', [Text.UTF8Encoding]::new($false))
        $held = [IO.File]::Open($path, [IO.FileMode]::Open, [IO.FileAccess]::Read,
            [IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete)
        $failure = $null; $nativeCode = $null
        try {
            try { Publish 'HOST_HEARTBEAT.json' ([ordered]@{version=1}) }
            catch {
                $failure = $_.Exception.ToString()
                $native = $_.Exception
                while ($null -ne $native.InnerException) { $native = $native.InnerException }
                $nativeCode = $native.HResult -band 0xffff
            }
            if ($case.expectFailure) {
                if ($null -eq $failure) { throw 'Old held-destination writer unexpectedly passed' }
            }
            else {
                if ($null -ne $failure) { throw $failure }
                $actual = ConvertFrom-Json -InputObject ([IO.File]::ReadAllText($path)) -AsHashtable
                if ($actual.version -ne 1 -or $actual.nonce -cne $nonce) { throw 'New publication differs' }
            }
        }
        finally { $held.Dispose() }
        $rows.Add(@{case=$case.label; native_error=$nativeCode; source_sha256=
            (Get-FileHash -LiteralPath $case.source -Algorithm SHA256).Hash.ToLowerInvariant()})
    } $case
}
$receipt = [ordered]@{schema='lord_r43_ps_json_publish_file_regression/1'; status='PASS_ACTUAL_PRODUCTION_FILE_PUBLISH_ONLY';
    checks=@($rows); host_body_executed=$false; AddType_calls=0; worker_launches=0; fixtures_run=0;
    scope='Extracted actual PowerShell Publish with a held shared-delete reader. No Job, guardian, actor or cloth qualification.'}
$result = Join-Path $outRoot 'REGRESSION.json'
$receipt | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $result -Encoding utf8NoBOM
[ordered]@{receipt=$result; sha256=(Get-FileHash -LiteralPath $result -Algorithm SHA256).Hash.ToLowerInvariant(); status=$receipt.status} |
    ConvertTo-Json -Depth 4
