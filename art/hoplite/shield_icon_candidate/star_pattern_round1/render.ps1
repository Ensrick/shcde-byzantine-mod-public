param([ValidateSet('scalloped_star')][string]$Pattern='scalloped_star',[ValidateSet('before','detail','turn','native')][string]$Mode='detail')
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$target=Join-Path $repo "art/hoplite/actions/_work/shield_star_r1/$Pattern/$Mode"
New-Item -ItemType Directory -Force -Path $target | Out-Null
$env:HOPLITE_HELMET='metal';$env:HOPLITE_BEARD=''
$taskArgs=@('--background','-t','2','--factory-startup','--python-exit-code','1','--python','art/hoplite/shield_icon_candidate/star_pattern_round1/render_clip.py','--','--out',"`"$target`"",'--base',"art/hoplite/shield_icon_candidate/star_pattern_round1/$Pattern/hoplite_$Pattern.blend",'--config','art/hoplite/shield_icon_candidate/star_pattern_round1/sprite_config.candidate.json','--source','../medieval_guard_candidate/round3/rest.json','--action','Hoplite_B6_Rest_Relaxed_D3_Phases','--phases','22','--samples','24')
if($Mode -eq 'before'){$taskArgs[$taskArgs.IndexOf("art/hoplite/shield_icon_candidate/star_pattern_round1/$Pattern/hoplite_$Pattern.blend")]='art/hoplite/buckle_metal_candidate/hoplite_buckle_metal.blend';$taskArgs[$taskArgs.IndexOf('art/hoplite/shield_icon_candidate/star_pattern_round1/sprite_config.candidate.json')]='art/hoplite/sprites/candidates/sleeve_match/sprite_config.candidate.json'}
if($Mode -in @('detail','before')){$taskArgs+=@('--facings','3','--shield-close')}
elseif($Mode -eq 'turn'){$taskArgs+=@('--facings','3','2','5','7','--body-close')}
else{$taskArgs+=@('--facings','0','1','2','3','4','5','6','7','--zoom','1')}
$p=Start-Process 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -ArgumentList $taskArgs -WorkingDirectory $repo -WindowStyle Hidden -PassThru -RedirectStandardOutput "$target/render.log" -RedirectStandardError "$target/render.err"
$null=$p.Handle;$p.PriorityClass='BelowNormal';$p.WaitForExit();Get-Content "$target/render.log" -Tail 4
if($p.ExitCode -ne 0){Get-Content "$target/render.err";throw 'Shield preview failed'}
