# R32: closer finish accepted by checks; closer start unresolved

Author, 2026-10-07:

> Bring the shovel in closer to his hips in the spot closer to him

**PROPOSED_CLOSER_FINISH_AUTHOR_PENDING.** The reviewed result is one static
finish, not a pair. No closer-start scene was saved. R31 start remains a
reference; the closer start, connected motion and full action stay open.
No author approval, export or installation; B4 is unchanged and U-HOP-02 open.

The expected pair moved the same rigid midpoint hold closer to the hips while
preserving complete grips, LH offset 0.255 m, source fingers/assets/rests/limb
lengths/scales, original anatomy bounds and R31 body/feet/back-shield support.
Passing original-cap target circles did not prove actual arm/armor clearance.
Modest clavicle accommodation was permitted without widening physical bounds.

Rejected searches are preserved; none saved a closer start:

| Stage | Result | Receipt/source |
| --- | --- | --- |
| A, fixed shoulders | Proxy refusal, 0.34 s | `reference/fit_a_proxy_rejected.py/json` |
| B, fixed shoulders | Actual mesh refusal, 2.81 s | `reference/fit_b_mesh_rejected.py/json` |
| C, fixed start rotation | 172 mesh tests failed, 55.125 s | `reference/fit_c_start_mesh_rejected.py/json` |
| D, start axial roll allowed | 178 mesh tests failed, 55.235 s | `reference/fit_d_start_mesh_rejected.py/json` |
| Final lateral start | 72 wrist-safe targets, 324 actual LH checks failed, 26.99 s | `reference/fit_closer_start_lateral_failed.py/json`; raw log in `out` |
| Final lower start | 92 wrist-safe targets, 435 LH checks failed, 37.05 s | `out/start_fit_final_summary.json/log`; `reference/fit_closer_start_bounded.py` |

C/D retain their first 12 exact mesh rejections. The case's start-only lowering
allowance ≤12 cm and rigid axial roll allowance ≤10° belong to these failed
attempts. Workspace measurements are reach diagnostics, not clearance passes.

The selected finish is `out/closer_finish.blend`, SHA-256
`19b897bec7e91d3925f840e32514d03407e00fba81ac35ffd6fafde5ed0e4bcd`.
It moves the R31 tool 15 cm inward without changing finish body, shoulders,
height, shaft rotation or either grip. Independent `out/inspect_finish_independent.json`
passes this one pose with zero failures: original protected features pass and
all four scoped actual skin+sleeve equipment pairs have zero crossing/overlap/touching.
The portable receipt is `review/dig_pose_r32/saved_finish_checks.json`.

The completed four-view [pixel review](../../review/dig_pose_r32/static_pixel_review.md)
finds coherent grips/cuffs/shield and no obvious exterior break. Arms are more
folded, not near-lockout; boot proximity and ground burial remain view-dependent.
Hidden/proximal interfaces, universal body clearance, balance and shove force
are not certified. No start/finish relationship or motion pass follows from
this single destination. The author's verdict remains pending.
