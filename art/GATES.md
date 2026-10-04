# Automated gates and the per-round manifest

What "checks pass" means, gate by gate: the threshold, where it is implemented, what it has been
calibrated on, and whether it has ever rejected a known-bad input. A gate that is not in this table
is a proposal, not a gate. Written 2026-10-04 from the audit; owners update their rows when a
script or threshold changes.

## Gate registry

| Gate | Threshold | Implemented in | Calibrated on | Known-bad rejected? |
|---|---|---|---|---|
| Prop and garment intersections (crossings) | 0 triangle pairs at every phase, hand/shield, shield/body, shield/spear, sleeve/board | per-unit check scripts (art/hoplite/actions/b6_rest_relaxed/build.py checks.json; art/sentinel/gear/stowed_check.py; art/vanguard/gear/idles_check.py; the workbench `check`, tools/animation_workbench.py) | Hoplite rest D3, Sentinel look 2, Vanguard look 2 | yes: Varangian Danish deaths (442 to 0), Sentinel celebrate (1,451 to 0) |
| Ground clearance | props at least 5 mm above the ground; shield rim and spear butt planted from the rest phase | same scripts | Hoplite rest | yes: Icon Bearer banner (kept 4 mm above ground) |
| Wrist bend while gripping | 8 degrees or less at the held pose; under 20 during a transfer | art/hoplite/actions/b6_rest_relaxed (gate in checks.json); art/vanguard/gear/right_hold.py with b2.wrist_bend | Vanguard look 2 (84 to 110 degree wrists caught), Hoplite rest rounds 2 to 5 | yes: Hoplite rest round 2 (35 to 52 degrees) |
| Bone integrity | every deform bone keeps rest length (change 0.001 percent or less) and scale 1 | b6_rest_relaxed checks.json gate1_bone_integrity | Hoplite rest round 3 | not yet (no known-bad fixture) |
| Knee and elbow direction | knee ahead of the hip-to-ankle line along the foot's heading, never sideways or backward; elbow behind the shoulder line, never above it | b6_rest_relaxed checks.json gate2_knees | Hoplite rest round 3 (the uncontrolled bone roll) | yes: round 2's twisted knees |
| Mesh strain | hands under 2 percent edge strain (95th percentile) against the rest pose; legs and arms no worse than the rig's approved actions, judged visually beside one | b6_rest_relaxed checks.json gate3_strain with approved-action baselines | Hoplite dig, walk, celebrate as baselines | yes: round 2's deformed arm |
| Joint limits | knee 0 to 140, elbow 0 to 145, wrist within 70, neck within 70 degrees; no knee or elbow bent backward past 5 | per-unit scripts; art/JOINT_LIMITS.md (when committed) | playbook 5.7 | partial |
| Rotation spikes | no bone turns more than 45 degrees in one phase outside the strike | per-unit scripts | playbook 5.7 | partial |
| Loop seam | first and last pose within 0.5 degrees; planted markers drift under 1 cm | per-unit scripts (Hoplite rest 0.04 degrees) | Hoplite rest, walk | partial |
| Balance | the trunk's mass point inside the support polygon at every still phase | b6_rest_relaxed checks.json | Hoplite rest | not yet |
| Grip enclosure | thumb and fingers enclose the shaft; shaft outside the wrist volume; round grips about 31 mm | art/tools/grip_enclosure.py, candidates/grip_wrap_solver | Hoplite spear, Varangian axes | yes: layered leather wraps (false negatives documented) |
| Team-colour mask | mask red where team colour is intended and nowhere else; red and blue tint sheet clean | TeamMaskChecks in the runtime checks; finish_sprites.py; the tint sheet | every team-coloured part since 2026-09-27 | yes |
| Blown-out metal | a few single-pixel glints, no white blocks: count pixels with any channel 250 or more inside the metal region at game scale | art/hoplite/gear/compose_helmet_review.py; the lamellar taming passes | helmets (0 / 41 / 17 pixels across three variants) | yes: Sol's lamellar (556 to 0) |
| Readable at sprite size | the weapon tip moves at least 6 pixels between ready and hit; visible in 6 of 8 facings at the hit frame | proposal (playbook 5.7) | none | no |
| Frame budget | frame count and hit frame match the carrier's slot table | the atlas packer's slot checks (art/hoplite/sprites/pack_sprites.py; runtime checks) | every atlas | yes |

## The per-round manifest

Every review round folder (`art/<unit>/review/<round>/`) carries a `changes.md` of at most five
bullets and a `manifest.json` with:

- `schema`: `byzantine_review_manifest/1`;
- `renderer`: `cycles-atlas` or `workbench`. Media shown to the author must be `cycles-atlas`
  (Cycles, the sprite config's lighting, the team tint applied, the unit's material flags on).
  Workbench media may only appear in a round marked `author_facing: false`;
- `inputs`: every render input as a repo-relative path with its full SHA-256, plus the commit the
  round builds on;
- `tools`: script paths and the Blender version;
- `gates`: one entry per gate from the registry with its measured number and pass or fail;
- `media`: the files, each under 5 MB for GIFs;
- `rounds_on_same_defect`: the count of consecutive rounds that addressed the same complaint. At 3,
  the round must name what changed in method (a different donor clip, mapping or camera), not only
  a nudged number;
- `verdict`: empty until the author answers; then the author's words, the date and the state.

Raw probe dumps and large JSON go under `_work/` (ignored), never in the committed round folder;
the committed manifest stays under about 50 KB.

## Renderer rule

Workbench ignores metallic materials and shows no team colour. On 2026-09-30 the author saw grey
team parts and a dull helmet in Workbench clips and lost confidence ("it is slightly alarming I
don't see the proper color applied that I thought we already fixed and the shine on the helmet").
Author-facing media go through the atlas path, always.
