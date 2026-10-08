# R59: no visible lance while shooting

Author: "The spear can't be visible while shooting. It's just going to clip
with everything unless we add some physics, which I don't think is necessary.
Other than that, these look good" (2026-10-07).

R58 motion is 3D-approved with this visibility correction outstanding. R58 media
and receipts remain unchanged. No in-game version exists. This is an offline
equipment-visibility correction only; body, hands, motion, timing, materials,
shield carry and R51j/R52/R56 horse armor are protected.

The R51 shooting assembly's `enforce()` restores each appended object every
frame, and its state callback clears `extra_hidden`. A one-time hide or an
initial `extra_hidden` addition would therefore be overwritten. This separate
candidate wraps the actual equipment enforcement callback: run original policy,
then hide the owned lance and descendants/known R46–R48 ornament namespaces.
The rule affects this shooting scene only, not idle or melee loadouts. Keep the
lance source asset for those actions. No new lance physics is required while
shooting; any earlier back-lance ornament simulation proposal is superseded.

Reproduce the historical visible-lance state and corrected hidden state after
every sampled pose; compare the entire scene's visibility changes and object
transforms. Only the lance family may change visibility. Complete all 16
four-second standing/riding actions with 46 samples each, including recovery.
Original motion checks/approval remain credited; these new checks specifically
test visibility and protected transforms, not new anatomical or collision claims.

Run headlessly from the shared source repo using its `run_blender.ps1`, the
uniform-scale reference Blender scene, and this folder's absolute `review.py`
path. Output: `D:/CodexArt/shcde-mameluke-design/design_r59/`. Compose using
`design_r57/compose.py` with that output directory as its argument. The live
`.blend` is an initial-pose assembly, not a baked timeline bank. Preserve the
callbacks and dependencies for later export.

```powershell
# Working directory: C:/Users/danjo/source/repos/shcde-byzantine-mod
$r59 = 'C:/Users/danjo/source/repos/shcde-mameluke-design/art/mameluke/design_r59'
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script "$r59/review.py" -Tag mameluke_r59_hidden_lance -TimeoutSec 3600
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' 'C:/Users/danjo/source/repos/shcde-mameluke-design/art/mameluke/design_r57/compose.py' 'D:/CodexArt/shcde-mameluke-design/design_r59'
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' "$r59/package.py"
```

Export lesson: select visibility for the complete action after the final
equipment/pose update. Do not manually erase rendered pixels or delete the
weapon asset. Reuse the approved whole-pose cache; no remount search, animation
rewrite or cloth rebake is part of a visibility-only correction. The saved
Blender setup hides the lance for rendering; it retains the source asset.

The Downloads zip contains recipes, native review media, the initial-pose scene
and sampled motion input, with CRC/SHA checks. Reproduction still requires the
source repositories and their documented large assets/caches. It is a review
backup, not a standalone animation/game package.

Status: complete native visibility correction; author review pending. No sprites,
runtime changes, game launch or deployment. Codex self-review only.

Results: all 16 full four-second actions rendered (640 native animation frames
plus 32 full-draw game/side proofs). All 736 sampled visibility regressions pass:
the historical policy makes the lance visible, the new callback hides it, all
object transforms remain exact and no unrelated object's visibility changes.
Only `Mameluke_Arabic_Lance_R42` is present in this shooting assembly; separate
ornament meshes were not appended, so there are no imported ornaments to hide.
The source assets and approved-motion dependencies remain hash-identical.
R56 live fitting repeats its approved 32 samples within 0.000060 mm.

Self-review: native before/after full draw, complete stationary/riding forward
phase sheets and the final eight-aim proof sheets. Numerical/visual self-review
does not replace the author's verdict on corrected visibility or later game QA.
This change adds no new anatomy, contact, physics or runtime acceptance claim.
