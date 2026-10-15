param([Parameter(Mandatory)][string]$Root, [ValidateSet('k','l')][string]$Candidate = 'k', [switch]$PreparedOnly)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$python = 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
$stage = Join-Path $Root "cloth_$Candidate/inspection_native.blend"
$scope = Join-Path $Root "input_scope_$Candidate/verify/receipt.json"
$goals = Join-Path $Root 'goal_inputs_k'
$recipe = Get-Content -Raw -LiteralPath (Join-Path $Root "cloth_$Candidate/prepare.json") | ConvertFrom-Json
$digest = (Get-FileHash -LiteralPath $stage -Algorithm SHA256).Hash.ToLowerInvariant()
if ($digest -ne $recipe.candidate_sha256) { throw 'Prepared source hash mismatch.' }
if ($PreparedOnly) {
    [ordered]@{ state = 'PASS prepared source selection only'; candidate = $Candidate; stage_sha256 = $digest } | ConvertTo-Json
    return
}
$record = [ordered]@{
    state = 'RUNNING'; started_utc = [DateTime]::UtcNow.ToString('o')
    stage_sha256 = $digest; phase = $null; completed = @(); native_bakes = @()
    game_runtime_install = 'UNCHANGED'; author_review = 'PENDING'
}
$receipt = Join-Path $Root "cloth_chain_${Candidate}_progress.json"
function Save-Record { $record | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $receipt -Encoding utf8 }
function Invoke-BlenderStep([string]$Name, [string]$Script, [string[]]$Arguments) {
    $record.phase = $Name
    Save-Record
    $log = Join-Path $Root ($Name + '_console.log')
    & $blender -b --python-exit-code 1 --python (Join-Path $repo $Script) -- @Arguments *> $log
    if ($LASTEXITCODE -ne 0) { throw "$Name failed (exit $LASTEXITCODE); preserved $log" }
    $record.completed += $Name
    Save-Record
}
function Invoke-PythonStep([string]$Name, [string]$Script, [string[]]$Arguments) {
    $record.phase = $Name
    Save-Record
    & $python (Join-Path $repo $Script) @Arguments *> (Join-Path $Root ($Name + '_console.log'))
    if ($LASTEXITCODE -ne 0) { throw "$Name failed (exit $LASTEXITCODE)" }
    $record.completed += $Name
    Save-Record
}
Push-Location -LiteralPath $repo
try {
    if ($Candidate -eq 'l') {
        $reference = Join-Path $Root 'cloth_l/reference30/input30.blend'
        foreach ($mode in @('reference','verify')) {
            Invoke-BlenderStep "input_l_$mode" 'art/hospitaller/foot_attacks_r27/check_cloth_inputs.py' @(
                '--root',$Root,'--stage',$stage,'--mode',$mode,'--reference',$reference,'--scope-name','input_scope_l')
        }
    }
    $inputScope = Get-Content -Raw -LiteralPath $scope | ConvertFrom-Json
    if ($digest -ne $inputScope.candidate_sha256 -or -not $inputScope.status.StartsWith('PASS') -or $inputScope.count -ne 1921) {
        throw 'Fresh full source gate required before any native pass.'
    }
    $c0 = Join-Path $Root "native_${Candidate}_c0"
    $m0 = Join-Path $Root "native_${Candidate}_m0"
    $c1 = Join-Path $Root "native_${Candidate}_c1"
    $native = 'art/hospitaller/run_cloth_r26/dense_native_bake.py'
    if ($Candidate -eq 'l') {
        $native = 'art/hospitaller/foot_attacks_r27/dense_attack_pass.py'
        Invoke-BlenderStep 'native_l_c0_carry' 'art/hospitaller/foot_attacks_r27/carry_cloak.py' @(
            '--stage',$stage,'--scope',$scope,'--original',(Join-Path $Root 'native_k_c0'),'--out',$c0)
        $record.native_bakes += 'cloak_0 exact K attack bank carried; no new C0 simulation'
    } else {
        $inputGoals = Get-Content -Raw -LiteralPath (Join-Path $goals 'inputs.json') | ConvertFrom-Json
        if ($digest -ne $inputGoals.prepared_source_sha256 -or $inputGoals.contact_phases -ne 1921 -or $inputGoals.native_physics_run) {
            throw 'Full cape goal gate required before native C0.'
        }
        Invoke-BlenderStep 'native_k_c0' $native @(
            '--stage',$stage,'--scope',$scope,'--pass-name','cloak_0','--goals-dir',$goals,'--out',$c0)
        $record.native_bakes += 'cloak_0'
    }
    Invoke-BlenderStep "native_${Candidate}_m0" $native @(
        '--stage',$stage,'--scope',$scope,'--pass-name','mantle_0','--previous',$c0,'--out',$m0)
    $record.native_bakes += 'mantle_0'
    Invoke-BlenderStep "native_${Candidate}_c1" $native @(
        '--stage',$stage,'--scope',$scope,'--pass-name','cloak_1','--previous',$m0,'--out',$c1)
    $record.native_bakes += 'cloak_1'
    $final = Join-Path $Root "final_$Candidate"
    $scene = Join-Path $final 'inspection_frozen.blend'
    Invoke-BlenderStep "final_${Candidate}_freeze" 'art/hospitaller/foot_attacks_r27/freeze_attack.py' @(
        '--stage',$stage,'--c0',$c0,'--m0',$m0,'--c1',$c1,'--out',$final)
    Invoke-BlenderStep "final_${Candidate}_readback" 'art/hospitaller/run_cloth_r26/readback.py' @(
        '--source',$scene,'--out',(Join-Path $final 'readback.json'))
    Invoke-BlenderStep "final_${Candidate}_surfaces" 'art/hospitaller/run_cloth_r26/frozen_surface_audit.py' @(
        '--source',$scene,'--out',(Join-Path $final 'frozen_surfaces.json'))
    $frames = 121..201 | Where-Object { ($_-121)%2 -eq 0 } | ForEach-Object { [string]$_ }
    $render = Join-Path $Root "final_${Candidate}_render"
    Invoke-BlenderStep "final_${Candidate}_render" 'art/hospitaller/foot_attacks_r27/render_attack.py' (@(
        '--source',$scene,'--out',$render,'--samples','8','--size','360','--threads','2',
        '--gpu','--trim','--persistent','--frames') + $frames + @('--views','front','right','quarter','game','rear','left'))
    $palette = Join-Path $repo 'art/sentinel/review/team_palette_r64/native_palette.json'
    $proof = Join-Path $Root "final_${Candidate}_proof"
    $bare = Join-Path $Root "final_${Candidate}_bare_proof"
    Invoke-PythonStep "final_${Candidate}_media" 'art/hospitaller/foot_attacks_r27/media.py' @(
        '--render',$render,'--out',$proof,'--palette',$palette,'--font','C:/Windows/Fonts/segoeui.ttf',
        '--label','Shielded chop and recovery; frozen native cloak and mantle','--animate','--audit-sheets','--grid')
    Invoke-PythonStep "final_${Candidate}_bare_media" 'art/hospitaller/foot_attacks_r27/media.py' @(
        '--render',$render,'--out',$bare,'--palette',$palette,'--font','C:/Windows/Fonts/segoeui.ttf',
        '--label','Same frozen attack; garments hidden','--bare-motion','--audit-sheets','--grid')
    Invoke-PythonStep "final_${Candidate}_sheets" 'art/hospitaller/foot_attacks_r27/whole_action_sheets.py' @(
        '--media',(Join-Path $proof 'media.json'),'--out',(Join-Path $Root "final_${Candidate}_sheets"))
    Invoke-PythonStep "final_${Candidate}_bare_sheets" 'art/hospitaller/foot_attacks_r27/whole_action_sheets.py' @(
        '--media',(Join-Path $bare 'media.json'),'--out',(Join-Path $Root "final_${Candidate}_bare_sheets"))
    $record.state = 'MEDIA READY; ACTUAL VISUAL AND AUTHOR REVIEW PENDING'
} catch {
    $record.state = 'FAILED; NO PROMOTION'
    $record.error = $_.Exception.Message
    throw
} finally {
    $record.finished_utc = [DateTime]::UtcNow.ToString('o')
    Save-Record
    Pop-Location
}
