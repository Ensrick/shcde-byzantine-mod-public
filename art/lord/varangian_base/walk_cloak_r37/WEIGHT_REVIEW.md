# Cape weight review R37

The author rejected R36: "The cape is too bouncy, lacks weight". This revision
provides a steadier shape-relative cape pass for review, **not a completed or
author-approved weight correction**. The approved R34 body, fists, rig, carry
walk, purple cloth, gold, original equipment/materials/actions and hidden older
capes remain protected. All work was headless; no game or installation change.

## What changed and why

R36 refined the upper part of a fitted cloth surface more than the lower part.
With Blender's per-vertex mass/air-drag semantics, preserving total nominal mass
and the same air-damping scalar did not preserve either the spatial mass load
or aggregate nominal drag. The interior area-load imbalance was about 6.18 to 1.
Changing spring connectivity/average edge normalization also affects the solver,
so this is not proof that mass alone caused the rejected motion.

R37 `uniform_v1` retains all 1,554 original fitted points, UV chart boundaries
and eight original sewn targets. It changes the physical sampling to 88 by 37
(3,256 vertices), balancing interior area loading to about 1.02 to 1. The total
nominal mass stays 2.6825 kg; air damping becomes 1,554/3,256, preserving the
calmer 1,554-node reference's summed nominal drag. This is a combined sampling
and drag correction, not a calibrated fabric or isolated causal experiment.
Fixed oriented triangles, original internal damping/stiffness, gravity and
headwind remain in the new native solve. No wind noise is introduced.

Two earlier trials failed: higher internal damping increased broad motion and
was stopped after 421 recorded samples; air damping 1.5 completed but worsened
late motion. Their raw/native/log evidence remains separate and is not promoted.

## Actual result and limits

The new solve recorded 961 genuine samples, selecting 840 to 960 for the full
unchanged 240 to 360 actor walk. Compared with the displayed R36 selection
600 to 720, the same original hem points have 59.5% less median body-relative
vertical travel (73.3 to 29.7 mm), and lower-panel travel decreases 61.9%.
These are different settling epochs with the same actor phase, not identical
absolute solver clocks. Common-clock comparisons are also retained.

World hem travel **increases** from 96.1 to 110.7 mm; speed, acceleration and
discrete jerk also increase. Thus reduced relative motion is not proof of less
visible overall bobbing or heavier fabric. Full frame sheets show a more stable,
vertical lower panel, but the hem still gathers/lifts with the stride and the
body bob remains. The broad shoulder shelf/front lip persists. Static sheets
do not establish a perceptual weight verdict in playback; author review is open.

The actual loop reset improves from 169.464/32.075 mm to 48.218/8.442 mm
maximum/RMS. It still fails the existing 12/4 mm limits. No forced closure,
filtered solver output, slowed playback or quiet-window substitution was used.

Saved/reopened checks pass: all 121 captured original actor phases match,
241 integer/half replay samples match raw data, fixed connectivity is exact at
all 961 native samples and 241 replay phases, and all captured original static
fields match frozen source inventories. The actual 2 mm shell has zero crossing
pairs against all 34 equipped surfaces at all 121 integer walk phases. This is
not certification of self-contact, half-frame/continuous body contacts,
coplanar/containment cases, every possible Blender field or other Lord actions.

Four complete 60-frame views, five stills (red and blue), full decoded sheets,
and a same-speed old/new side video are delivered. Root and independent visual
observations and transport/provenance receipts are pinned in the proposal.

## Reuse this procedure

1. Protect the accepted actor and original fitted surface/pins/UV charts before
   changing cloth. Record source hashes and the exact action/timing authority.
2. Measure per-region lumped area versus per-vertex mass and nominal drag when
   refining a mesh. Inspect the actual Blender implementation; scalar settings
   alone are not mesh-independent material properties. Do not use the pin mass
   group to fake a material mass map.
3. Keep each hypothesis in a separate frozen recipe and native bank. Reject a
   worse trial without overwriting it, filtering it or promoting its checkpoint.
4. Compare the same material points, not populations with different vertex
   densities. Report world and actor-relative travel, drift and loop resets
   separately, including actual solver clocks and unavailable reference windows.
5. Prove actual input/native/replay oriented triangles, shell contacts and source
   preservation before a complete multi-angle render at unchanged playback speed.
6. Inspect all actual frames and a matched old/new comparison. A preservation,
   clearance or preferred motion metric cannot grant visual weight acceptance.

## Next review boundary

Keep U-LORD-03 open. Review the delivered side comparison and four-angle playback
for weight, hem lift and neck drape. If weight still fails, use a fresh bounded
physical-material hypothesis after diagnosing its own response; do not change
the approved walk to make the cape look quieter. Loop closure and other action
cloth coverage remain required before sprites or installation.
