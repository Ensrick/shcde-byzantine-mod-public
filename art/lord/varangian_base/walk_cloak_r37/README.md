# Lord R37 heavier cape motion

Current author request: reduce the bounce and give the cape a heavier fall.
See [BRIEF.json](BRIEF.json) and [INCIDENT.md](INCIDENT.md). R36 is preserved as
failed-motion comparison; approved R34 body/carry is still the protected source.

Fresh native artifacts: `C:/CodexArtBackups/lord-varangian/walk_cloak_r37`.
Fresh generated media: `D:/CodexArtWork/Lord_Cloak_Weight_R37`.
Author delivery: `C:/Users/danjo/Downloads/Lord_Cloak_Weight_R37`.
Only headless Blender. No original meshes/rig/actions/equipment/material changes.
Motion, contact and appearance are separate gates; author approval stays pending.

## Current review checkpoint (2026-10-13)

The selected `uniform_v1` pass holds the cape's shape more steadily relative to
the actor. It is **not an accepted fix for weight or overall bounce**: the hem
still gathers/lifts with the stride, the protected body's vertical bob remains,
and the shoulder collar/front lip still reads broad and raised. No playback
speed change, body edit, motion filtering or forced loop closure was used.

- [Review outcome and repeatable method](WEIGHT_REVIEW.md)
- [Exact candidate and evidence](PROPOSED_REVIEW.json)
- [Root visual observations](ROOT_VISUAL_REVIEW.json)
- [Saved numerical/contact/static checks](attachment_review/audit_uniform_v1/RESULTS.md)
- [Independent motion comparison and limitations](diagnosis/uniform/RESULTS.md)

Author videos:
`C:/Users/danjo/Downloads/Lord_Cloak_Weight_R37/R36_R37_side_comparison.mp4`
(rejected R36 left, new R37 right, same speed), and `all_angles_walk.mp4` in
the same folder. The native candidate is
`C:/CodexArtBackups/lord-varangian/walk_cloak_r37/uniform_v1/Lord_R37_Cloaked_Walk.blend`.

The internal-damping and air-drag trials are rejected and retained as diagnostic
evidence. This is a proposed walk-only 3D review, not game delivery or completion
of the Lord. The actual loop reset is 48.218 mm maximum / 8.442 mm RMS and remains
open against the existing 12/4 mm limits.
