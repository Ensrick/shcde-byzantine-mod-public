# Border Rider R80 â€” forward shooting while riding

Next review after the author accepted R79's stationary rear action with its visible slung-spear overlap. R79 remains a separate protected checkpoint. This candidate covers one forward relative firing direction and one horse heading; it is not the finished directional bank or installed game art.

## Source and motion

The existing R67 full shooting action supplies the coordinated source poses. Installed UAL1/UAL2/KayKit discovery contains no mounted bow donor. The inherited human-authored rider, bow, shield and horse files remain unchanged, with paths/hashes frozen in the receipt. The gallop comes from the existing registered Kenchoo horse/seat preparation. Its original 32 native gait samples are interpolated with normalized rotations, retaining their source translation/scale. This is an in-place gallop preview; world travel is supplied by the game later.

An initial draft retained R67's 1.95-second playback table and used piecewise native interpolation. The probe found sharp arm jumps at native samples12â€“13 and was stopped before any final images. `rejected_linear_probe.log` records those observations; it is an incomplete diagnostic, not a full passing check or frozen runnable candidate.

The current candidate instead fits straight R67 source keys to R79's continuous native rotation curves, without the rear yaw cache or rear-aim transform. It preserves the original fists/fingers and calibrated complete arm chains. Timing changes to a3.6-second shot and.4-second settled recovery, matching five existing.8-second horse cycles for the preview. The two clocks remain distinct. The exact R74 shield fitting follows the evaluated forearm; no independent shield rotation is added.

That first continuous draft overshot the actual string-reachable draw (local nock roughly0.558m back versus the source full draw0.527m), despite valid source keys. Its exact adapter and failure log are retained as `rejected_unbounded_draw_*`; no final images were emitted. The correction retains the source's calibrated bow-space nock path between its real draw samples and fits the whole right arm around the actual palm target. The wrist is not translated separately and fingers are not edited. The bow keeps the same fixed string-length solver; no infeasible draw is hidden by stretching it.

Upper local motion is composed above the moving lower body. Every weapon, nock and spear is transported by the same evaluated chest frame. The pelvis is matched in the actual rider/horse world frames to the evaluated saddle. Reins remain saddle-side, never held by either shooting hand. Source torso/legs, mesh data, UVs and material signatures are protected; source actions and production sprites are not written.

## Verification scope

The renderer probes every primary native pose and15 additional points at each of three other horse-clock offsets. It checks actual seat position/orientation, whole upper transport, source-fist coordinates, native lengths, separate forearm/wrist twist and bend, nonempty weighted elbow skin against the torso, equipped shield/bow/string/horse contacts and adjacent primary motion. These inherited local rig limits are not clinical ROM, and the finite samples are not exhaustive asynchronous collision freedom. Entry/rest shield-body observations and the inherited slung spear are reported separately; accepted R79 clipping is not mislabelled zero.

The full horse must remain visible from the side and game-facing camera through the entire shot and recovery. Native30fps images produce the MP4 and GIFs; there are no generated bitmap intermediates. Author playback review is required before exporting sprites. Mantle cloth, other firing/horse headings, elevations, native upper/lower occlusion, event timing and runtime integration remain pending.

## Reproduce

From the repository root, use Blender4.4 headlessly and the scoped encoder already installed in the R78 review folder.

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_riding_shot_r80.py `
  -Tag border_rider_r80_review -TimeoutSec 1800
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/probe_riding_loop_r80.py `
  -Tag border_rider_r80_loop -TimeoutSec 1800
$taskPython = 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $taskPython art/border_rider/candidates/shared_mount/compose_riding_shot_r80.py
& $taskPython art/border_rider/candidates/shared_mount/verify_riding_shot_r80.py
```

Status: verified native candidate, pending author playback review. No game launch, desktop control, export or installation.

## Final checks and inspection

All165 samples pass:120 complete primary poses and15 phases at each of three other horse offsets. All240 native672-pixel RGBA frames and frozen source hashes verify. Maximum measured seat-position error is0.00049mm, native upper-body transport error1.67e-6, source-fist coordinate error2.31 micrometres, forearm roll81.77 degrees, wrist twist65.58 degrees, and wrist bends left28.06/right25.69 degrees. Maximum adjacent primary step is16.21 degrees. Fixed-string length error is below0.000000044m; bow centreline lengths and grip vertices remain preserved.

Sampled shield/bow, shield/string, shield/arrow and shield/horse contacts are zero. Torso observations remain at maximum94 pairs in inherited entry/rest fitting; these are not called zero. Back-spear clearance is not newly certified. Weighted elbow skin selections are nonempty and have no torso crossings, with the conservative elbow margins retained.

An independent fresh setup checks five seam samples. Rider loop matrix error is1.55e-6, horse error zero and weapon error5.37e-7. Maximum step at either side of the join is2.75 degrees. This establishes these native sampled endpoints and their immediate neighbors; it does not approve the motion visually.

Both full phase banks and native side entry/draw plus game-angle draw frames were inspected. The complete horse stays in frame and the seated torso remains connected; the shield/arm silhouette follows the motion in these equipped views. Occluded anatomy is not certified by those views, and actual animation playback remains for the author. The MP4 decodes360 native frames at30fps, three full4-second repetitions; each GIF preserves4-second timing. No synthetic image interpolation.

Process lesson: valid source keys do not guarantee a reachable interpolated draw. Verify the physical string as well as joint bounds. Retain a reachable source bow-space nock path, solve the complete native arm around its actual palm, and recheck equipped recovery plus the independent horse clock. Do not stretch the string or move a detached wrist to hide the mismatch.

Storage note for this workstation: ignored completed R79 native scratch was moved to `D:\CodexArtReviews\border_rider_review_scratch\r79_frames` with a directory junction at its original `_frames` path. Its files remain accessible under the original receipt paths; source and tracked review assets were not moved. Other machines can regenerate those ignored frames normally.

## Author approval

2026-10-04: “Looking good, next.” The shown R80 forward riding shot is accepted.
Other aim headings, horse facings, cloth, export and runtime integration remain
pending. Earlier probe/media receipts retain their generation-time pending
status; this verdict and CURRENT_ART.json record the subsequent approval.
