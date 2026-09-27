# Border Rider carrier art readiness

Run `py -3 art/border_rider/slot_plan.py` to validate the authored motion files
and the complete **planned** two-layer Horse Archer slot coverage. This does
not render an atlas or install anything. For every planned slot, use
`py -3 art/border_rider/slot_plan.py --json <scratch path>`.

| Native block | Source art | Private rasterized slots |
|---|---|---|
| Ride | `mounted_gallop` (32 samples, 16 phases plus `x`) | Eight facings, both layers complete |
| Idle | `idle` (32 phases) | Eight facings, both layers complete |
| Standing shot | `shot` (32 rider phases), `idle` (32 horse phases) | Eight facings, shared shot rider and standing horse complete |
| Riding shot | Shared `shot` rider, `mounted_gallop` horse (32 samples) | Eight facings, shared shot rider and moving horse complete |
| Spear melee and building attack | `melee` (18 phases; hits at 8, 17) | Eight facings, both layers complete |
| Plain fall | `death` (24 phases) | Eight facings, both layers complete; no blood pool |
| Arrow fall | `death_arrow` (24 phases) | Eight facings, both layers complete; no blood pool |

All listed motions have contact sheets and 40 fps timing movies in `review/`.
`native_scale_review.py` recomposes selected existing renders at one common
256 px canvas and ground pivot; its output is `review/native_scale_review.png`.
The `mounted_walk` candidate also exists, but the native Horse Archer carrier
has **one ride block**, not separate walk and gallop blocks. The faster gait is
the current proposed choice for the Border Rider.

The horse file uses its own coat-colour selection; team colours must live on
the rider layer. In the shooting states, the horse layer must contain horse,
saddle and rider's lower body while the rider layer contains the upper body.
The rider layer's shot slot 272-527 is used both standing and moving, including
when the horse faces differently from the target. `shot` and `shot_riding`
currently have separate review candidates, not two available in-game blocks.
The **proposed single rider-layer source is `shot` at its reference saddle**:
its recorded bow clearance is 23.1 cm and it has no bow/horse or arrow/horse
crossings in the standing proof. `shot_riding` remains a motion reference, not
a second slot. `render_shared_shot_proof.py` puts phase 20's one upper-body
sprite over standing and four galloping horse poses, at one native pivot, to
test this choice. All phases and all horse/rider facing combinations still
need QA before packing. The game's managed renderer appears to ignore rider `x` slots,
but the native file contains them; the plan includes them for completeness.

The stable virtual-unit key is `byzantine:border_rider` (the shared integration
contract in `runtime/GARRISON_INTEGRATION.md`). This art draft does not create
the identity, implement its purchase, or replace a stock Horse Archer. The
structures/Garrison work is owned separately.

## Layer proof (2026-09-26)

The fixed-scale proof sheets are `review/layer_proof_sheet.png` and
`review/shared_shot_layer_proof.png`. The first rebuilds Gallop from the
procedural source rather than relying on an inactive action surviving in the
saved .blend. At native pixel scale the horse+legs/rider composition differs
from the full 3D render in 472 of 65,536 pixels at facing 1 and 333 at facing
3. The differences are small occlusion edges, with no apparent seat gap.
The second uses **one** held-draw upper-body sprite over a standing horse and
four gallop poses, at facings 1 and 3; the seat join remains visually coherent.
The full authored shot reports in `data/actions.json` recorded no bow/horse or
arrow/horse crossings at any sampled update and minimum bow clearance of
23.1 cm standing and 25.4 cm riding. The packed candidate now passes
all-phase slot, alpha and pivot round-trips. Native-pixel shot, death and all
64 split-facing pairs are in `review/`; extreme opposing shot directions still
need live motion QA (see `TURN_AUDIT.md`).

The private atlas pipeline is `render_private_frames.py` (five resumable,
single-process modes: `mounted`, `idle`, `death`, `death_arrow`, `actions`),
`pack_private_atlas.py`, then `review_private_atlas.py`. The frame writer uses
the native slot names **only inside** `art/border_rider/_work/private_frames`;
there is no stock atlas replacement or game install. It snaps the ground pivot
to an integer pixel and asserts that the first output has visible alpha. The
living/action modes use a 256 px canvas; the two deaths use 512 px because the
fall spreads beyond the smaller view. All are rendered at **57.37 px/m** with
the same world-ground pivot: (128,185) on 256 px and (256,313) on 512 px.
The packer uses each mode's pivot for its tight crop and rejects missing,
empty or edge-clipped frames. Its page index keeps the sparse 0-1455 primary
range and `x` alternates explicit.

