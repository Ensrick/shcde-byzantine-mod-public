# R61 — close standing shots with current shield

2026-10-03. Author: “I saw the shooting animation and it was good, let's see the
shooting animations again, where the horse stands still and he shoots in multiple
directions, but up close with a good view of the shield.”

**Playback/equipment review only. No animation correction or installation.**
Uses the existing R38 shooting motion through the connected R57 pose recipe,
and the exact approved R51 Sentinel Chi-Rho shield with its measured forearm
mount. The source fists, shield geometry/materials and shot motion are unchanged.
R60's new cape is not integrated into this animation; do not freeze its resting
cloth and attach it to a moving shot merely to make the preview look current.

Horse heading and pose stay fixed. All 32 shot phases are rendered at eight
independent aim headings. The original source waist seam (nonempty shared
selection) is the pivot for upper/lower composition. Body and equipment are
evaluated before render-only rigid rotation, so skinned-object transforms do not
cancel against the armature. The seated lower body, horse, quiver and tack stay
unchanged; original fingertips are checked against the stored source geometry.
This mirrors the native layer-heading concept; it does not establish live
offset routing, asynchronous gait compatibility, or anatomical approval of
extreme rear turns.

Native Cycles, original unit lights, fixed close camera, 512px. No repainting or
generated intermediate poses. GIFs use the original 39-entry shot table at 50ms
per entry: **1.95 seconds**, including aim/release/recovery holds. All eight
individual clips and the two four-view groups remain below 5MB. Full phase sheets
are available for actual sequence inspection, not just a GIF first frame.

- `forward_right_aims.gif`: aims 1–4, measured world-Z turns 0/+45/+90/+135°.
- `rear_left_aims.gif`: aims 5–8, turns 180/-135/-90/-45°.
- Individual `<aim>.gif`: original close resolution.
- `<aim>_phases.jpg`: every phase, start through recovery.
- `full_draw_eight_aims.jpg`: shield visibility at full draw in every heading.
- `receipt.json`, `media_receipt.json`: sources, original-hand checks, waist
  anchors, raw shield contact diagnostics, PNG/GIF hashes and exact GIF timing.

Directory identifiers retain historical right/left names; captions deliberately
use measured turn angles because camera-relative left/right is ambiguous.

Source clipping is not repaired by this camera review. Existing R57 bow/string/
shield contacts remain visible and measured. Triangle pairs are diagnostics,
not a volume or anatomical certificate. The approval of the previous shooting
appearance is distinct from acceptance of the current shield combination.

## Actual review coverage

All eight 32-phase sheets were inspected from preparation through recovery.
The horse/lower pose stays stationary and the shield follows the bow arm through
the draw. At full draw there is a visible dark opening at the sleeve/shoulder;
it is also present in the original R57 proof, rather than introduced by the
close camera. Bow/string clearance remains unresolved. Some arrow/bow extremities
reach the edge of the close crop. Rear turns require separate anatomical review.
This is a review of the existing shot, not approval of the equipment fit.

Overview GIFs use 384px cells to stay below the app's inline media size limit;
the individual clips retain 512px rendered images. One shared 128-color palette
per clip reduces palette flicker. No in-between poses were generated. Playback
durations were decoded and checked; phase-sheet inspection is not a claim of
watching real-time animation playback. Author review remains pending.

The new research entry was followed for source discovery (`doctor`, `routes`,
`sources --query Bow`), current authority refresh and separate action/equipment
resolution. That query found no action names containing “Bow”; it is not a claim
that no archery reference exists. This request replays the current shot rather
than creating/retargeting a new motion. Donor choice is relevant when modifying
the action, not a reason to replace a shot the author asked to see again.

## Reproduce

```powershell
& art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/shoot_shield_close_r61.py -Tag br_r61_close -TimeoutSec 2400
```

Then run `compose_shoot_shield_close_r61.py` with Python/Pillow. `--probe` on the
Blender recipe produces three diagnostic phases/headings without the full job.
The final camera is closer than the initial probe. Run one owned headless
Blender job at a time; other chats may have unrelated jobs. No source `.blend`
is saved, and no desktop/game activity or sprite packaging occurs here.
