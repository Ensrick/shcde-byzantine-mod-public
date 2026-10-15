# Fixed-Grip Icon Thrust R30

2026-10-15, X-ORDERS-03. Exact author answer to the R29 grip question:
**"Keep the existing grip unchanged".** It is a constraint, not approval of
R29 motion. R29's pending-choice receipt remains an unchanged historical record.

## Contract

| Requirement | Evidence |
|---|---|
| No grip change | Original closed fingers, raw wrist pose, sword/hand mount and socket inverse/basis remain fixed |
| No anatomical bypass | Original rest skeleton, limb lengths, native limits and complete-pose guard retained |
| Blade follows the thrust | Measure actual evaluated sword against actual R94 sword axis separately from arm-source fidelity |
| Coordinated body motion | R29 complete R94 body/step mapping, preparation, drive and recovery retained |
| Equipped fit | Fresh saved-scene triangle contacts for actual sword/body/helmet/shield/glove and arms/torso |
| Source preserved | Exact R23/R29/Icon sources and rejected media untouched; separate candidate only |
| Review status | New native multi-angle body trial, not cloth/export/game acceptance |

Sources and provenance are those in ../icon_thrust_r29/README.md. Underlying
Quaternius CC0 Punch_Cross coordination is locally AI-adapted; historical Icon
approval is not a natural-motion guarantee. No donor weapon geometry/materials
are copied. The R23 appearance and all unrelated R26/alert work are protected.

## Method And Limits

Read-only probe.py evaluates37 actual source phases for19 whole-arm roll choices.
Rolls-70..50 degrees pass those scoped native checks;20 degrees is selected for
a lower elbow/hand than zero roll, not by minimizing contacts or claiming clinical
ROM. Native/actual equipped and full saved-motion checks remain separate.

build.py reuses the owned R29 whole-body builder with asserted unique scoped
substitutions. It first reconstructs calibrated source arm directions, measures
the unchanged blade direction in the native forearm frame, then rotates the
entire upper/forearm chain about the shoulder to align the actual blade to the
donor axis. It adds a constant20-degree roll around that blade axis. Neither the
raw wrist/fingers nor sword attachment moves relative to the hand. The original
native limits are checked before each key.

This necessarily ADAPTS the original arm directions and hand path; it is not an
exact arm-trajectory retarget. The source body/pelvis/step timing remains2.4 seconds
and full recovery is included. It returns to its own initial guard, not yet an
accepted common-ready connector. Left forearm/grip and supported shield are native;
the source's banner hold is not copied. Garments are hidden, not newly simulated.

Actual result, candidate/hash, failures, review coverage and promotion boundary
are recorded in checkpoint.json after the saved-scene audit and media readbacks.
Do not infer a successful attack from this method description or the probe.

## Saved Trial And Audit

Native candidate in the existing owned D-drive workspace, separate body_b:
`D:/SHCDE_Art_Review/hospitaller-icon-thrust-r29-20261015/body_b/inspection_precloth.blend`.
SHA `7800d7a6e3a2237432783759e25be43da9af3db8d963f4a5882e800abfdb15e7`.

Fresh145 half-poses preserve all raw hands, original equipment mounts, native
limits and original asset signatures. Actual blade-axis vector error is at most
1.263335e-6 against source, compared to R29's55.4212-degree blade mismatch.
The float acos report rounds tiny R30 angles to0; the vector residual is the
more useful error, not a claim of exact arithmetic. Source arm-vector difference
is now up to0.959953: the arms are explicitly adapted, not a faithful copy.

Saved sampled actual blade/guard/pommel against body/helmet/shield/glove, shield
against body/helmet, both forearms against torso:0 intersections. Added actual
upper-arm/torso observations are0 on both sides; nonempty weighted selections
are recorded. These tests do not prove solid containment, all skin contacts,
strap compression, universal ROM or continuous-time clearance.

The existing equipped gate STILL FAILS, solely at the inherited ankle target:
2.087952e-5 exceeds the unchanged2e-5 threshold. Contact failures0, asset deficits0,
maximum half-frame joint step6.18209 degrees, mount error3.81470e-6 and recovery
error4.76837e-7. No guard/tolerance changes or silent suppression. Keep this
body-only trial NOT EXPORTABLE. Ground/source support and common-ready joins,
author motion/timing verdict, fresh cloth, other shields/cosmetics and the
complete action bank remain open. No game/runtime/install/Downloads changes.

## Review

All37 chronological phases from front, right, quarter, game, rear and left were
opened and inspected, including preparation, drive and recovery. The actual blade
no longer crosses the shield in the sampled views; the source's anticipation and
contact holds remain, so natural timing still needs author review. Shield occludes
part of the left arm; the separate actual upper/forearm contact observations
cover sampled geometry, not all possible visual or continuous-time defects.
This is a single-agent sheet inspection, not full-speed playback or independent
review. Garments are intentionally hidden. Native production Cycles lighting,
original material graphs and the game's RGB palette are retained.

Verified GIF has37 frames,2.47 seconds (2.4-second source motion plus70ms duplicate
endpoint), no invented slowdown or long cloth-settle hold. Current preview:
`D:/SHCDE_Art_Review/hospitaller-icon-thrust-r29-20261015/body_b_proof/fixed_grip_thrust_bare.gif`.
It is labelled R30 FIXED GRIP - BODY TRIAL. checkpoint.py verifies the artifact
hashes, GIF timing and known failed equipped gate; its successful readback is not
a motion pass. R29's real retained blade-axis/contact failures are the baseline
regression evidence, not a fresh rerun or a synthetic negative fixture.

Build: headless Blender5.2, `--python-exit-code 1 --python build.py -- --reference`
the R29 icon_with_sword.json, `--roll 20 --out` a new owned candidate directory.
Run the unchanged R29 audit_motion.py plus R30 audit_axis.py with --expect green.
The equipped audit must still exit1 for this exact candidate; do not suppress it
or advertise an overall pass. Native renderer is the R28 render_body.py with
--precloth --persistent and six views, followed by this media.py and R27
whole_action_sheets.py. No source sword/finger/material modification is involved.
