# Hoplite final export

The author accepted the current animations and all six patterned shields on
2026-10-01: “excellent, I think that's all the patterned variants and that covers
every animation, the next step is to get it all game-ready”. The approval ledger
remains `../APPROVALS.md`; this export does not reopen those decisions.

The author's subsequent correction supersedes the two R2 cross layouts: R3
cross arms reach the shield-face boundary, and the disks/B glyphs sit halfway
between the cross and outer face along both axes. B shapes are translated without
stretching; disk radius is unchanged. The requested red/blue and native-scale
preview was delivered before resuming export, as explicitly instructed. This
records the instruction to continue, without claiming separate post-preview approval.

Seven shields (plain plus six patterns), each with clean-shaven and black-bearded
versions, give fourteen appearances. A soldier's saved global identity selects
the shield and beard independently and consistently across every animation.
Existing Hoplite speech and custom spear impacts remain in the installed mod.

## Coverage and recipe

Each appearance has 2,110 frames: main carrier 1,270, alert 240, relaxed rest 256,
dig/fill 120, run 128, and ladder climb 96. Total: 29,540. Main includes walk and
in-between poses, the native alert/rest fallbacks, celebrate, all three melee
heights, and backward, forward and arrow deaths. Filling uses the existing reverse
dig mapping. All eight facings use one camera, scale, ground pivot and lighting.

`inputs.json` freezes accepted model/action/helper hashes. Cycles uses 64 samples,
no denoising, fixed seed, Standard view transform and the approved Hoplite lighting.
The stock team-color shader receives fixed gold/pattern paint and a separately
masked team field. Atlas import retains the installed 0.9 sprite scale.
The rest renderer applies the authored left-finger rows at every phase. The
shovel and soil use the bounded brightness correction requested earlier.

The preservation audit caught a full-B4 melee selection in the initial export
trial. That trial is superseded. The delivered recipe uses B3 with **only phase 4
from B4**, exactly matching the approved installed attack composition. It changes
no source clips. Earlier packed trials are retained under ignored
`out/superseded_full_b4/`, outside the delivery package.

Run uses all sixteen accepted poses over 36 game ticks / 900 ms. It replaces only
moving, exact-tagged Hoplites in native walking slots. It writes no native speed,
orders, AI state or animation counters. Ordinary Pikemen retain their stock art.

Climb art uses the approved three-limb motion, right-hand spear and back shield.
Export removes the preview's extra pelvis ascent because native world position
supplies movement up the wall. No preview ladder is in the sprites. The existing
native ladder detour remains optional (`Hoplite/LadderMode` defaults to `Off`).
Angled ladder fit, ascent/descent, arrival and ladder destruction still require
an author-run game check. There is no separate authored ladder-fall animation.

## Reproduce

From the isolated export worktree root, with Blender 4.4 and the bundled Python:

```powershell
& art/hoplite/game_ready_r1/render_pool.ps1
& art/hoplite/game_ready_r1/pack_ready.ps1
$hopliteRuntimeRoot=(Resolve-Path '../shcde-byzantine-mod').Path
& art/hoplite/game_ready_r1/build_runtime.ps1 -RuntimeRoot $hopliteRuntimeRoot
python art/hoplite/game_ready_r1/package.py --finalize --runtime-root $hopliteRuntimeRoot
& art/hoplite/game_ready_r1/check_runtime.ps1 -RuntimeRoot $hopliteRuntimeRoot
python art/hoplite/game_ready_r1/check.py --report art/hoplite/game_ready_r1/out/package/checks.json
python art/hoplite/game_ready_r1/package.py --finalize --runtime-root $hopliteRuntimeRoot
python art/hoplite/game_ready_r1/archive.py
```

The pool uses three hidden, low-priority, two-thread Blender processes with
separate appearance outputs. It resumes only matching fingerprints; no beauty
frames are shared between appearances. Geometry/shadow preflight is shared only
between identical poses, camera and beard states, with the corrected melee recipe
required for melee reuse. The established finisher adds ground shadows and
cutaway masks; the established packer verifies every crop by pixel round-trip.

`package.py --finalize` assembles the completed variants, default plain appearance,
portrait, index, hash inventory and DLL. It does not re-run finishing. The final
receipt also records the compiled runtime source snapshot and offline check result.

## Installation and rollback

`out/package` is the deliverable. `install.ps1 -DryRun` verifies the complete
candidate and every file in the existing installed receipt without writes.
The ZIP extends the existing Byzantine preview installation. Use the repository
installer below with its package path; speech and spear sounds remain installed.
Installation backs up the Hoplite folder, DLL and receipt before replacing them,
and hashes every other BepInEx file before/after, including other units, speech,
custom impacts and user config. The game must be closed and is never launched.

```powershell
& art/hoplite/game_ready_r1/install.ps1 -DryRun
& art/hoplite/game_ready_r1/install.ps1
& art/hoplite/game_ready_r1/rollback.ps1 -BackupPath <reported-backup-folder>
```

Rollback verifies the backup and current receipt and refuses to overwrite a
later installation. The release DLL must include the current shared runtime
changes from other chats; an older isolated-checkout DLL must not replace them.

## In-game evidence still needed

Offline checks cover every atlas slot, source/page/table hashes, decoded masks,
finite pivots, saved-ID appearance persistence, run phase selection, ordinary
Pikeman guards and references to the installed game APIs. These checks do not
establish in-game timing, appearance, collision freedom or angled-ladder fit.

The author-run check should cover a mixed army in two team colors, save/load,
movement/stop/rest/combat/deaths, dig and reverse fill, and existing spear sounds.
Compare ordinary Pikemen beside Hoplites. Ladder testing should explicitly use
the optional native route and cover climbing, top arrival, descent and destruction.
Any remaining correction should be scoped to the observed game-scale problem.

## Completed delivery

See `RELEASE.md` for the validated 29,540-frame package, main runtime art update,
installation receipt and rollback backup. The game was not launched.
