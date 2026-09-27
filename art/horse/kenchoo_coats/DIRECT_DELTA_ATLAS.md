# Private Kenchoo Cataphract coat atlases

The textured Kenchoo body uses one UV-mapped material. Its four generated
albedos are rendered through that material in the exact Cataphract poses and
camera. This pipeline creates candidate-only Bay, Black, IronGrey and Chestnut
atlases with the same 2,080 carrier slots as the isolated base atlas. It never
writes the production Cataphract atlas or game install.

Run the texture build and checks in [README.md](README.md) first. Finish all
12 raw blocks in `runtime/preview/out/cataphract_kenchoo/raw/`, then pack the
isolated base with `art/cataphract/b3/build_kenchoo_atlas.ps1`. That produces
`runtime/preview/out/cataphract_kenchoo/identity_units/Cataphract/body_knight/`.

From the repository root, render the ordinary and death blocks in separate
Blender processes. Use one Blender thread and BelowNormal OS priority while
other art jobs run. The script refuses an unsealed or source-mismatched raw
block. If a process is interrupted, rerun it with `--resume` only while its
`coat_delta/<block>/source.json` still matches the current proof, texture,
poser, render script and raw block hashes.

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$logRoot = 'runtime/preview/out/cataphract_kenchoo/coat_delta'
New-Item -ItemType Directory -Force $logRoot | Out-Null
$blocks = @('walk_A','walk_B','gallop_A','gallop_B','idle_A','idle_B',
            'celebrate_A','celebrate_B','melee_A','melee_B')
$arguments = @('--background','-t','1','--factory-startup','--python-exit-code','1',
               '--python','art/horse/kenchoo_coats/render_direct_delta_pass.py',
               '--','--blocks') + $blocks
$launch = @{
    FilePath = $blender
    ArgumentList = $arguments
    WorkingDirectory = (Get-Location).Path
    WindowStyle = 'Hidden'
    PassThru = $true
    RedirectStandardOutput = Join-Path $logRoot 'ordinary.stdout.log'
    RedirectStandardError = Join-Path $logRoot 'ordinary.stderr.log'
}
$p = Start-Process @launch
$p.PriorityClass = 'BelowNormal'
$p.WaitForExit()
if ($p.ExitCode -ne 0) { throw 'Ordinary coat pass failed' }

$arguments = @('--background','-t','1','--factory-startup','--python-exit-code','1',
               '--python','art/horse/kenchoo_coats/render_direct_delta_pass.py',
               '--','--blocks','deathA','deathB')
$launch.ArgumentList = $arguments
$launch.RedirectStandardOutput = Join-Path $logRoot 'death.stdout.log'
$launch.RedirectStandardError = Join-Path $logRoot 'death.stderr.log'
$p = Start-Process @launch
$p.PriorityClass = 'BelowNormal'
$p.WaitForExit()
if ($p.ExitCode -ne 0) { throw 'Death coat pass failed' }
```

When every `coat_delta/<block>/coat_pass.json` says `complete: true`, assemble
and validate the candidate atlases:

```powershell
py -3.13 art/horse/kenchoo_coats/compose_direct_delta_atlases.py
```

The composer writes
`runtime/preview/out/cataphract_kenchoo/identity_units/Cataphract/coats/<coat>/body_knight/`.
It checks every raw and coat key and slot, matching camera and source hashes,
and every direct-coat image hash before writing pages. The matched 16-sample
Bay and variant renders isolate the native material color change. The composer
adds that difference to the 64-sample packed base, weighting antialiased pixels
by the raw body alpha's share of the finished body-plus-shadow alpha. Pixels
containing only the projected shadow remain unchanged.

The 16-sample Bay image is an intermediate reference only. The published Bay
color pages are byte-for-byte copies of the base atlas. All four coats copy
the base `frames.tsv` and team-mask page bytes; every color page retains the
base alpha. The composer checks those invariants on staged output before it
promotes the private `coats/` folder. A previous private candidate is retained
as `coats.bak.vN`. The game install is a separate promotion step.

For one-frame visual QA before a full run, use the exact key from the raw
manifest, render its low-sample coat pair, then compose a full-canvas sample:

```powershell
& $blender --background -t 1 --factory-startup --python-exit-code 1 --python art/horse/kenchoo_coats/render_direct_delta_pass.py -- --blocks walk_A --keys walk_A_p00_f2
py -3.13 art/horse/kenchoo_coats/compose_direct_delta_atlases.py --sample-key walk_A_p00_f2
```

The sample command writes only to ignored candidate work directories. For a
direct native reference, `smoke_direct_delta.py -- --key walk_A_p00_f2
--samples 64` renders all four coats without changing the proof blend.
