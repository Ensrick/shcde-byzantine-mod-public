# Hoplite helmet steel finish: measured candidate

The Hoplite's dull helmet is not just a roughness setting. Its iron slot uses
`art/hoplite/textures/iron_dark.png` (mean sRGB about 90/94/95), metallic
0.70 and roughness 0.48. The Vanguard's helmet is a much brighter untextured
steel material. Its documented final metal standard is metallic 0.90,
roughness 0.30 in `art/vanguard/gear/NOTES.md`. The earlier Hoplite preview
changed only metallic/roughness to 0.82/0.36; measured at native sprite size,
it actually lowered median helmet luminance from about 70 to 58.

The new candidate retains the Hoplite iron texture and multiplies only its
**in-memory render-copy** Base Color by 4.2, then uses the Vanguard metal
response, 0.90/0.30. The resulting helmet is still darker than Vanguard, but
the crown/rim highlights are visible. The mail aventail is a separate material
slot and is unchanged. The source `.blend`, geometry, camera, action poses,
team-colour mask, base garment colours and lighting are untouched. The opt-in
setting is implemented in `render_sprites.py` and travels in `--base-config`
to the main, alert, rest and dig wrappers, avoiding an action-transition pop.

## Native-size evidence

`helmet_steel_sweep_native_eight_facings.png` shows all eight facings at **one
image pixel per render sprite pixel**, with the actual Vanguard Cycles helmet
render alongside them. `helmet_steel_sweep_detail_nearest_5x.png` is only a
pixel-inspection enlargement. The swept B4 alert phase uses the approved
384-pixel canvas, `hoplite-b` lighting, 64 Cycles samples and 57.37 px/metre.
The Vanguard reference uses the same sprite camera and lighting rig. The
measurement mask covers pixels where the Hoplite iron material changed; the
Vanguard mask comes from its separate material-ID render.

| Iron finish | Median luma | 90th percentile | Pixels >=250 in 8 views | Largest white cluster |
|---|---:|---:|---:|---:|
| Current Hoplite | 70 | 107 | 0 | 0 |
| New, albedo gain 2.4 | 74 | 129 | 16 | 2 |
| New, albedo gain 3.0 | 81 | 142 | 25 | 4 |
| **New, albedo gain 4.2** | **93** | **163** | **43** | **7** |
| Vanguard steel reference | 116 | 208 | 58 | 7 |

For all eight Hoplite facings, finished alpha and raw team-colour masks are
byte-identical between the baseline and each candidate. Every RGB difference
above two levels is confined to a generous helmet/head crop. The approved
model file SHA-256 remains unchanged. The author still needs to judge the
result in-game after a complete atlas build and selective installation.

## Reproduction and full candidate build

Run the quick read-only material audit with headless Blender 4.4:

```powershell
py -3.13 -B art/hoplite/sprites/candidates/helmet_shine/make_sweep_config.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 1 `
  --factory-startup --python-exit-code 1 `
  --python art/hoplite/sprites/candidates/helmet_shine/check_override.py
```

`run_sweep.py` regenerates the 8-facing comparison. It runs one hidden
BelowNormal Blender process at a time; do not overlap it with a large asset
render. The older `run_candidate.py` remains as the historical 0.82/0.36
trial. Neither installs anything.

The complete, **uninstalled** four-track build is:

```powershell
# Rest must wait for the approved planted B5 motion.
py -3.13 -B art/hoplite/sprites/candidates/helmet_shine/build_full_candidate.py --stage alert
py -3.13 -B art/hoplite/sprites/candidates/helmet_shine/build_full_candidate.py --stage dig
# Main must use the exact-source compositing route described below.
```

Each stage renders 64-sample Cycles sprites with two threads, finishes frames,
packs at team-mask strength 1.0 and sprite scale 0.9, applies the approved
0.90 multiplier **only to team-painted RGB**, then repacks. It writes below
`runtime/preview/out/hoplite_steel42_full/{rest,alert,dig,main}_darker/units`.
The approved main atlas has **only 24** B4 longer-reach melee frames over the
1,246 other B3 frames, including the reduced B4 arrow. Re-rendering all melee
phases from the B4 wrapper would risk changing non-helmet art, so the builder
refuses the main stage. Use an exact-source helmet compositing route and check
every alpha/mask frame against the installed-look atlas before including main.
Rest will use all **256** directional frames, not
the old 32-frame front-only atlas, once the planted B5 stance is approved.
The expected complete inventory is 1,886
frames: main 1,270, alert 240, rest 256, dig 120.

The builder never launches the game or writes installed files. A coherent
install must use all four completed atlases, after their frame inventories,
round-trip page hashes, alpha/mask alignment and live-player identity routing
are checked. A partial helmet install would make the helmet change abruptly
when the Hoplite switches action tracks.

After the four stages finish, run:

```powershell
py -3.13 -B art/hoplite/sprites/candidates/helmet_shine/audit_full_candidate.py
```

It checks the same 0.90/0.30/4.2 iron treatment in every raw group, the
unchanged approved source model hash, all 1,886 exact sprite slots, the
0.9 scale/full team mask and every packed page hash. Each stage also runs the
existing per-pixel darker-team check, which proves the postprocess changed
only team-painted RGB, not the mask, alpha or frame metadata. The rest stage
additionally runs the 256-frame all-facing checker.
