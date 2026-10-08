# R34 failure review: one reset initial pose

Author, 2026-10-08:

> Undo all that, and start over, this time with stronger protections to avoid bending the model's wrists, and shoulder from bending in unnatural ways and keeping the end of the shovel pointed down at a spot to the right of his left foot closer to him

**PROPOSED_INITIAL_AUTHOR_PENDING.** R33's scoped checks did not prevent the
rejected wrist/shoulder style and sideways blade. Reset to protected p14 rather
than carrying that hold forward. V4 independently passes the explicit declared
rules and all five native images were independently reviewed. Author verdict
remains pending. One initial pose only; full motion/U-HOP-02 stay open, B4 unchanged.

**AD v2: INTERNAL_PIXEL_REJECTED, not author-rejected.** Old mechanical checks
passed, but the LH forearm was buried: 18/33 centre samples and 229/294 original
dominant-lowerarm skin vertices inside the coat hull, deepest about 13.8 cm;
p14 LH had zero. An open coat can enclose a limb without tested triangle edges
crossing. Preserve its native/params/old receipts and
`out/left_forearm_nesting_independent.json` SHA-256
`75bc2e698fe52535e196366b73a922f3a4bcf6531a2b4620c72f05edb30efd7f`.
Before v3 fitting, add zero NEW enclosed identities for BOTH 33-sample native
forearms and nonempty immutable source lowerarm-weight >0.5 skin selectors at
signed −20 µm. No fitted baseline; sleeve contacts remain separately reported.

**Two check bugs, corrected without changing wrist/shoulder safeguards:**

- Fitter `allowed_mesh` mistakenly refused any added left sleeve face. The
  unchanged R31 rule refuses added LH skin and reports cloth for pixels; the
  other three combined equipment pairs require zero. Restore that rule. Earlier
  failures often also had real added skin and are not retroactively PASS.
- Frozen toe coordinates are the `ball_leaf_l` bone tail, not a boot vertex.
  Source and J nearest boot vertex 166 were both already 45.5867 mm away; same
  vertex moved only 0.45 µm. Correct metadata/witness to the native tail at 20 µm
  and report skin separation. `out/toe_reference_diagnostic.json` and preserved
  `out/inspect_initial_failed_skin_witness.py` retain the failed coincidence gate.

Diagnostic correction is separate: guard axis-named matrices serialize row-major;
fitter's old row-based torso triples were misleading. Actual chest frame agrees
with cuirass PCA within 0.09°. Guard acceptance/world/horizontal fields never
changed. Evidence `out/matrix_serialization_note.json` and
`out/guard_torso_frame_sanity.json` remains frozen.

Bounded geometry failures remain honest: J was too far from hips (28.1355 cm);
lateral/upright/facing/yaw groups had added skin or missing paired poles. W's four
full-guard poses still crossed RH/back-shield (740–915 pairs). Correcting an
LH-max-only search to the whole 0–18 cm station domain also found failures.
These finite searches do not establish impossibility. The earlier five-target
task-floor diagnostic did not explain its failed clear pairs and changed no cap.

Pre-fit declarations are explicit, not fitted exceptions. Source wood octants
for both complete closed fists were independently proven; source fingers/radius/
channel angle and LH-under/RH-over roles remain. Ground forward preference changed
4→20 cm (allowed 10–30 cm) and rigid object-roll allowance 20→35° after bounded
geometric failures; original source feet, contacts and NativeGuard stayed fixed.
The prospective source-constructed R20 tucked-LH task floor alone changes
30..95°→−65..95°, with frozen NativeGuard ±65°. Original-floor RED remains
explicit, including v4 LH −41.4432°. No trial solver mutation, baseline
recalibration or physical guard widening; no unchanged-all-old-caps PASS claim.
Exact cases v1–v9 are preserved in `out/case_definition_v*.json`; current case
SHA-256 is `012f90637656a687fc0cf2eadfdac867fd4e0ce31fdbe974e166c2dfd2985d61`.

V3 passed the new independent mechanical gates and five-image review, but its
13.5206 cm minimum haft gap missed the declared 10 cm preference. Retain native,
checks and `../../review/dig_reset_r34/diagnostic_v3/static_pixel_review.md`.
V4 preserves its complete upper-chain/tool world pose and source spine lengths
using waist compensation, reducing minimum gap to 9.9077 cm. Reopened v4 checks
pass; exact source/native/check hashes and reproduction command are in README.
Raw hover flag stays false only because nominal Z lies 0.174 µm below 12 cm,
within the 20 µm native tolerance; this is not a substantive hover miss.

Acceptance is scoped: no new forearm enclosure or LH skin; other three combined
pairs zero, but LH cloth has 81 pairs/42 new identities. A red/maroon coat patch,
hunch/bowed head and hidden joins remain visible limitations. Tight joint reserves
supply no continuity guarantee. The proposed initial hold does not prove digging,
a finish, natural force/impact, animation, universal collision freedom or author
acceptance. No export/install or shared-bank approval.

Metadata-only portability: `metadata_portability.json` maps the exact historical
nesting receipt to a repository-relative alias (SHA `9f49a376b95bfd09b0da4078f8292916f0ac63da1c453d068e5e9176b19402ab`),
changing four path keys and zero numerical values/verdicts. The prior inspector
is archived; its active replacement changes only that historical receipt pin.
Fresh `out/inspect_initial_v4_portable.json` passes (SHA
`a0aa2fc199b8b17d39ac1a792bf0a4440688f051ad4216d0a6753d403b137467`).
Native pose, case, contacts, frozen guard and all physical refusals are unchanged.
