#requires -Version 7.0
[CmdletBinding()]
param()

# Source-only policy tests. Apply the proposed unified diff IN MEMORY, then
# extract function definitions only. Never execute the host body or Add-Type,
# launch a probe/worker, touch D: assets, or change the current locked host.
$ErrorActionPreference = 'Stop'
$setup = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$sourcePath = Join-Path $setup 'run_host.ps1'
$patchPath = Join-Path $PSScriptRoot 'PROPOSED_PS_CPU_DIAGNOSTIC_RENDER_ROLE.patch'
$metadata = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'PS_CPU_DIAGNOSTIC_RENDER_PATCH.json') -Raw | ConvertFrom-Json -AsHashtable

function TextSha([string]$Text) {
    $hash = [Security.Cryptography.SHA256]::Create()
    try { return [BitConverter]::ToString($hash.ComputeHash([Text.UTF8Encoding]::new($false).GetBytes($Text))).Replace('-', '').ToLowerInvariant() }
    finally { $hash.Dispose() }
}
function ApplyProposedDiff([string]$Before, [string]$Diff) {
    $lines = $Before.Split("`n")
    $patch = $Diff.Split("`n")
    $result = [Text.StringBuilder]::new()
    $cursor = 0; $index = 2
    while ($index -lt $patch.Count - 1) {
        if ($patch[$index] -notmatch '^@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@') { throw 'Unexpected proposed hunk' }
        $start = [int]$Matches[1] - 1
        if ($start -lt $cursor) { throw 'Overlapping proposed hunks' }
        while ($cursor -lt $start) { [void]$result.Append($lines[$cursor]).Append("`n"); $cursor++ }
        $index++
        while ($index -lt $patch.Count - 1 -and -not $patch[$index].StartsWith('@@ ')) {
            $line = $patch[$index]
            if ($line.Length -eq 0) { throw 'Missing diff line prefix' }
            $value = $line.Substring(1)
            switch ($line[0]) {
                ' ' { if ($lines[$cursor] -cne $value) { throw 'Proposed context differs' }; [void]$result.Append($value).Append("`n"); $cursor++ }
                '-' { if ($lines[$cursor] -cne $value) { throw 'Proposed removal differs' }; $cursor++ }
                '+' { [void]$result.Append($value).Append("`n") }
                default { throw 'Unexpected proposed diff operation' }
            }
            $index++
        }
    }
    while ($cursor -lt $lines.Count - 1) { [void]$result.Append($lines[$cursor]).Append("`n"); $cursor++ }
    return $result.ToString()
}

$currentSha = (Get-FileHash -LiteralPath $sourcePath -Algorithm SHA256).Hash.ToLowerInvariant()
$current = [IO.File]::ReadAllText($sourcePath)
$diff = [IO.File]::ReadAllText($patchPath)
if ((TextSha $diff) -cne $metadata.patch_sha256) { throw 'Proposed patch hash differs' }
if ($currentSha -ceq $metadata.before_sha256) { $proposed = ApplyProposedDiff $current $diff }
elseif ($currentSha -ceq $metadata.proposed_sha256) { $proposed = $current }
else { throw 'Current host is neither the exact base nor the exact proposed source' }
if ((TextSha $proposed) -cne $metadata.proposed_sha256) { throw 'In-memory proposed source hash differs' }

