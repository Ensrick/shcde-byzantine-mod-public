param(
    [Parameter(Mandatory=$true)][ValidateSet('run','alert')][string]$Mode,
    [Parameter(Mandatory=$true)][string]$Root,
    [Parameter(Mandatory=$true)][string]$BaselineRoot,
    [Parameter(Mandatory=$true)][string]$Python,
    [Parameter(Mandatory=$true)][string]$Blender,
    [Parameter(Mandatory=$true)][string]$Publish,
    [switch]$SkipBody
)
$ErrorActionPreference = 'Stop'
$Here = $PSScriptRoot
$BodySuffix = if ($Mode -eq 'run') {'d'} else {'c'}
$BodyDir = Join-Path $Root "${Mode}_body_$BodySuffix"
$Body = Join-Path $BodyDir 'inspection_precloth.blend'
$Audit = Join-Path $BodyDir 'audit.json'
$OldBody = Join-Path $BaselineRoot $(if ($Mode -eq 'run') {'run_body_e/inspection_precloth.blend'} else {'alert_body_b/inspection_precloth.blend'})
$OldCloth = Join-Path $BaselineRoot $(if ($Mode -eq 'run') {'run_cloth_d'} else {'alert_cloth_c'})
function Native([string]$Script,[string]$Tag,[string[]]$Arguments,[string]$Receipt) {
    Write-Output "$Mode : $Tag"
    & $Blender -b -t 4 --python-exit-code 1 --python (Join-Path $Here $Script) -- @Arguments *> (Join-Path $Root "${Mode}_${Tag}.log")
    if ($LASTEXITCODE -ne 0) {throw "$Mode $Tag failed; preserved log"}
    if (-not (Test-Path -LiteralPath $Receipt)) {throw "$Mode $Tag exited without receipt"}
}
if (-not $SkipBody) {
    Native 'audit.py' 'body_audit_d' @('--source',$Body,'--out',$Audit) $Audit
    Native 'carry_check.py' 'carry_d' @('--baseline',$OldBody,'--candidate',$Body,'--out',(Join-Path $BodyDir 'carry.json')) (Join-Path $BodyDir 'carry.json')
} else {
    $BodyHash = (Get-FileHash -LiteralPath $Body -Algorithm SHA256).Hash.ToLowerInvariant()
    $Passed = Get-Content -LiteralPath $Audit -Raw | ConvertFrom-Json
    $Carry = Get-Content -LiteralPath (Join-Path $BodyDir 'carry.json') -Raw | ConvertFrom-Json
    if ($Passed.candidate_sha256 -ne $BodyHash -or -not $Passed.body_equipment_clear -or $Carry.candidate.sha256 -ne $BodyHash -or -not $Carry.candidate_direction_pass) {throw 'Cannot resume without exact passing saved body receipts'}
}
$BakeDir = Join-Path $Root "${Mode}_cloth_c"
Native 'cloth.py' 'cloth_c' @('--source',$Body,'--out',$BakeDir,'--align-seed','--wind-strength','6') (Join-Path $BakeDir 'bake.json')
$ClothDir = Join-Path $Root "${Mode}_cloth_d"
Native 'clock.py' 'clock_d' @('--source',(Join-Path $BakeDir 'inspection_frozen.blend'),'--out',$ClothDir) (Join-Path $ClothDir 'bake.json')
$Frozen = Join-Path $ClothDir 'inspection_frozen.blend'
Native 'verify.py' 'verify_d' @('--source',$Frozen,'--out',(Join-Path $ClothDir 'verification.json')) (Join-Path $ClothDir 'verification.json')
Native 'audit.py' 'frozen_audit_d' @('--source',$Frozen,'--out',(Join-Path $ClothDir 'audit.json'),'--frozen') (Join-Path $ClothDir 'audit.json')
Native 'catch.py' 'catch_d' @('--source',$Frozen,'--out',(Join-Path $ClothDir 'catch.json')) (Join-Path $ClothDir 'catch.json')
& $Python (Join-Path $Here 'fastening_check.py') --baseline $OldCloth --candidate $ClothDir --out (Join-Path $ClothDir 'fastening.json') *> (Join-Path $Root "${Mode}_fastening_d.log")
if ($LASTEXITCODE -ne 0) {throw "$Mode fastening regression failed"}
$Render = Join-Path $Root "${Mode}_render_d"
Native 'render.py' 'render_d' @('--source',$Frozen,'--out',$Render,'--preview-fps','20','--samples','12','--size','260','--gpu','--trim','--persistent') (Join-Path $Render 'render.json')
$Media = Join-Path $Root "${Mode}_media_d"
$Title = if ($Mode -eq 'run') {'Sprint'} else {'Alert'}
& $Python (Join-Path $Here 'compose.py') --mode $Title --raw $Render --out $Media --publish $Publish *> (Join-Path $Root "${Mode}_compose_d.log")
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath (Join-Path $Media 'media.json'))) {throw "$Mode media failed"}
Write-Output "$Mode : complete native review media; visual inspection and author verdict still required"
