# R37 uniform cape-weight media fork

Scoped media fork. Both earlier 4,380-particle coefficient trials remain separate failed
experiments; this fork does not overwrite their recipes or any R36 evidence.
Root owns the new 88x37 same-fitted-surface native simulation. This media fork
changes no original body, carry walk, purple/gold appearance, equipment or rig.

The new sheet has 3,256 vertices, 3,132 quads, 6,264 fixed oriented triangles and
eight original pin IDs `[0,1,17,18,19,20,35,36]`. It retains the fitted 1,554
original surface vertices, original bindings and same-surface UVs according to
the separate input receipt. Input preservation and the effect of changed
particle layout require actual receipts, not this README's planned contract.

No render may run before root selects/freezes the exact new native candidate.
The fresh uniform checker is explicitly pinned: SHA256
`644ef8a542b8eba798ecc92210bb30fedcfb36d1477625584977165919d3ef1f`,
with its new contact gate pinned at
`6d191f57d193567fc79f6e90134e94842f376d1aad7ab2b20af3ad630fcddd3d`.
Do not select an older checker implicitly or copy a historical FREEZE here.

The selected current native input is `uniform_v1/Lord_R37_Cloaked_Walk.blend`,
SHA256 `cf2dbb7905a9c83be2d3a02f9ea6a91116cf0ad6ae6500388718d7589be1a092`.
Its actual native window is 840..960 (961 recorded samples), replayed on the
unchanged actor at scene 240..360. Root authorized only the matched diagnostic
triplet initially; a complete bank requires its separate visual-review dispatch.
The actual 48.218 mm loop reset remains OPEN. No synthetic closing sample.

Explicit planned authority:

- Native root `C:/CodexArtBackups/lord-varangian/walk_cloak_r37`.
- Candidate `uniform_v1/Lord_R37_Cloaked_Walk.blend`.
- Replay `Lord_R37_Native_Cape_Replay`.
- Media root `D:/CodexArtWork/Lord_Cloak_Weight_R37` only.
- Full bank `media_uniform_v1`; diagnostic bank `media_uniform_v1_diagnostics`.
- Downloads `C:/Users/danjo/Downloads/Lord_Cloak_Weight_R37`.

The production lights, four cameras, private wool tint, purple/gold material-slot
protection, sizes, GPU settings, complete 60-frame 30 fps two-second playback,
H264 transport and pixel guards are inherited unchanged from the previous
fork. The saved fixed base sheet must be checked against the new uniform
connectivity checker at 121 integer plus 120 half-frame replay phases before
its intact 2 mm Solidify shell; no native save or Cloth resimulation is allowed.
The renderer hashes the actual build/source/setup/raw/actor phase authorities
and selects no latest file. No synthetic loop closure or playback slowdown.

After final freeze and root's explicit matched-diagnostic dispatch:

```powershell
$media = Join-Path (Get-Location).Path 'art/lord/varangian_base/walk_cloak_r37/media_uniform_v1'
$blender = Join-Path $env:ProgramFiles 'Blender Foundation/Blender 4.4/blender.exe'
$candidate = 'C:/CodexArtBackups/lord-varangian/walk_cloak_r37/uniform_v1/Lord_R37_Cloaked_Walk.blend'
& $blender --factory-startup -b $candidate -t 2 --python-exit-code 1 --python (Join-Path $media 'render.py') -- --candidate $candidate --diagnostic-stills --still-samples 16
```

This gives only rear/right-side scene 330 and rear-quarter scene 282 at 640x720,
with saved actor phase to actual raw simulation phase mapping. A still does not
establish reduced bounce or a complete walking bank.

After explicit authorization for the full four-view bank:

```powershell
& $blender --factory-startup -b $candidate -t 2 --python-exit-code 1 --python (Join-Path $media 'render.py') -- --candidate $candidate --view all --samples 8 --still-samples 16
py -3 -B (Join-Path $media 'package_video.py')
py -3 -B (Join-Path $media 'compose_overview.py')
py -3 -B (Join-Path $media 'compare_side.py')
```

These are serial commands. Full review provides four MP4s, a 2x2 overview, five
stills (including blue rear), and twelve actual decoded-frame contact sheets.
The side comparison places the frozen R36 right-side video on the left and
R37 on the right, at the same actor phase/camera/lights/tint and playback. Both
halves of all 60 decoded paired frames are pixel guarded and compared to the
actual source MP4s. Three additional sheets cover all pairs. Each delivery file
is under 5 MB. `SIDE_COMPARISON.json` is separate from the original transport
receipts; geometric clearance, self-contact, loop closure and cloth naturality
require independent review and the author's verdict.

`--resume` preserves receipted output only when the source/profile/camera/recipe
hashes match. Changed settings need a fresh bank. Before final dispatch create
a new FREEZE binding these eight production recipes, the separately hashed
comparison tool, actual selected native recipe/setup/build/raw/candidate/input
and checker, unchanged runtime/dependencies and real input/storage probes.
No frozen recipe edits after dispatch. No native saves, GIFs, ZIPs, sprites,
game writes, deployment or desktop use.
