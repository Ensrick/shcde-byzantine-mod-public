#requires -Version 7.0
[CmdletBinding()]
param([string]$Source = (Join-Path $PSScriptRoot 'run_host.ps1'))

# Extract actual production function definitions only. Never execute the host's
# script body, Add-Type, HiddenDesktopProcess.Start, a worker or a native API.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$tokens = $null; $parseErrors = $null
$syntax = [Management.Automation.Language.Parser]::ParseFile($Source, [ref]$tokens, [ref]$parseErrors)
if ($parseErrors.Count) { throw 'Production host has parser errors' }
$definitions = @($syntax.FindAll({ param($node)
    $node -is [Management.Automation.Language.FunctionDefinitionAst]
}, $true))
foreach ($function in $definitions) { Invoke-Expression $function.Extent.Text }
if (-not (Get-Command ValidateAllowedRequest -CommandType Function -ErrorAction SilentlyContinue)) {
    throw 'Production command receiver guard is absent'
}

$repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..\..\..\..'))
$hostPath = Join-Path $PSScriptRoot 'run_host.ps1'
$pythonPath = 'C:\R43-controlled-test-runtime\python.exe'
$pwshPath = 'C:\R43-controlled-test-runtime\pwsh.exe'
$nonce = 'a' * 32
$checks = [Collections.Generic.List[string]]::new()

function Synthetic([bool]$Fixture = $true, [string]$Case = 'natural') {
    $files = @{}
    foreach ($name in @('envelope.py', 'run_host.ps1', 'tiny_fixture.py')) {
        $files[(Join-Path $PSScriptRoot $name)] = 'a' * 64
    }
    $hidden = Join-Path $repo 'tools\selftest\HiddenDesktopProcess.cs'
    $probe = Join-Path $repo 'runtime\cataphract-export-speed-20261029\system_probe.py'
    $files[$hidden] = '62bac34b9e02f14ce3c706d88d02698a53b064e7a92898eb3c58ebe6f1e88408'
    $files[$probe] = 'e230b8129d2e7c9284bfd61ff98996888238aaa7f6a01cda46f9939b0af97098'
    $files[$pythonPath] = 'b' * 64; $files[$pwshPath] = 'c' * 64
    $manifest = @{schema='lord_r43_tiny_fixture_launch/1'; input_files=$files;
        python_path=$pythonPath; pwsh_path=$pwshPath; output_root='C:\R43-controlled-test-output';
        scope_process_minimum=341; stage='tiny lifecycle fixture only';
        rendering_authorized_by_this_packet=$false}
    $out = 'C:\R43-controlled-test-output\fresh'
    $arguments = @('-I', '-B', (Join-Path $PSScriptRoot 'tiny_fixture.py'), '--out',
        (Join-Path $out 'fixture'), '--nonce', $nonce, '--case', $Case)
    if (-not $Fixture) {
        $freeze = 'D:\CodexArtWork\Lord_Greeting_Cape_R43\cloth_tailored_r2\FREEZE.json'
        $legacy = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\retry_quiet_capacity.py'))
        $cpu = Join-Path $PSScriptRoot 'cpu_cloth_dispatch.py'
        $files[$freeze] = '355717075d1d51616560f67a4298c6b822838e0e68c052c8dc6fd906cb977372'
        $files[$legacy] = '1798fec6de14c89cdb1057d5c39a45048c97f3c1aac0cbebe7cac8f887c6cd30'
        $files[$cpu] = '768f71618552110d53e9562707c878d0dcdfd16405936b51ce86dbb85a8c9cf6'
        $manifest.schema = 'lord_r43_cpu_cloth_9gib_launch/1'; $manifest.stage = 'CPU cloth solve only'
        $manifest.freeze_path = $freeze; $manifest.freeze_sha256 = $files[$freeze]
        $arguments = @('-I', '-B', $cpu, '--freeze', $freeze, '--stage', 'solve',
            '--resource-grant', ('R43_ENVELOPE_' + $nonce))
    }
    $request = @{schema='lord_r43_ps_host/1'; fixture=$Fixture; fixture_case=$(if ($Fixture) {$Case} else {$null});
        nonce=$nonce; out=$out; inputs=$files.Clone(); hidden_desktop_source=$hidden; pwsh_path=$pwshPath;
        manifest_path='C:\R43-controlled-test-runtime\manifest.json'; manifest_sha256=('d' * 64);
        command=@{exe=$pythonPath; cwd=$repo; arguments=$arguments}}
    return @{request=$request; manifest=$manifest}
}

function ValidateSynthetic([Collections.IDictionary]$Pair) {
    ValidateAllowedRequest $Pair.request $Pair.manifest $hostPath $repo $pwshPath | Out-Null
}

function Refuses([string]$Label, [scriptblock]$Mutation, [bool]$Fixture = $true) {
    $pair = Synthetic $Fixture
    & $Mutation $pair
    $refused = $false
    try { ValidateSynthetic $pair } catch { $refused = $true }
    if (-not $refused) { throw ('Unsafe command accepted: ' + $Label) }
    $checks.Add($Label)
}

