param([switch]$SkipBuild)
$ErrorActionPreference = 'Stop'
$reviewDir = 'C:/CodexArtReviews/hoplite_shield_gold_r52'
$blenderPath = 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
$env:HOPLITE_HELMET = 'metal'
if (-not $SkipBuild) {
    & $blenderPath -b -t 2 --factory-startup --python-exit-code 1 --python art/hoplite/review/shield_gold_r52/build.py *> "$reviewDir/build.log"
    if ($LASTEXITCODE -ne 0) { Get-Content "$reviewDir/build.log" -Tail 20; throw 'Gold candidate build failed' }
}
$inputMap = Get-Content art/hoplite/game_ready_r50/inputs.json -Raw | ConvertFrom-Json
foreach ($patternName in @('chi_rho','tetragrammatic_cross','four_discs_cross','scalloped_star')) {
    $configPath = Join-Path (Split-Path $inputMap.patterns.$patternName.scene -Parent) 'sprite_config.candidate.json'
    foreach ($viewName in @('close','native')) {
        $renderDir = "$reviewDir/raw/$patternName/$viewName"
        New-Item -ItemType Directory -Force -Path $renderDir | Out-Null
        $options = if ($viewName -eq 'close') { @('--facings','3','--shield-close') } else { @('--facings','3','5','--zoom','1') }
        & $blenderPath -b -t 2 --factory-startup --python-exit-code 1 --python art/hoplite/shield_icon_candidate/smooth_face_r5/render_clip.py -- --out $renderDir --base "$reviewDir/candidates/$patternName/hoplite_$patternName.blend" --config $configPath --source ../medieval_guard_candidate/round3/rest.json --action Hoplite_B6_Rest_Relaxed_D3_Phases --phases 22 --samples 24 @options *> "$renderDir/render.log"
        if ($LASTEXITCODE -ne 0) { Get-Content "$renderDir/render.log" -Tail 20; throw "Gold render failed: $patternName/$viewName" }
        Write-Output "RENDERED $patternName $viewName"
    }
}
