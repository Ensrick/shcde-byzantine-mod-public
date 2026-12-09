#requires -Version 7.0
[CmdletBinding()]
param()
# Pure AST functions and synthetic descriptors only. Never run the host body,
# Add-Type, native APIs, media binaries, Blender, D: reads or process pressure.
$ErrorActionPreference = 'Stop'
$setup = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$repoRoot = [IO.Path]::GetFullPath((Join-Path $setup '..\..\..\..\..\..'))
$private = Join-Path $repoRoot '.codex-tmp\lord-greeting-preview-20261208'
$source = Join-Path $private 'MEDIA_320_V2_PROPOSED_HOST_SOURCE.txt'
$expected = '6ae368697f9b22c6a3f344269c0c0e3913fa63b7ff508e8305148fe3927cc6f0'
if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -cne $expected) { throw 'Proposed source identity differs' }
. (Join-Path $setup 'test_host_contract.ps1') -Source $source | Out-Null
$baseline = $checks.Count
$mediaChecks = [Collections.Generic.List[string]]::new()

function NewMedia {
    $pair = Synthetic $false
    $manifest = $pair.manifest
    $manifest.schema = 'lord_r43_cpu_diagnostic_media_9gib_launch/1'
    $manifest.stage = 'CPU diagnostic media only'
    $manifest.media_render_receipt_path = Join-Path $private 'DIAGNOSTIC_RENDER_V2.json'
    $manifest.media_render_receipt_sha256 = 'd' * 64
    $manifest.audit_receipt_path = Join-Path $private 'ACTUAL_REJECT.json'
    $manifest.audit_receipt_sha256 = 'e7088b198af35579512ca2e07f1fbc29da578e2a7f55efef5aa8ecf2de8ec057'
    $manifest.media_output = 'C:\CodexArtReviews\lord-greeting-controlled\media'
    $manifest.media_receipt = Join-Path $private 'DIAGNOSTIC_MEDIA_V2.json'
    $manifest.media_work_seconds = 180
    $remaining = [IO.Path]::GetDirectoryName([IO.Path]::GetDirectoryName($setup))
    $worker = Join-Path $PSScriptRoot 'package_diagnostic_320_v2.py'
    $pins = @{
        $worker = '7a81fbb97568998ab0da44366bcf6b548944b41a02ffb36850c99d689d596050'
        $manifest.media_render_receipt_path = $manifest.media_render_receipt_sha256
        $manifest.audit_receipt_path = $manifest.audit_receipt_sha256
        (Join-Path $remaining 'greeting_r42\package_v2.py') = 'bb0134c170a5ade5fa98d41b09f18ec3782d4cc8928d49d3a355ce1669c30c20'
        (Join-Path $remaining 'media\common.py') = '3c8d39bd978a9afe1b086f3cfd60127ce90f3f1cca81a48091615afc64a9f908'
        (Join-Path $remaining 'media\pixel_guard.py') = 'bae47456d070bc0e9dda9096696fe2f44ccaa84217f9c6a90b7713972349fede'
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe') = '2ce797a0f88d7f067180338fb227f7b1928ea727bd9a4d7a1d022f7c52af71a3'
        (Join-Path $env:LOCALAPPDATA 'Programs\youtube-dl-gui\resources\app.asar.unpacked\binaries\ffprobe.exe') = 'ae5db42a4b7d7fa719a325082e447adb5df674a69935117eb9dff2292a1f23ec'
    }
    foreach ($entry in $pins.GetEnumerator()) { $manifest.input_files[$entry.Key] = $entry.Value }
    $pair.request.inputs = $manifest.input_files.Clone()
    $pair.request.command.arguments = @('-I','-B',$worker,'--render',$manifest.media_render_receipt_path,
        '--audit',$manifest.audit_receipt_path,'--out',$manifest.media_output,'--receipt',$manifest.media_receipt)
    return $pair
}
function MediaRefuses([string]$Label,[scriptblock]$Mutation) {
    $pair = NewMedia
    & $Mutation $pair
    $pair.request.inputs = $pair.manifest.input_files.Clone()
    $refused = $false
    try { ValidateSynthetic $pair } catch { $refused = $true }
    if (-not $refused) { throw ('Invalid proposed media descriptor accepted: '+$Label) }
    $mediaChecks.Add($Label)
}
ValidateSynthetic (NewMedia)
$mediaChecks.Add('exact_media_command_descriptor')
MediaRefuses 'wrong_executable' {param($p) $p.request.command.exe='C:\forbidden\ffmpeg.exe'}
MediaRefuses 'wrong_worker' {param($p) $p.request.command.arguments[2]='C:\forbidden\package.py'}
MediaRefuses 'extra_argument' {param($p) $p.request.command.arguments+=@('--force')}
MediaRefuses 'changed_worker_hash' {param($p) $p.manifest.input_files[(Join-Path $PSScriptRoot 'package_diagnostic_320_v2.py')]='f'*64}
MediaRefuses 'missing_ffmpeg_pin' {param($p) $p.manifest.input_files.Remove((Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe'))}
MediaRefuses 'wrong_audit_hash' {param($p) $p.manifest.audit_receipt_sha256='f'*64}
MediaRefuses 'unbounded_work' {param($p) $p.manifest.media_work_seconds=181}
MediaRefuses 'wrong_output' {param($p) $p.manifest.media_output='D:\unsafe\media'}
MediaRefuses 'public_receipt' {param($p) $p.manifest.media_receipt='C:\CodexArtReviews\lord-greeting-controlled\receipt.json'}
MediaRefuses 'render_permission' {param($p) $p.manifest.rendering_authorized_by_this_packet=$true}

function GoodMediaRender {
    return @{status='COMPLETE_WIP_CONTACT_AUDIT_FAILED_CPU_RENDER_BANK';diagnostic_only=$true;
        author_approved=$false;export_allowed=$false;install_allowed=$false;
        scene_sha256='8e1960dc2c5a9082f4732444a6d16a108472dc0257c674a85c1a9fedc6381779';
        audit_status='REJECT: actual measured contact(s); no promotion';
        audit_receipt_sha256='e7088b198af35579512ca2e07f1fbc29da578e2a7f55efef5aa8ecf2de8ec057';
        total_body_crossings=294;total_nonadjacent_self_crossings=1229;records=@(1..651);dimensions=@(320,384)}
}
ValidateDiagnosticMediaRenderReceipt (GoodMediaRender) | Out-Null
$mediaChecks.Add('exact_WIP_render_receipt_predicate')
foreach ($field in @('diagnostic_only','author_approved','export_allowed','install_allowed')) {
    $receipt = GoodMediaRender
    $receipt[$field] = -not $receipt[$field]
    $rejected = $false
    try { ValidateDiagnosticMediaRenderReceipt $receipt | Out-Null } catch { $rejected = $true }
    if (-not $rejected) { throw ('Invalid diagnostic flag accepted: '+$field) }
    $mediaChecks.Add('reject_render_'+$field)
}
if (-not ([IO.File]::ReadAllText($source).Contains('$exactChildWall = if ($mediaRole) { 300 } elseif ($renderRole) { 1500 } else { 1600 }'))) { throw 'Exact media child wall binding missing' }
$record = [ordered]@{status='PASS_CONTROLLED_MEDIA_PS_RECEIVER_ONLY';baseline_checks=$baseline;media_checks=@($mediaChecks);
    proposed_host_sha256=$expected;source_parser_errors=0;actual_native_launches=0;AddType_calls=0;actual_audit_reads=0;
    scope='Actual proposed pure command/receipt functions with synthetic descriptors; no native Job, encode or visual qualification'}
$record | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'DIAGNOSTIC_MEDIA_320_V2_PS_REVIEW.json') -Encoding utf8
$record | ConvertTo-Json -Depth 5 -Compress
