# Hoplite R32: closer-hip finish pose

**PROPOSED_CLOSER_FINISH_AUTHOR_PENDING.** Review exactly one closer buried
finish. No closer start was saved; the unchanged R31 start remains a reference.
The closer start and connected motion remain open. No pair or animation pass,
author approval, full bank, export or installation; B4 is unchanged and U-HOP-02
remains open.

Selected native: `out/closer_finish.blend`, parameters `out/closer_finish.json`.
SHA-256: `19b897bec7e91d3925f840e32514d03407e00fba81ac35ffd6fafde5ed0e4bcd`.
The R31 finish tool moves 15 cm horizontally toward the hips, to tip
(0.319901735, -0.854392827, -0.060000002) m. R31 finish body, shoulders, legs,
feet, shaft axis/roll/scale and tip height remain unchanged. Full RH contact
and LH source orientation/fingers at axial offset 0.255 m stay fixed; no new
hand slide. Protected p14 meshes/rests, limb lengths/scales, original anatomy
bounds, all 40 source finger bones and back-shield mount are preserved.

Independent one-pose inspection passed with zero failures in
`out/inspect_finish_independent.json`; portable copy:
[saved_finish_checks.json](../../review/dig_pose_r32/saved_finish_checks.json).
Report SHA-256: `a450e9fbd60e078b1d424a7d22d0fe6e3f3ac39368b1f888591da8c28a436cb9`.
Actual hip-to-tip distance falls from 1.102707 m to 0.952707 m, a 15.000004 cm
reduction; the unchanged R31 finish fails the 12 cm closer-distance fixture.
All four selected actual distal skin+sleeve/cuirass/shield pairs have zero
crossing, coplanar overlap or touching. Actual wrist reserves are RH radial
1.8644°, RH supination 1.9467°, LH supination 3.3060° and LH radial 3.4951°.
Original bounds were not widened. RH/LH elbow flexion is about 88.15°/63.87°;
this compact hold is not near-lockout.

[Static pixel review](../../review/dig_pose_r32/static_pixel_review.md) inspected
all four final native views in `out/finish_review_final_cpu`: right, front34,
left and game. Grips, cuffs and shield appear coherent, without an obvious gap
or flip. The arms are more folded. Projected proximity to the forward boot is
not a physical-clearance certificate, and burial is not unmistakable in every
view. The author must judge this one working spot.

All closer-start trials failed clearance and saved no scene. Their bounded
receipts are listed in [FAILURE_REVIEW.md](FAILURE_REVIEW.md). Start-only
allowances of up to 12 cm lowering and 10° rigid axial roll describe failed
searches; the selected finish uses neither. Permitted clavicle accommodation
also did not change the selected finish's R31 shoulders.

Read-only reproduction from the repository root using Blender 4.4. Choose a
fresh report name under this action's `out`; the inspector refuses overwrites
and saves no scene:

```text
blender -b -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_pose_r32/reference/inspect_closer_finish.py -- --scene art/hoplite/actions/dig_pose_r32/out/closer_finish.blend --params art/hoplite/actions/dig_pose_r32/out/closer_finish.json --scene-sha 19b897bec7e91d3925f840e32514d03407e00fba81ac35ffd6fafde5ed0e4bcd --case art/hoplite/actions/dig_pose_r32/case.json --out art/hoplite/actions/dig_pose_r32/out/inspect_finish_reproduction_NEW.json
```

The scoped checks exclude proximal upper arms and intended garment joins.
They do not certify full-body clearance, complete hip/ankle anatomy, balance,
force, a usable start, interpolation, recovery or a complete digging action.
