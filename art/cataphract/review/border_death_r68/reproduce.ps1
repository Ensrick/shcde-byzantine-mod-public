param([switch]$PhysicsOnly)
$ErrorActionPreference='Stop'
$r68Repo=(Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$r68Runner=Join-Path $r68Repo 'art/varangian/gear/run_blender.ps1'
$r68Prefix='art/cataphract/review/border_death_r68/'
$r68Stages=@('build_body.py','drop_lance.py','armor.py','cape.py','settle.py','finish.py')
if($PhysicsOnly){$r68Stages=@('drop_lance.py','armor.py','cape.py','settle.py','finish.py')}
Push-Location -LiteralPath $r68Repo
try {
 foreach($r68Stage in $r68Stages){
  $r68Tag='cat_r68_'+[IO.Path]::GetFileNameWithoutExtension($r68Stage)+'_'+[DateTime]::UtcNow.ToString('HHmmss')
  & $r68Runner -Script ($r68Prefix+$r68Stage) -Tag $r68Tag -TimeoutSec 3000
 }
} finally {Pop-Location}
