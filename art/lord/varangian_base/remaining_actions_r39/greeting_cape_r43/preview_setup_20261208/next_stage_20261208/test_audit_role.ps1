#requires -Version 7.0
[CmdletBinding()]
param()

# Persisted from the executed ten-check audit-role harness. The setup path is
# derived here instead of the invocation's machine-specific absolute path.
# The existing test_host_contract.ps1 dependency first runs its35 baseline
# checks and extracts actual production function definitions through the AST.
# This harness then uses those functions with synthetic in-memory descriptors.
# It never executes the host body, Add-Type, a worker, or reads D: assets.
$ErrorActionPreference = 'Stop'
$setup = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
. (Join-Path $setup 'test_host_contract.ps1') | Out-Null

function NewAudit {
    $p = Synthetic $false
    $m = $p.manifest
    $m.schema = 'lord_r43_cpu_saved_audit_9gib_launch/1'
    $m.stage = 'CPU saved audit only'
    $m.solve_freeze_path = 'D:\CodexArtWork\Lord_Greeting_Cape_R43\cloth_tailored_r2\dispatch_solve\SOLVE_FREEZE.json'
    $m.solve_freeze_sha256 = 'd' * 64
    $m.candidate_path = 'D:\CodexArtWork\Lord_Greeting_Cape_R43\cloth_tailored_r2\dispatch_solve\candidate.blend'
    $m.candidate_sha256 = 'e' * 64
    $m.audit_out = 'D:\CodexArtWork\Lord_Greeting_Cape_R43\cloth_tailored_r2\saved_audit_synthetic'
    $m.input_files[$m.solve_freeze_path] = $m.solve_freeze_sha256
    $m.input_files[$m.candidate_path] = $m.candidate_sha256
    $parent = [IO.Path]::GetFullPath((Join-Path $setup '..\audit_exclusive.py'))
    $v8 = Join-Path $repo 'art\lord\varangian_base\remaining_actions_r39\cloth_pipeline\saved_audit_v8\run_saved_audit_v8.py'
    $adapter = Join-Path $setup 'next_stage_20261208\cpu_saved_audit.py'
    $m.input_files[$parent] = '338ae949795355506aaca54d7bf63f1c8ca97af4c81d5162cba4adf1a6e82ef7'
    $m.input_files[$v8] = 'c24c0b37380eb9330af551f4e922f8668bc3726c57b3b554d575938b3d4ccf74'
    $m.input_files[$adapter] = '9efd180b03b6d963e7fe80dddc2cbd862f2da2226c0ab39e3491a92c6a9f251b'
    $p.request.inputs = $m.input_files.Clone()
    $p.request.command.arguments = @('-I', '-B', $adapter, '--solve-freeze', $m.solve_freeze_path,
        '--out', $m.audit_out, '--resource-grant', ('R43_AUDIT9_' + $nonce))
    return $p
}

ValidateSynthetic (NewAudit)
$auditChecks = [Collections.Generic.List[string]]::new()
$auditChecks.Add('exact_saved_audit_role')

function AuditRefuses([string]$Label, [scriptblock]$Mutation) {
    $p = NewAudit
    & $Mutation $p
    $p.request.inputs = $p.manifest.input_files.Clone()
    $refused = $false
    try { ValidateSynthetic $p } catch { $refused = $true }
    if (-not $refused) { throw ('Unsafe audit role accepted: ' + $Label) }
    $auditChecks.Add($Label)
}

AuditRefuses 'old_solve_command' { param($p) $p.request.command.arguments[2] = Join-Path $setup 'cpu_cloth_dispatch.py' }
AuditRefuses 'wrong_audit_grant' { param($p) $p.request.command.arguments[-1] = 'R43_ENVELOPE_' + $nonce }
AuditRefuses 'candidate_sha_mismatch' { param($p) $p.manifest.candidate_sha256 = 'f' * 64 }
AuditRefuses 'solve_freeze_path' { param($p) $p.manifest.solve_freeze_path = 'D:\forbidden\SOLVE_FREEZE.json' }
AuditRefuses 'missing_v8_pin' { param($p) $p.manifest.input_files.Remove((Join-Path $repo 'art\lord\varangian_base\remaining_actions_r39\cloth_pipeline\saved_audit_v8\run_saved_audit_v8.py')) }
AuditRefuses 'missing_new_adapter_pin' { param($p) $p.manifest.input_files.Remove((Join-Path $setup 'next_stage_20261208\cpu_saved_audit.py')) }
AuditRefuses 'audit_output_escape' { param($p) $p.manifest.audit_out = 'D:\forbidden\audit' }
AuditRefuses 'wrong_audit_stage' { param($p) $p.manifest.stage = 'CPU cloth solve only' }
AuditRefuses 'render_role' { param($p) $p.manifest.rendering_authorized_by_this_packet = $true }

[ordered]@{
    status = 'PASS_PURE_AST_ROLE_POLICY_ONLY'
    baseline_checks = $checks.Count
    audit_checks = @($auditChecks)
    source_sha256 = (Get-FileHash -LiteralPath (Join-Path $setup 'run_host.ps1') -Algorithm SHA256).Hash.ToLowerInvariant()
    worker_launches = 0
    AddType_calls = 0
    d_asset_reads = 0
    source_native_body_executed = $false
} | ConvertTo-Json -Depth 4 -Compress