# Reuse the35-check baseline's synthetic descriptors and existing-role helpers.
. (Join-Path $setup 'test_host_contract.ps1') | Out-Null
$baselineCount = $checks.Count
$tokens = $null; $errors = $null
$ast = [Management.Automation.Language.Parser]::ParseInput($proposed, [ref]$tokens, [ref]$errors)
if ($errors.Count) { throw 'Proposed source has parser errors' }
foreach ($definition in @($ast.FindAll({ param($node) $node -is [Management.Automation.Language.FunctionDefinitionAst] }, $true))) {
    Invoke-Expression $definition.Extent.Text
}
$policyChecks = [Collections.Generic.List[string]]::new()
foreach ($case in @('natural', 'cancel', 'stale')) { ValidateSynthetic (Synthetic $true $case); $policyChecks.Add('proposed_fixture_' + $case) }
ValidateSynthetic (Synthetic $false); $policyChecks.Add('proposed_cpu_solve_role')
$auditAst = [Management.Automation.Language.Parser]::ParseFile((Join-Path $PSScriptRoot 'test_audit_role.ps1'), [ref]$tokens, [ref]$errors)
if ($errors.Count) { throw 'Audit descriptor harness has parser errors' }
$auditDefinition = $auditAst.Find({ param($node) $node -is [Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -ceq 'NewAudit' }, $true)
if ($null -eq $auditDefinition) { throw 'Existing audit descriptor is absent' }
Invoke-Expression $auditDefinition.Extent.Text
ValidateSynthetic (NewAudit); $policyChecks.Add('proposed_saved_audit_role')

function NewRender {
    $p = Synthetic $false; $m = $p.manifest
    $m.schema = 'lord_r43_cpu_cycles_diagnostic_render_9gib_launch/1'; $m.stage = 'CPU Cycles diagnostic render only'
    $m.rendering_authorized_by_this_packet = $true
    $m.blender_path = 'C:\R43-controlled-test-runtime\blender.exe'; $m.blender_sha256 = 'f' * 64
    $m.plan_path = Join-Path $repo '.codex-tmp\lord-greeting-preview-20261208\synthetic-plan.json'; $m.plan_sha256 = 'd' * 64
    $m.scene_path = 'D:\CodexArtBackups\lord-varangian\greeting_cape_r43\greeting_cape_r43_tailored2\Lord_R39_greeting_cape_r43_tailored2_Cape.blend'
    $m.scene_sha256 = '8e1960dc2c5a9082f4732444a6d16a108472dc0257c674a85c1a9fedc6381779'
    $m.render_grant = 'R43_CPU_RENDER_DIAGNOSTIC_20261208_1'; $m.work_seconds = 1200; $m.output_budget_bytes = 805306368
    $m.audit_receipt_path = 'D:\CodexArtWork\Lord_Greeting_Cape_R43\cloth_tailored_r2\saved_audit_20261208_1\RESULTS.json'
    $m.audit_receipt_sha256 = 'e7088b198af35579512ca2e07f1fbc29da578e2a7f55efef5aa8ecf2de8ec057'
    foreach ($pair in @(@($m.blender_path, $m.blender_sha256), @($m.plan_path, $m.plan_sha256), @($m.scene_path, $m.scene_sha256), @($m.audit_receipt_path, $m.audit_receipt_sha256))) {
        $m.input_files[$pair[0]] = $pair[1]
    }
    $renderRoot = Join-Path $repo 'art\lord\varangian_base\remaining_actions_r39\greeting_r42'
    $m.input_files[(Join-Path $renderRoot 'render.py')] = 'c3ec381486e3e8cc4bab8ddee35da582d6ae72fd84bce7876016b8d7d8212cea'
    $m.input_files[(Join-Path $renderRoot 'prepare_render.py')] = '773325b7f6a6fb43e1da0c7657c491ff25383e6228b0212da8370b6358ce79c7'
    $m.input_files[(Join-Path $PSScriptRoot 'cpu_render.py')] = 'de46b06cc1f8cf3af84d9583024b07c1d9e537c2b0768238141443f1b581e74b'
    $m.input_files[(Join-Path $PSScriptRoot 'cpu_render_v2.py')] = '74b15e92d9d64f04100159b9f3dbd97334ac49805972151df6c42e627970a2b7'
    $worker = Join-Path $PSScriptRoot 'cpu_render_diagnostic_v1.py'
    $m.input_files[$worker] = '8bf975903a0482c2778e826abf18c924eaf37207b6eb9cf91d31dcff4e9c6a11'
    $p.request.inputs = $m.input_files.Clone(); $p.request.command.exe = $m.blender_path
    $p.request.command.arguments = @('--factory-startup', '-b', $m.scene_path, '-t', '2', '--python-exit-code', '1', '--python',
        $worker, '--', '--plan', $m.plan_path, '--expected-plan-sha256', $m.plan_sha256, '--resource-grant', $m.render_grant)
    return $p
}
function RenderRefuses([string]$Label, [scriptblock]$Mutation) {
    $p = NewRender; & $Mutation $p; $p.request.inputs = $p.manifest.input_files.Clone()
    $rejected = $false; try { ValidateSynthetic $p } catch { $rejected = $true }
    if (-not $rejected) { throw ('Unsafe proposed render role accepted: ' + $Label) }
    $policyChecks.Add($Label)
}
ValidateSynthetic (NewRender); $policyChecks.Add('exact_render_role')
RenderRefuses 'render_wrong_executable' { param($p) $p.request.command.exe = $pythonPath }
RenderRefuses 'render_extra_gpu_argv' { param($p) $p.request.command.arguments += @('--cycles-device', 'CUDA') }
RenderRefuses 'render_plan_sha_mismatch' { param($p) $p.manifest.plan_sha256 = 'a' * 64 }
RenderRefuses 'render_wrong_grant' { param($p) $p.manifest.render_grant = 'R43_ENVELOPE_' + $nonce }
RenderRefuses 'render_work_seconds' { param($p) $p.manifest.work_seconds = 1201 }
RenderRefuses 'render_output_budget' { param($p) $p.manifest.output_budget_bytes = 805306369 }
RenderRefuses 'render_plan_outside_private' { param($p) $p.manifest.plan_path = 'C:\CodexArtReviews\forbidden.json' }
RenderRefuses 'render_scene_sha' { param($p) $p.manifest.scene_sha256 = 'a' * 64 }
RenderRefuses 'render_flag_false' { param($p) $p.manifest.rendering_authorized_by_this_packet = $false }
RenderRefuses 'render_wrong_stage' { param($p) $p.manifest.stage = 'CPU cloth solve only' }

function GoodRenderAuditReceipt {
    return @{status = 'REJECT: actual measured contact(s); no promotion';
        candidate_sha256 = '8e1960dc2c5a9082f4732444a6d16a108472dc0257c674a85c1a9fedc6381779';
        actual_saved_integer_contact_frames = 433; actual_self_frames = 433; raw_replay_half_and_integer_samples = 865;
        total_body_crossings = 294; total_nonadjacent_self_crossings = 1229}
}
ValidateDiagnosticRenderAuditReceipt (GoodRenderAuditReceipt) | Out-Null; $policyChecks.Add('exact_render_audit_pass_predicate')
foreach ($field in @('actual_saved_integer_contact_frames', 'actual_self_frames', 'raw_replay_half_and_integer_samples', 'total_body_crossings', 'total_nonadjacent_self_crossings')) {
    $r = GoodRenderAuditReceipt; $r[$field]++; $rejected = $false
    try { ValidateDiagnosticRenderAuditReceipt $r | Out-Null } catch { $rejected = $true }
    if (-not $rejected) { throw ('Unsafe audit predicate accepted: ' + $field) }
    $policyChecks.Add('audit_receipt_' + $field)
}
foreach ($field in @('status', 'candidate_sha256')) {
    $r = GoodRenderAuditReceipt; $r[$field] = 'wrong'; $rejected = $false
    try { ValidateDiagnosticRenderAuditReceipt $r | Out-Null } catch { $rejected = $true }
    if (-not $rejected) { throw ('Unsafe audit identity accepted: ' + $field) }
    $policyChecks.Add('audit_receipt_' + $field)
}
RenderRefuses 'diagnostic_production_PASS_role_forbidden' { param($p) $p.manifest.schema = 'lord_r43_cpu_cycles_render_9gib_launch/1' }
RenderRefuses 'diagnostic_other_receipt_hash_forbidden' { param($p) $p.manifest.audit_receipt_sha256 = 'f' * 64; $p.manifest.input_files[$p.manifest.audit_receipt_path] = $p.manifest.audit_receipt_sha256 }
$r = GoodRenderAuditReceipt
$r.status = 'PASS: actual saved scoped geometry; pixels/author pending'
$rejected = $false
try { ValidateDiagnosticRenderAuditReceipt $r | Out-Null } catch { $rejected = $true }
if (-not $rejected) { throw 'Diagnostic receipt gate accepted production PASS' }
$policyChecks.Add('diagnostic_PASS_receipt_forbidden')
if (-not $proposed.Contains('$exactChildWall = if ($renderRole) { 1500 } else { 1600 }')) { throw 'Verified role wall-binding source anchor differs' }
if ((Get-FileHash -LiteralPath $sourcePath -Algorithm SHA256).Hash.ToLowerInvariant() -cne $currentSha) { throw 'Locked source changed during pure tests' }
[ordered]@{status = 'PASS_PROPOSED_CPU_DIAGNOSTIC_RENDER_ROLE_POLICY_ONLY'; baseline_actual_source_checks = $baselineCount;
    proposed_policy_checks = @($policyChecks); proposed_sha256 = $metadata.proposed_sha256;
    parser_errors = 0; wall_binding_source_anchor_only = $true; current_source_unchanged = $true;
    AddType_calls = 0; worker_launches = 0; d_asset_reads = 0; source_native_body_executed = $false;
    scope = 'Pure proposed AST decisions and source-anchor check; no native render/guardian/Job/storage qualification.'} | ConvertTo-Json -Depth 5 -Compress
