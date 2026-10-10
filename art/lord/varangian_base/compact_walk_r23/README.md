# Lord compact carrying walk R23

Author2026-10-10: "Let's see the animation"; the preceding R22 static pose
"Looks good at first glance". This is preliminary pose feedback, not motion,
cloth or game approval. R22 appearance SHA256
`236122013c23318be32d459a9da263b7abb8c5bd389576502c020d24c7d8e92e`
is frozen, as is the original R21 full-body walk. No game/desktop/install.

## Scope

Carry the mace closer to the chest, with the bent/tucked elbows from R22,
through the entire existing two-second walking cycle. Keep the human-authored
Quaternius CC0 walk adaptation's legs, hips, torso, head and original finger
poses. No one-bone/wrist fix; both complete arm chains are fitted together to
the two real palm sockets and a single rigid weapon transform.

The saved scene contains a new action copied from `Lord R19 native60Hz walk
clock`; only the actual VG_ANAT arm controls are replaced. All old action
curves remain intact. New keys span240–360 at60Hz; GIFs sample240–358 at30fps
so the repeated endpoint isn't held for an extra display frame.

As documented in R22, this rig does not contain the old LORD_R7 guard profiles.
The actual native VG limits and rest are sealed, not reset or widened. Every
pose is checked before keying: actual evaluated grasp, source finger bases,
raw control bounds, no stretching and shortest quaternion steps. These are
implemented case protections, not a universal anatomical guarantee.

The original native simulated cape replay is retained exactly. This is not a
new cloth solve. Half-native-frame saved checks compare the complete protected
body, original fingers, unchanged mesh/materials/UV/weights, old actions,
actual two-hand grasp and weapon transform. Whole native-frame checks report
the actual cape against arms, donor sleeve/gloves and mace. Existing shoulder
and hand/bracer seam defects are still open; no all-model clearance claim.

## Recipes

Headless `art/lord/animation_review/run_review.ps1`, fresh external output
folder for each run, source/candidate pinned in `PROPOSED_REVIEW.json`:

- `build.py`: complete paired carry fit and separate action; no mesh edits.
- `audit_render.py`: reopen both scenes,241 half-native-frame checks,
 121 native-frame cape-contact checks and full front/quarter/side30fps renders.
- `package.py OUTPUT`: actual render GIFs and all-frame sheets in Downloads.
- `prepare_commit.py OUTPUT`: exact owned records/rows, preserving other chats.

The side camera also has an independent `render_view.py` batch, with identical
lighting/sampling and pinned saved scene. The combined audit/render job is stopped
only after its front/quarter batches finish to avoid rendering that side twice.
`consolidate.py` copies completed source pixels and audit into a separate folder,
verifying every copied frame hash. The intentionally interrupted job/log stays
archived; it is not a failed body solve or an omitted camera.

Review every rendered phase on the sheets, the entry/wrap and the side view.
Numbers establish limited preservation/attachment checks; the author judges
whether walking/carrying looks natural. Export and in-game acceptance remain open.

## Retained failures

External archive: `C:/CodexArtBackups/lord-varangian/compact_walk_r23`.
Logs: `art/varangian/_scratch/logs/Lord_Compact_Carry_Walk_R23*`.

- V1/V2 rejected by a quaternion-sign diagnostic: a smooth0.326-degree change
  was represented as359.674 degrees. The actual joint didn't flip. Compare
  equivalent rotations using absolute normalized quaternion dot, retaining the
  original2-degree-per60Hz bound. V2 exact rejected step/recipes are preserved.
- V3 fitted the complete cycle but incorrectly assumed an Euler-mode weapon.
  The existing mace uses quaternion mode. V4 keys its original mode with sign
  continuity; never change the native object mode to suit the script.

No failed candidate replaced the original model/action or touched the game.

## Cape clearance regression — not ready for export

The actual source comparison at121 native frames is zero cape contacts for
arms, donor padded torso, glove/background mesh and mace. The compact carry
retains zero actual bare-arm/mace crossings but introduces up to83 donor
sleeve/cape and97 glove/background/cape triangle pairs. This is a reproduced
regression, not an inherited-clearance exemption or a passed cloth check.
`source_contacts.py` and retained raw source/candidate samples record it.
The motion is offered for author direction only; fitting/re-simulating the
cape to the tucked equipment is required before export or promotion. Current
human-motion/body/grip checks do not close the garment issue.
