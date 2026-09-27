# Hoplite B4 alert preview candidate (source only)

The authored B4 alert in `art/hoplite/actions/b4/alert.json` has 30 poses. The head and
neck look right, hold, return to centre, then look left and hold while the torso stays
steady. Its offline review movie holds each pose for six 40 Hz updates, making a
4.5-second loop. The Pikeman's native alert idle can only request front-facing slots 192–221, and changes phase on
every update. It cannot play this motion by replacing those frames.

This candidate adds an **optional private visual track** named `body_pikeman_alert`.
It has 240 slots, `8 * (phase - 1) + facing` for phases 1–30 and facings 0–7.
Before allocating any Unity textures, the preview preflights the TSV and page
dimensions and requires every normal slot 0–239 exactly once, with no alternate
frames. The loader repeats that validation after reading the assets.
Missing or incomplete art leaves the currently installed B3 idle in place. The
existing GM 40 atlas and ordinary Pikemen are unchanged. In the sprite hook the
track is selected only for an exact, saved Hoplite global ID, a live Pikeman in
its idle AI state, and a native idle request in slots 192–221. Each visible
Hoplite has its own visual clock; facing is read live. The runtime holds the
first 29 poses for **three** updates each and the closing pose for **two**, making
an 89-update (2.225-second) loop. The B4 art itself holds the right and left
looks for several poses, preserving both pauses. This is slower than native's
one-update pose advance and fits within an alert pass lasting 89 updates *if
playback begins on its first request*. A late visual binding, a new order, or a
shortened native alert can still interrupt the action; only an engine-state
change could guarantee its full cycle in those cases. At six updates per pose,
the left glance would usually be cut off by relaxed rest. The clock is abandoned
when the unit moves, rests, celebrates, dies, is deleted, or loses its tag. A
native request for any other sprite file immediately replaces the saved idle
request, so a reused renderer cannot replay stale alert art. The editor's
**Cheer** visual preview takes precedence; after it finishes, an eligible idle
Hoplite starts a fresh alert cycle.
Visual removal restores the renderer's last native request before pooling.
The visual track never edits orders, native animation counters, or save data.

This is **staged locally but not installed or in-game tested**. The 240-frame
Archer-matched atlas at `out/units/Hoplite/body_pikeman_alert/` uses the same
1.0 team-mask strength and 0.90 sprite scale as the staged main Hoplite body.
It is byte-identical to the isolated
`out/hoplite_archer_colour_alert/units/Hoplite/body_pikeman_alert/` candidate.
The independent recolour and optional-track checks pass: 240 unique normal
slots, no clipped frames (minimum 86-pixel canvas margin), exact source-to-page
crops, pivots and hashes, and 404,171 preserved red team-mask pixels. The
native-size simulated shader contact sheet has been inspected. Staging did not
touch the main body atlas. The author's in-game motion and colour review remains.

For a later **opt-in** installation, after closing the game, run from the
repository root:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File runtime/preview/install.ps1 `
  -Units Hoplite -HopliteTracks Alert
```

`install.ps1` refuses to run while the game is open, rebuilds and checks the
plugin, verifies the optional track against the main body's scale/team mask,
and backs up the previous preview installation. A default install without
`-HopliteTracks Alert` still excludes this track.

To render the full track, from the repository root, use one hidden, low-priority
Blender process. The wrapper opens the approved base in the normal sprite pipeline,
uses the B3 grip, and writes only under `runtime/preview/out/hoplite_alert/`.

```powershell
$blenderExe = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$outRoot = 'runtime\preview\out\hoplite_alert'
New-Item -ItemType Directory -Force -Path $outRoot | Out-Null
$args = @('--background','-t','2','--factory-startup','--python-exit-code','1',
  '--python','runtime\preview\tools\render_hoplite_alert.py','--',
  '--out',$outRoot,'--resume')
$p = Start-Process -FilePath $blenderExe -ArgumentList $args `
  -WorkingDirectory (Get-Location).Path -WindowStyle Hidden -PassThru `
  -RedirectStandardOutput "$outRoot\render.log" -RedirectStandardError "$outRoot\render.err"
try { $p.PriorityClass = 'BelowNormal' } catch {}
$p.WaitForExit()
if ($p.ExitCode -ne 0) { throw "Headless Blender failed: $($p.ExitCode)" }
py -3.13 -B art\hoplite\sprites\finish_sprites.py `
  --raw "$outRoot\raw" --out "$outRoot\frames" --groups alert_private
py -3.13 -B runtime\preview\tools\build_preview_assets.py `
  --unit Hoplite --replace "$outRoot\frames" --max-slot 239 `
  --preserve-team-colour --out "$outRoot\units"
py -3.13 -B runtime\preview\tools\check_hoplite_alert_atlas.py `
  --root $outRoot --contact-sheet
```

The packer writes the isolated candidate at
`runtime/preview/out/hoplite_alert/units/Hoplite/body_pikeman_alert/`.
The checker verifies all 240 source and packed slots, alpha, mask channels,
pixel pivots, input and output hashes, and exact source-to-page crop matches. It
also writes `runtime/preview/out/hoplite_alert/alert_8_facing_native_size.png`
with seven representative poses at one image pixel per sprite pixel. Its raw
white shield has not received the game's team-colour shader.
The 240-frame atlas has been checked at native size in all eight facings. `dotnet build runtime/preview/ByzantinePreview.csproj -c Release`
and `dotnet run --project runtime/preview/checks/PreviewChecks.csproj -c Release`
must pass after the atlas is added. The offline checks validate slot coverage
and package hashes; only the author's in-game QA can confirm playback, facing,
timing, lighting, and team-colour behaviour. The opt-in packer flag preserves
the red team-colour mask; shader behaviour still requires in-game review.