foreach ($case in @('natural', 'cancel', 'stale')) {
    ValidateSynthetic (Synthetic $true $case)
    $checks.Add('exact_fixture_' + $case)
}
ValidateSynthetic (Synthetic $false)
$checks.Add('exact_real_command_structure_only')
Refuses 'fixture_blender_executable' {param($p) $p.request.command.exe='C:\forbidden\blender.exe'}
Refuses 'fixture_arbitrary_script' {param($p) $p.request.command.arguments[2]='C:\forbidden\worker.py'}
Refuses 'fixture_changed_arguments' {param($p) $p.request.command.arguments[-1]='solve'}
Refuses 'fixture_changed_cwd' {param($p) $p.request.command.cwd='C:\forbidden'}
Refuses 'unbound_python_executable' {param($p) $p.manifest.input_files.Remove($pythonPath); $p.request.inputs.Remove($pythonPath)}
Refuses 'request_manifest_pin_divergence' {param($p) $p.request.inputs[$pythonPath]='e' * 64}
Refuses 'dated_scope340' {param($p) $p.manifest.scope_process_minimum=340}
Refuses 'fixture_role_flip' {param($p) $p.request.fixture=$false}
Refuses 'render_role' {param($p) $p.manifest.rendering_authorized_by_this_packet=$true}
Refuses 'real_changed_freeze' {param($p) $p.manifest.freeze_path='D:\forbidden\FREEZE.json'} $false
Refuses 'real_changed_stage' {param($p) $p.request.command.arguments[6]='prepare'} $false
Refuses 'old_16gib_command_not_current_role' {param($p)
    $p.request.command.arguments[2]=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\retry_quiet_capacity.py'))
} $false

function FreshGrant {
    return @{nonce=$nonce; utc_ms=[long]1000; ticket=('b' * 32); packet_sha256=('c' * 64);
        eligible=$true; sample=@{schema='cat-native-memory-probe/1'; availablePhysical=[long]9GB;
            processAvailableCommit=[long]16GB; systemAvailableCommit=[long]16GB;
            scopeProcessCount=455; querySeconds=[double]0.01; monotonicSeconds=[double]100.0};
        census=@{count=455; blenders=@()}}
}
function ValidateGrant([Collections.IDictionary]$Grant, [long]$Now = 1100) {
    ValidateAdmissionGrant $Grant ('b' * 32) ('c' * 64) $nonce 341 $Now | Out-Null
}
function GrantRefuses([string]$Label, [scriptblock]$Mutation) {
    $grant = FreshGrant
    & $Mutation $grant
    $refused = $false
    try { ValidateGrant $grant } catch { $refused = $true }
    if (-not $refused) { throw ('Unsafe fresh grant accepted: ' + $Label) }
    $checks.Add($Label)
}
ValidateGrant (FreshGrant)
$checks.Add('fresh_exact9_16_16_grant')
GrantRefuses 'fresh_physical_below9' {param($g) $g.sample.availablePhysical--}
GrantRefuses 'fresh_process_commit_below16' {param($g) $g.sample.processAvailableCommit--}
GrantRefuses 'fresh_system_commit_below16' {param($g) $g.sample.systemAvailableCommit--}
GrantRefuses 'fresh_wrong_ticket' {param($g) $g.ticket='wrong'}
GrantRefuses 'fresh_wrong_nonce' {param($g) $g.nonce='wrong'}
GrantRefuses 'fresh_stale_over1s' {param($g) $g.utc_ms=[long]99}
GrantRefuses 'fresh_future_stamp' {param($g) $g.utc_ms=[long]1101}
GrantRefuses 'fresh_scope340' {param($g) $g.sample.scopeProcessCount=340; $g.census.count=340}
GrantRefuses 'fresh_unknown_commit' {param($g) $g.sample.processAvailableCommit=$null}
GrantRefuses 'fresh_other_blender' {param($g) $g.census.blenders=@(@{pid=1;exe='blender.exe'})}
GrantRefuses 'fresh_slow_query' {param($g) $g.sample.querySeconds=[double]0.501}
GrantRefuses 'fresh_negative_decision' {param($g) $g.eligible=$false}
GrantRefuses 'fresh_array_nonce' {param($g) $g.nonce=@($nonce)}
GrantRefuses 'fresh_array_ticket' {param($g) $g.ticket=@('b' * 32)}
GrantRefuses 'fresh_array_packet' {param($g) $g.packet_sha256=@('c' * 64)}
GrantRefuses 'fresh_array_schema' {param($g) $g.sample.schema=@('cat-native-memory-probe/1')}
GrantRefuses 'fresh_null_sample_clock' {param($g) $g.sample.monotonicSeconds=$null}
GrantRefuses 'fresh_string_sample_clock' {param($g) $g.sample.monotonicSeconds='100'}

$old = Join-Path $PSScriptRoot 'refused_v1_sources\run_host.ps1'
$oldGuardAbsent = [IO.File]::Exists($old) -and -not ([IO.File]::ReadAllText($old).Contains('function ValidateAllowedRequest'))
[ordered]@{status='PASS_PURE_PRODUCTION_RECEIVER_CONTRACT_ONLY'; checks=@($checks);
    source_sha256=(Get-FileHash -LiteralPath $Source -Algorithm SHA256).Hash.ToLowerInvariant();
    old_source_guard_absent=$oldGuardAbsent; old_runtime_bypass_executed=$false;
    worker_launches=0; AddType_calls=0; fixtures_run=0; source_native_body_executed=$false;
    scope='Actual production validation function with controlled in-memory descriptors. File pins, native Job, guardian and real admission remain separately unqualified.'} | ConvertTo-Json -Depth 6
