# Approved angled Hoplite climb — 2026-10-02

Author: “That looks right, get it in-game.” The 3D review in commit `7ce88fd`
is accepted, including the 30-degree lean from vertical and visible within-cycle
ascent. This export changes only the private ladder art for all fourteen shield /
beard appearances and the default plain copy. The original release stays intact.

`inputs.json` freezes the reviewed source motion, seven appearance scenes,
helpers and original appearance renderer. The approved Round 3 source hash takes
precedence over the earlier release's motion freeze. Other source hashes are
checked allowing only LF/CRLF serialization differences. No source scene or
local joint/finger pose is edited or saved. The renderer replaces only the old
flattened `Ladder` wrapper, applying the approved whole-rig rigid transform and
preserving the 0.30 m source rise. Cycles uses the release's lighting, materials,
team masks, 64 samples and OptiX; the preview ladder is never exported.

## Native movement and cycle seam

The fingerprinted native `FUN_18019AB10` advances height by ±15 and changes the
horizontal sprite offset at `GameUnit + 0x58` by ±[2,3,2,0,-2,-3,-2,0] per rung.
The isolated native tests verify these values in ascent and descent in all eight
facings. The native draw bridge `FUN_1801A13C0` emits that offset in type-53's
`tele_x_adjust`; `GameMap.addUpdateChimp` applies it through `getSpritePosVector`
at offset/32 world units. The height also reaches Unity at height/32. At 64
native pixels/world unit, one ascending rung is [4,6,4,0,-4,-6,-4,0] pixels
sideways and 30 pixels upward. These are local binary/decompilation findings.

The 0.9 sprite scale means the source's projected rise alone is smaller than the
native step. `pack.py` adjusts normalized pivots by the difference between the
native displacement times source pelvis progress and the already baked 3D rise.
It preserves all color/mask pixels, silhouette, limb poses, static lean and PPU.
The next phase-1 frame therefore joins the next native rung without undoing the
completed rise. Phase 12 is at approximately 95% of a rung; the remaining 5%
crosses the cycle boundary. Descent reverses the same frames and displacement.

## Reproduction and evidence

With the bundled Python / Pillow / numpy, from the repository root:

```powershell
python art/hoplite/game_ready_ladder_r3/prepare.py
python art/hoplite/game_ready_ladder_r3/run.py
dotnet run --project runtime/preview/ladder-checks/LadderChecks.csproj -c Release
python art/hoplite/game_ready_ladder_r3/stage.py
python art/hoplite/game_ready_ladder_r3/review_packed.py
& art/hoplite/game_ready_ladder_r3/check_runtime.ps1
python art/hoplite/game_ready_ladder_r3/finalize.py
& art/hoplite/game_ready_ladder_r3/install.ps1 -DryRun
& art/hoplite/game_ready_ladder_r3/install.ps1
```

Render queue: three hidden two-thread Blender processes, separate outputs;
`--pack-only` resumes after completed rendering. Finish/cache code and packer
come from the existing pipeline. Do not overwrite a prior packed/staged candidate.
`receipt.json` binds frozen inputs, recipe hashes, complete before/after unit
inventory, native checks and decoded package checks. `decoded_checks.json` checks
all 29,540 frames / 84 appearance tracks; 1,344 unique climb frames are new.
Packed-pixel two-rung seam and eight-direction proofs are in
`../review/ladder_installed_r3_2026-10-02/`. They are offline sprite composition,
not captured game footage. They were visually inspected before installation.

Installation copies only 61 ladder/inventory files to the game and repository
mirror, with a rollback backup and before/after hash verification. Runtime,
voice/spear banks, configuration, other actions and other units are preserved.
`installation.json` records the actual install and rollback path. Ladder access
stays Enabled in the existing configuration. No game launch is performed.
Live fit to an actual ladder, descent arrival and ladder destruction remain for
author-run playtesting; offline native movement and sprite checks do not prove
those complete live scenarios.
