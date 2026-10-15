param([Parameter(Mandatory)][string]$Root)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$python = 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
$source = Join-Path $Root 'body_e/inspection_precloth.blend'
function Invoke-Step([string]$Name, [string]$Executable, [string[]]$Arguments) {
    & $Executable @Arguments *> (Join-Path $Root ($Name + '_console.log'))
    if ($LASTEXITCODE -ne 0) { throw "$Name failed; no downstream promotion." }
}
Push-Location -LiteralPath $repo
try {
    Invoke-Step 'body_e_audit' $blender @('-b','-t','2','--python-exit-code','1','--python',
        'art/hospitaller/foot_byzantine_attacks_r28/audit_motion.py','--',
        '--source',$source,'--out',(Join-Path $Root 'body_e/audit_motion.json'))
    $audit = Get-Content -LiteralPath (Join-Path $Root 'body_e/audit_motion.json') -Raw | ConvertFrom-Json
    if ($audit.status -ne 'PASS equipped motion') { throw 'Saved motion did not pass.' }
    $frames = 121..217 | Where-Object { ($_-121)%4 -eq 0 } | ForEach-Object { [string]$_ }
    $render = Join-Path $Root 'body_e_render'
    Invoke-Step 'body_e_render' $blender (@('-b','-t','2','--python-exit-code','1','--python',
        'art/hospitaller/foot_attacks_r27/render_motion.py','--','--source',$source,'--out',$render,
        '--samples','8','--size','280','--threads','2','--gpu','--trim','--persistent','--precloth','--frames') +
        $frames + @('--views','front','right','quarter','game','rear','left'))
    $proof = Join-Path $Root 'body_e_proof'
    Invoke-Step 'body_e_media' $python @('art/hospitaller/foot_byzantine_attacks_r28/media.py',
        '--render',$render,'--out',$proof,'--palette',(Join-Path $repo 'art/sentinel/review/team_palette_r64/native_palette.json'),
        '--font','C:/Windows/Fonts/segoeui.ttf','--label','R28 Vanguard thrust - BODY ONLY',
        '--animate','--audit-sheets','--grid','--bare-motion')
    Invoke-Step 'body_e_sheets' $python @('art/hospitaller/foot_attacks_r27/whole_action_sheets.py',
        '--media',(Join-Path $proof 'media.json'),'--out',(Join-Path $Root 'body_e_sheets'))
    'Complete body-only motion/media ready for actual visual review, not author-approved.'
} finally { Pop-Location }
