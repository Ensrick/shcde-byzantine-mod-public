# R58: corrected eight-direction bow review

Status: complete native 3D review bank; author review pending. No sprites or game deployment.
See `CONTACT_REVIEW.md` for the original lance-contact failure and acceptance
contract. R57's original images remain historical; they are not the correction.

This round preserves the current Mameluke body, hands, armor, horses and all
donor bow motion. It adjusts only the rigid slung-lance mounting transform.
The complete four-second stationary actions from R57 are sampled at 10 FPS;
their whole-body relative poses are reused for riding with the original
Border Rider lower-body/carry composition. No limb is independently posed.
Critical unsampled indices use the original continuous donor callback.

Before mounting changes, compare cached replay to the original source on all
eight aims in both modes: full bone matrices, bow/nock and actual glove/armor
mesh positions. Reproduce the failed rear-frame 48/75 contacts. Build a union
of the actual bow, string and visible-arrow surfaces in the rider spine frame.
Try bounded rigid mount changes only; preserve the staff's original shape and
length and reject bow/string/arrow or back-shield crossings. Finally evaluate
all 46 review/critical samples of each of the 16 complete actions and render
each full four-second loop. Numerical clearance remains a finite sampled test;
it does not replace the author's visual review or cover every body/horse volume.

Riding uses the restored R51j physics with the R52 tail ribbon. Standing uses
the original horse-bound stationary surfaces. R56 saddle underlap remains a
live fitting dependency and must reproduce the protected stride. No new bake
or flattened horse geometry is introduced. Lance ornaments and the pre-existing
rear cloth loop seam remain separate open tasks.

Run headlessly from `C:/Users/danjo/source/repos/shcde-byzantine-mod`:

```powershell
$r58 = 'C:/Users/danjo/source/repos/shcde-mameluke-design/art/mameluke/design_r58'
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script "$r58/review.py" -Tag mameluke_r58_review -TimeoutSec 3600
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' 'C:/Users/danjo/source/repos/shcde-mameluke-design/art/mameluke/design_r57/compose.py' 'D:/CodexArt/shcde-mameluke-design/design_r58'
```

The `.blend` is a live initial-pose review setup; the callbacks, dependencies
and action data must accompany later baking. GIFs contain complete actions at
10 FPS and original duration; source curves remain available at 30 FPS for later
export. Eight relative shooting aims on one horse heading are reviewed here;
eight sprite camera facings and in-game timing/assignment are later stages.

## Completed results

- Eight complete stationary and eight complete riding actions, four seconds
  each: windup, full draw, release and recovery.
- 736 equipped sample checks passed, including the previously failing rear
  frames. No detected lance contact with bow, string, visible arrow or slung
  shield at those samples. This is finite sampled clearance, not continuous
  collision or complete body/horse certification.
- 640 native animation render frames plus 32 full-draw game/side proof stills.
- All 16 whole-pose replay comparisons agree with their original donor within
  2 micrometres for evaluated glove/armor vertices. Bone matrix error is below
  0.000002. The approved R56 live underlap reproduces all 32 stride samples
  within 0.000060 mm.
- Only the rigid carried-lance mount changed: 2 cm outward, 2 cm sideways,
  -10 degrees mounting yaw. Original staff length and all rider/horse motion
  are retained. `mount_fit.json` is the authoritative mounting transform.

Codex self-review inspected both standing/riding side-view aim sheets, forward
and rear riding draw views, and forward/rear complete-action phase sheets. The
proof sheets and complete eight-aim GIFs accompany the author review. Numeric
passes do not mark appearance, animation, export or game behavior accepted.

## Whole-pose replay for faster review

R57's `bow_motion_basis.npz` and JSON companion contain the complete stationary
whole-body poses, ordered bone names and bow/arrow transforms at the exact
10 FPS review times. Keep these paired. R58 rebuilds each whole pose through the
existing source adapter and combines it with the original standing or riding
lower body; it does not key individual joints or interpolate new movement.
Direction wrapper metadata is diagnostic only. The actual core composition
must remain identical, and original-vs-replayed bones, sockets and evaluated
visible glove/armor meshes must be compared before trusting the shortcut.
`replay_and_red.json` records all 16 comparisons and the reproduced old contacts.
Additional critical times use the original continuous donor callback.

This method is for repeat evaluation of existing motion, not a replacement for
authoring, retiming, baking or full-rate export. Cached preview samples are not
a game animation asset. No author acceptance can be inferred from numerical
agreement or contact clearance.

After all 16 actions finish, `package.py` checks 736 equipped samples, hashes
all 640 render frames, verifies the protected baseline/action dependencies,
and writes a CRC/SHA-verified Downloads archive. The archive is a review backup
with recipes, sampled pose cache, media and the initial-pose Blender setup;
reproduction still requires the documented source repositories and their large
asset/cache dependencies. It is not a standalone model package or game mod.