The 2026-09-26 full rough render produced **1,552 horse/lower and 1,296
upper-rider frames**, all nonempty, all inside their canvases with at least
14 px margin. `pack_private_atlas.py` packed these into horse pages of
4096×4032 and 4096×1024, plus one 4096×3264 rider page. Page heights are
trimmed to their used rows plus a gutter and aligned to 64 pixels; the slot
order, sprite dimensions, world pivots and source art are unchanged. The saved
pages pass lossless crop round-trips against every source frame. The output is in
`_work/private_atlas/{horse,rider}` with `frames.tsv`, colour pages, mask pages
and `byzantine_preview_assets/1` manifests containing page/table SHA-256 hashes.
The horse mask has matching alpha but zero team-colour red. The rider mask
selects the pale tunic skirt and cloth sleeves at 0.76 strength, leaving skin,
tack, belt, spear and horse neutral. Its Blender material-ID pass selects 446
skirt and 1,408 sleeve faces from the shared source rig. The native-size red,
blue and yellow proof is `review/team_mask_proof_native.png`;
`team_mask_pixels.py` converts the ID pass to a mask with exact beauty alpha.
`preflight/BorderRiderPreflight.csproj` compiles the
same `FrameTable.cs` and `BorderRiderSlots.cs` as the runtime and passes exact
slot coverage, page dimensions and hashes for both private layers. The atlas
and raw frames are ignored scratch outputs, retained locally for review; no
game asset was overwritten or installed.

After review, an exact file-for-file copy of those two atlases was staged at
`runtime/preview/out/units/BorderRider/{body_horse_archer,body_horse_archer_top}`.
All ten staged files hash-identically match `_work/private_atlas`. The team-mask
revision changed only the rider `page0_m.png` and `manifest.json` from the
initial staged package: all six horse files, the rider beauty page and its
frame table remain byte-for-byte identical. This is a
checked-in **preview candidate**, not an installed mod. The shared offline
`runtime/preview/checks/PreviewChecks.csproj` passed there, including native
GM 199/194 registration, `frames.tsv` parsing, full sparse slots, and all
page/table hashes. The dedicated preflight also passed both private and
staged directory layouts.

The native-pixel review sheets are `review/private_carrier_native_scale.png`,
`private_sequence_{ride,idle,standing_shot,moving_shot,melee,death,arrow_death}.png`
and `private_cross_facing_{standing,moving}.png`. The living unit keeps a
coherent seat through the gait. The death's first frame lines up with the
living world pivot and its corpse fits. The shared upper rider rotates over
independently oriented horse facings; the extreme direction combinations
look like a rough torso twist and merit in-game QA before final art.

## Rebuild the source-only private atlas

Run these from the repository root, after checking that no user game session
needs the CPU. `run_proof.ps1` launches Blender headlessly, hidden, BelowNormal,
one thread. Existing PNGs of the correct canvas size resume; a size change
rerenders only the affected mode.

```powershell
py -3 art/border_rider/slot_plan.py
pwsh -File art/border_rider/run_proof.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/render_private_frames.py -Name border_rider_mounted -Mode mounted
pwsh -File art/border_rider/run_proof.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/render_private_frames.py -Name border_rider_idle -Mode idle
pwsh -File art/border_rider/run_proof.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/render_private_frames.py -Name border_rider_death -Mode death
pwsh -File art/border_rider/run_proof.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/render_private_frames.py -Name border_rider_arrow_death -Mode death_arrow
pwsh -File art/border_rider/run_proof.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/render_private_frames.py -Name border_rider_actions -Mode actions
pwsh -File art/border_rider/run_proof.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/render_private_frames.py -Name border_rider_mask_mounted -Mode mounted -Extra mask
pwsh -File art/border_rider/run_proof.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/render_private_frames.py -Name border_rider_mask_idle -Mode idle -Extra mask
pwsh -File art/border_rider/run_proof.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/render_private_frames.py -Name border_rider_mask_death -Mode death -Extra mask
pwsh -File art/border_rider/run_proof.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/render_private_frames.py -Name border_rider_mask_arrow_death -Mode death_arrow -Extra mask
pwsh -File art/border_rider/run_proof.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/render_private_frames.py -Name border_rider_mask_actions -Mode actions -Extra mask
py -3 art/border_rider/pack_private_atlas.py
dotnet run --project art/border_rider/preflight/BorderRiderPreflight.csproj -c Release -- art/border_rider/_work/private_atlas
py -3 art/border_rider/review_private_atlas.py
```

To stage for shared preview checks, copy only the verified `horse` and
`rider` output folders to
`runtime/preview/out/units/BorderRider/body_horse_archer` and
`.../body_horse_archer_top` after verifying both destination paths and their
expected file sets. Then run
`dotnet run --project runtime/preview/checks/PreviewChecks.csproj -c Release`.
The ten approved packed files are force-added despite the broader `out/`
ignore rule, and the local `.gitattributes` rule preserves LF `frames.tsv` bytes
so the manifest's table hash remains valid after checkout. Do not point either
operation at the game install.

**Remaining work:** approve the rough art (including the missing blood pool
and extreme aiming turns),
and live-test the separate-unit identity and recruitment route. The current
private atlas is a reviewable source artifact, not an installed unit.
The measured slots, timing, layer order and unanswered live-trace questions are
in `art/hoplite/CARRIER_HORSE_ARCHER.md`.
