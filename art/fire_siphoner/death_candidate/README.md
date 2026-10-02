# Fire Siphoner death candidates

> **Latest review, 2026-10-02:** the author accepted the R1 forward/melee
> **body motion**, rejected its abrupt siphon drop, and requested a ranged redo.
> R1 stays immutable as history. See [R2 correction](r2/README.md) for the new
> review candidates; no whole death action is approved or installed yet.

2026-10-02: author requests death animations, the accepted small arrow from the
Hospitaller knight, a ground blood pool in the final pose, and ragdoll physics.
Preserve the current Fire Siphoner model, materials, fingers, idle/run/bash work.
Source is unchanged `../idle_candidate/r1/fire_siphoner_idles_r1.blend`.

Arrow source is `shcde-military-orders/out/hospitaller-trial/hospitaller-arrow-death-r2-larger.blend`,
SHA recorded by `intake_arrow.py`: accepted R2, not an earlier oversized arrow.
Transfer only its procedural arrow mesh/material constants, x0.4 to convert the
knight's x2.5 authoring units to this uniform body. No knight meshes transferred.

Candidate set: an arrow collapse that rolls onto the side, and a forward/plain
collapse. These are new Fire Siphoner candidates, not edits to the Knight.
Human CC0 [Quaternius UAL1](https://quaternius.com/packs/universalanimationlibrary.html)
`Death01` / `Fixing_Kneeling` supply the coordinated lead-ins. The adapted clips
keep the existing two-hand weapon grip until release, then constrained Blender
Bullet proxies supply the body collapse. Results are baked onto the existing rig.
Proxy dimensions/limits are authoring approximations, not certified biomechanics.
No live physics in-game or automatic artistic approval.

Headless only. Multi-angle Cycles review before sprite export; no runtime,
install, game launch, model/material repaint, cloth implementation or finger
deformation in this round. Preserve rejected probes and report actual coverage.

## Review assets and phases

- `r1/fire_siphoner_arrow_death_r1.blend`: `FS_Death_Arrow_R1`.
- `r1/fire_siphoner_forward_death_r1.blend`: `FS_Death_Forward_R1`.
- Both have 120 frames at 30 fps for this review. Arrow release is frame 21;
  forward release is 29. Corpse pose is fixed from 90 through 120.
- Held and dropped siphon are separate objects with paired actions and constant
  visibility keys. Arrow is attached to the evaluated chest, not the head/root.
- The ground blood contour becomes visible at frame 90. It is world-space
  geometry at ground +1.5 mm; it does not tilt with the body. This is a blood
  graphic, not fluid simulation.
- `*_three_quarter.gif`, `*_side.gif`, `*_sprite.gif`: actual Cycles renders with
  existing sprite lights and R22 red team tint. Four-second review clips including
  the final hold. `*_phases_*.jpg` and `*_corpse_views.png` supplement the GIFs.
- Render timing is not a carrier/export mapping. Neither candidate is installed
  or author-approved yet. Plume and scale skirt remain rigid/skinned.

## Actual physics scope and corrections

Twenty connected rigid proxies collide with the floor. Joint translations are
locked; relative rotations are bounded. Body/body proxy collisions and
body/siphon proxy collisions are disabled: intersecting approximate hulls kicked
the actor into the air. The body is reconstructed with existing bone lengths,
and its evaluated visible geometry receives upward-only floor correction.
The largest integer correction is about 165 mm for the side collapse and 92 mm
for the forward collapse, because the rigid skirt is not simulated cloth. These
numbers are a limitation to review, not proof of natural motion.

The dropped weapon's Bullet rotation and vertical fall are retained. A **separate
art-directed layer** moves it 650 mm toward the open left side over six frames
with a smoothstep. This clears the body; it is not a solved physical interaction
between the body and weapon. The exact layer is in each receipt. An attempted
small kinematic velocity bias did not change the local baked drop trajectory, so
we do not claim that bias solved the contact problem.

Preserved rejected probes in `r1/history/` include the exploding proxies,
initial flying weapon, and weapon/body contact bake. A braced kneeling result
was also rejected because the head never settled low enough. The forward version
uses an earlier kneeling pose, freer upper-arm collapse and release-pose weapon
floor clearance. Do not reintegrate old candidates based on their filenames.

## Fresh saved-file checks

`audit.py` reopens the unchanged source and saved candidate. It checks all 51
original mesh/UV/weight/material-slot fingerprints, 347 original actions, 75
materials, 40 packed images, bind transforms, modifiers, parents, finger poses
and bone scales. There are 477 quarter-frame samples over frames 1–120.

Latest local results (full reports: `r1/*_fresh_audit.json`):

| Check | Arrow | Forward |
| --- | ---: | ---: |
| Minimum sampled visible geometry above ground | 0.760 mm | 0.507 mm |
| Maximum held grip error before release | 0.000695 mm | 0.000683 mm |
| Maximum posed length drift | 0.00293 mm | 0.01281 mm |
| Released siphon triangle crossings with tested body/gear | 0 | 0 |

Posed length tolerance is 0.1 mm, with unchanged local bone scales and rest
matrices independently checked. The earlier 0.01 mm gate failed on a 0.010067 mm
floating-point drift in the forward clip; it was not an actual edited bone length.
Contact tests use torso/skirt, legs, feet, head and helmet at integer frames from
release +2 to 90. First two release frames, containment, continuous collisions,
garment self-contact and comprehensive anatomical limits are **not certified**.
The corpse hold, arrow chest-relative mount, pool height/visibility and original
pre-release two-hand grip are explicitly checked. Numerical success does not
replace the author's visual review.

## Reproduce locally, headlessly

Requires the exact current idle source and external Knight source above, Blender
4.4 for this unit, Blender 5.2 to read the Knight file, and Python with Pillow.
The source models are local prerequisites; the JSON/script checkpoint alone is
not a redistributable model package. The sources' SHA-256 values are recorded in
the receipts and arrow intake JSON.

1. If regenerating the arrow JSON, run `intake_arrow.py` through headless Blender
   5.2. It opens the external Knight source and writes `r1/knight_arrow.json` only.
   The same arrow JSON is already staged here; do not import the Knight's meshes.
2. From the repository root, regenerate the donor JSON if needed:

   ```powershell
   & ./art/fire_siphoner/run_blender.ps1 -Blend art/fire_siphoner/idle_candidate/r1/fire_siphoner_idles_r1.blend -Script art/fire_siphoner/death_candidate/prepare.py -Tag fs_death_donors
   ```

3. Run these steps sequentially for each `$kind` (`arrow`, then `forward`):

   ```powershell
   $kind = 'arrow'
   & ./art/fire_siphoner/run_blender.ps1 -Blend art/fire_siphoner/idle_candidate/r1/fire_siphoner_idles_r1.blend -Script art/fire_siphoner/death_candidate/simulate.py -Tag "fs_death_${kind}_physics" -ScriptArgs $kind
   & ./art/fire_siphoner/run_blender.ps1 -Blend art/fire_siphoner/idle_candidate/r1/fire_siphoner_idles_r1.blend -Script art/fire_siphoner/death_candidate/build.py -Tag "fs_death_${kind}_build" -ScriptArgs $kind
   & ./art/fire_siphoner/run_blender.ps1 -Blend "art/fire_siphoner/death_candidate/r1/fire_siphoner_${kind}_death_r1.blend" -Script art/fire_siphoner/death_candidate/audit.py -Tag "fs_death_${kind}_audit" -ScriptArgs $kind
   & ./art/fire_siphoner/run_blender.ps1 -Blend "art/fire_siphoner/death_candidate/r1/fire_siphoner_${kind}_death_r1.blend" -Script art/fire_siphoner/death_candidate/render.py -Tag "fs_death_${kind}_render" -ScriptArgs $kind
   ```

4. `python art/fire_siphoner/death_candidate/compose.py` arranges the rendered
   frames only. For a short still proof before rendering the full clip, invoke
   the runner **inside PowerShell** with `-ScriptArgs @($kind,'--proof')`.
   Passing this array through another `pwsh -File` command misbinds `--proof`.
5. Confirm both Blender audit exit codes and review the complete GIFs/contact
   sheets. Keep approval separate from the later eight-facing sprite export,
   runtime action routing, sound and installation steps.

All saved scenes and long render-frame directories remain local. The tracked
scripts, bake data, provenance and receipts form the reproducible checkpoint.
