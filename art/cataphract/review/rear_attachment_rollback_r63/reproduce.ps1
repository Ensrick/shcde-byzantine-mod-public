param([string]$Python='py')
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
Push-Location $repo
try {
    $unit='art/cataphract/review/rear_attachment_rollback_r63'
    function Native([string]$Stage,[string[]]$StageArgs=@()) {
        & art/varangian/gear/run_blender.ps1 -Script "$unit/$Stage.py" -Tag "cat_r63_$Stage" -ScriptArgs $StageArgs
    }
    function Plain([string]$Stage,[string[]]$StageArgs=@()) {
        if ($Python -eq 'py') { & py -3 "$unit/$Stage.py" @StageArgs }
        else { & $Python "$unit/$Stage.py" @StageArgs }
        if ($LASTEXITCODE -ne 0) { throw "R63 $Stage failed" }
    }
    Native prepare
    Native build @('gait=walk')
    Native verify @('gait=walk')
    Native verify_half
    Plain analyze @('gait=walk')
    Plain gate
    Native render @('gait=walk','mode=gif','views=quarter+flank')
    Plain compose
} finally { Pop-Location }
