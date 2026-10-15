param([Parameter(Mandatory)][string]$Root)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$python = 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
$scene = Join-Path $Root 'diagnostic_l/inspection_diagnostic.blend'
function Invoke-Step([string]$Name, [string]$Executable, [string[]]$Arguments) {
    & $Executable @Arguments *> (Join-Path $Root ($Name + '_console.log'))
    if ($LASTEXITCODE -ne 0) { throw "$Name failed; diagnostic only, no promotion." }
}
Push-Location -LiteralPath $repo
try {
    Invoke-Step 'diagnostic_l_freeze' $blender @('-b','--python-exit-code','1','--python',
        'art/hospitaller/foot_attacks_r27/freeze_diagnostic.py','--',
        '--stage',(Join-Path $Root 'cloth_l/inspection_native.blend'),
        '--c0',(Join-Path $Root 'native_l_c0'),'--failed-m0',(Join-Path $Root 'native_l_m0'),
        '--out',(Join-Path $Root 'diagnostic_l'))
    $frames = 121..201 | Where-Object { ($_-121)%2 -eq 0 } | ForEach-Object { [string]$_ }
    $render = Join-Path $Root 'diagnostic_l_render'
    Invoke-Step 'diagnostic_l_render' $blender (@('-b','--python-exit-code','1','--python',
        'art/hospitaller/foot_attacks_r27/render_attack.py','--','--source',$scene,'--out',$render,
        '--samples','8','--size','360','--threads','2','--gpu','--trim','--persistent','--frames') +
        $frames + @('--views','front','right','quarter','game','rear','left'))
    $palette = Join-Path $repo 'art/sentinel/review/team_palette_r64/native_palette.json'
    $proof = Join-Path $Root 'diagnostic_l_proof'
    $bare = Join-Path $Root 'diagnostic_l_bare_proof'
    Invoke-Step 'diagnostic_l_media' $python @('art/hospitaller/foot_attacks_r27/media.py',
        '--render',$render,'--out',$proof,'--palette',$palette,'--font','C:/Windows/Fonts/segoeui.ttf',
        '--label','MOTION STUDY ONLY - mantle/body contact remains - not exportable','--animate','--audit-sheets','--grid')
    Invoke-Step 'diagnostic_l_bare_media' $python @('art/hospitaller/foot_attacks_r27/media.py',
        '--render',$render,'--out',$bare,'--palette',$palette,'--font','C:/Windows/Fonts/segoeui.ttf',
        '--label','Same motion, garments hidden - source review pending','--bare-motion','--audit-sheets','--grid')
    Invoke-Step 'diagnostic_l_sheets' $python @('art/hospitaller/foot_attacks_r27/whole_action_sheets.py',
        '--media',(Join-Path $proof 'media.json'),'--out',(Join-Path $Root 'diagnostic_l_sheets'))
    Invoke-Step 'diagnostic_l_bare_sheets' $python @('art/hospitaller/foot_attacks_r27/whole_action_sheets.py',
        '--media',(Join-Path $bare 'media.json'),'--out',(Join-Path $Root 'diagnostic_l_bare_sheets'))
    'Diagnostic media ready; actual visual/author review pending. Known cloth failure remains OPEN.'
} finally { Pop-Location }
