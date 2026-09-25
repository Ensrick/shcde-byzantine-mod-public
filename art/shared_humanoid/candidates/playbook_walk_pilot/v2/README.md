# V2 contact-aware walk trial

This is an **isolated noncombat candidate**, derived from the [V1 playbook
pilot](../README.md). It does not change V1, the approved shared humanoid, or
the Byzantine spearman. The [six-cycle V2 preview](review/v2_walk_six_cycles_30fps.mp4)
is 6.4 seconds at 30 fps. The [eight-facing sprite-size sheet](review/eight_facings_three_phases_sprite_scale.png)
and matched [V1](review/v1_contact_transition_f29_to_f02.png) / [V2](review/v2_contact_transition_f29_to_f02.png)
contact sheets show frames 29, 30, 31, 0, 1 and 2 at three-quarter and side
views. The two contact sheets use the same camera, scale and source model.

## Target and method

In V1 the right toe is still on the ground across the loop seam. With a
virtual actor traveling −43.52 mm per frame in Y, its fixed sole vertex
slides **32.6 mm from frame 0 to 1**. The left heel lands at frame 0 and
drifts 8.5 mm, inside the 10 mm contact limit. We label these contacts rather
than treating the foot-bone's physical touchdown velocity change as a generic
animation seam failure.

`build_v2.py` tracks right-toe boot vertex 1008 through the right foot's
stance and early toe-off. On frames 1 and 2, it computes a *world-space toe
target* that advances with the in-place actor motion. A two-bone thigh/calf
ankle solve moves the leg while preserving its existing knee-bend plane and
foot facing. The target stays on the ground at frame 1 and lifts 6 mm by
frame 2, when toe-off begins. After release, the correction tapers through
frames 3–4 with a half-strength midpoint and an extra 2.5 mm lift. No other limb, pelvis, chest, hand or
head movement is altered. The resulting action is baked separately onto the
unchanged deform rig. The V1 source actions remain in the V2 blend for
comparison. This is a contact-specific edit, not a blend of the last poses
toward the first.

## Measured result and remaining gate

The fixed right-toe marker's worst **active-contact** world drift falls to
**0.40 mm/frame**. The left toe's longer support phase stays below
**0.57 mm/frame**, and the left heel's landing drift remains 8.5 mm. The lowest
keyed sole is 1.0 mm above the review ground; the worst half-frame sole is
0.84 mm below it, within the pilot's 1 mm tolerance. The baked rig matches
the control rig within 0.9 µm. The sampled pose landmarks close over 33 frames, and the validator
finds no greater-than-45° bone rotation step or quaternion sign flip.

The pelvis/head seam speed differences remain **38%/32%** of their adjacent
steps (about 3.4 mm/frame), above the playbook's 20% smooth-body starting
target. Left-foot touchdown still has a velocity impulse, which is a
contact event and must be judged with the foot's contact path and playback.
The contact sheets look anatomically continuous; motion still needs human
review at speed. The trial remains **unapproved for production**. It does not
test any spear, shield, grip, attack or game export.

## Rebuild and validate (headless Blender 4.4)

From the repository root, build V1 as instructed in its README, then run:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 art/shared_humanoid/candidates/playbook_walk_pilot/Playbook_Walk_Pilot_CANDIDATE.blend --python art/shared_humanoid/candidates/playbook_walk_pilot/v2/build_v2.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 art/shared_humanoid/candidates/playbook_walk_pilot/v2/Playbook_Walk_Contact_V2_CANDIDATE.blend --python art/shared_humanoid/candidates/playbook_walk_pilot/v2/validate_v2.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 art/shared_humanoid/candidates/playbook_walk_pilot/v2/Playbook_Walk_Contact_V2_CANDIDATE.blend --python art/shared_humanoid/candidates/playbook_walk_pilot/v2/render_v2.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 art/shared_humanoid/candidates/playbook_walk_pilot/v2/Playbook_Walk_Contact_V2_CANDIDATE.blend --python art/shared_humanoid/candidates/playbook_walk_pilot/v2/render_transition.py
```

`compare_ual2.py` records why another official CC0 walk donor is not an
automatic fix: UAL2's `Walk_Carry_Loop` has a similar source foot-velocity
change at touchdown. `contact_audit.py` preserves the V1 fixed-marker audit
for comparison. The per-frame PNGs are reproducible and ignored by Git; the
two contact sheets, six-cycle movie and validator report are kept for review.
