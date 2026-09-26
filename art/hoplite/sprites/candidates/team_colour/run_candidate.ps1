<# Rebuild isolated, uninstalled Hoplite team-colour previews with headless Blender 4.4. #>
$ErrorActionPreference = 'Stop'
$Here = $PSScriptRoot
$Sprites = (Resolve-Path (Join-Path $Here '..\..')).Path
$Blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
if (-not (Test-Path -LiteralPath $Blender)) { throw "Blender 4.4 not found: $Blender" }

& py -3 (Join-Path $Here 'make_config.py')
if ($LASTEXITCODE -ne 0) { throw 'Could not generate candidate configs' }

foreach ($variant in @(
    @{Name='baseline'; Config='sprite_config.baseline.json'; Out='out\baseline'},
    @{Name='candidate'; Config='sprite_config.candidate.json'; Out='out'},
    @{Name='muted'; Config='sprite_config.muted_shield.json'; Out='out\muted'}
)) {
    $raw = Join-Path $Here ($variant.Out + '\raw')
    $frames = Join-Path $Here ($variant.Out + '\frames')
    $log = Join-Path $Here ($variant.Name + '.log')
    & $Blender --background -t 2 --factory-startup --python-exit-code 1 `
        --python (Join-Path $Sprites 'render_sprites.py') -- `
        --config (Join-Path $Here $variant.Config) --out $raw --lighting-test `
        --test-presets hoplite-b *> $log
    if ($LASTEXITCODE -ne 0) {
        Get-Content -LiteralPath $log -Tail 30
        throw "Headless Blender failed for $($variant.Name)"
    }
    & py -3 (Join-Path $Sprites 'finish_sprites.py') --raw $raw --out $frames --groups lighting/hoplite-b
    if ($LASTEXITCODE -ne 0) { throw "Sprite finish failed for $($variant.Name)" }
}
& py -3 (Join-Path $Here 'make_preview.py')
if ($LASTEXITCODE -ne 0) { throw 'Preview or mask validation failed' }
