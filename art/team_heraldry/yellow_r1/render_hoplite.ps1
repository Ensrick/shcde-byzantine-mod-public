$ErrorActionPreference='Stop'
$heraldryOut='C:/CodexArtReviews/yellow_team_heraldry_r1/Hoplite'
$heraldryBlender='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
$env:HOPLITE_HELMET='metal'
& $heraldryBlender -b -t 2 --factory-startup --python-exit-code 1 --python art/team_heraldry/yellow_r1/build_hoplite.py *> "$heraldryOut-build.log"
if($LASTEXITCODE -ne 0){Get-Content "$heraldryOut-build.log" -Tail 20;throw 'Hoplite white build failed'}
$heraldryInputs=Get-Content art/hoplite/game_ready_r50/inputs.json -Raw | ConvertFrom-Json
foreach($heraldryPattern in @('chi_rho','tetragrammatic_cross','four_discs_cross','scalloped_star')){
    $heraldryConfig=Join-Path (Split-Path $heraldryInputs.patterns.$heraldryPattern.scene -Parent) 'sprite_config.candidate.json'
    foreach($heraldryView in @('close','native')){
        $heraldryDir="$heraldryOut/raw/$heraldryPattern/$heraldryView"
        New-Item -ItemType Directory -Force -Path $heraldryDir | Out-Null
        $heraldryOpts=if($heraldryView -eq 'close'){@('--facings','3','--shield-close')}else{@('--facings','3','5','--zoom','1')}
        & $heraldryBlender -b -t 2 --factory-startup --python-exit-code 1 --python art/hoplite/shield_icon_candidate/smooth_face_r5/render_clip.py -- --out $heraldryDir --base "$heraldryOut/candidates/$heraldryPattern/hoplite_$heraldryPattern.blend" --config $heraldryConfig --source ../medieval_guard_candidate/round3/rest.json --action Hoplite_B6_Rest_Relaxed_D3_Phases --phases 22 --samples 24 @heraldryOpts *> "$heraldryDir/render.log"
        if($LASTEXITCODE -ne 0){Get-Content "$heraldryDir/render.log" -Tail 20;throw "Hoplite white render failed $heraldryPattern/$heraldryView"}
        Write-Output "RENDERED $heraldryPattern $heraldryView"
    }
}
