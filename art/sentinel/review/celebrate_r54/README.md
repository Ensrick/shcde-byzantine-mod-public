# Sentinel R54 celebrate: PROPOSED, author review pending

The Archer celebrate block (640-687: 12 phases x 4 facings) plays
`art/sentinel/celebrate_table.json`: 1-3 on the way in and out, then 4-12-4 three times
(155 entries, 75 ms each, 11.6 s). So phase 1 is rest, 4-12 is the pump.

Following the author's approved Hoplite cheer ("raise his spear and shield at the same
time ... bring his arm out a little wider"): both arms rise together, the bow in the left
fist, the right fist punching up.

- **Phase 1:** the approved relaxed idle R39 (bow down at his side).
- **Phase 4:** fists up beside the head: the look-2 `Sentinel_Celebrate` right-arm apex,
  mirrored onto the bow arm. That old action also turns the whole body about 90 deg (an
  offset from its older scene) and its keyed bow path no longer follows the hand (0.57 m off
  at the apex on the current body), so only its right arm is used.
- **Phase 12:** arms up in a V, each arm solved to its own target (the rig's left and right
  arm bones are not exact mirrors, so copying the right arm put the left into the helmet).
- **Phases 2-3:** the bow hand turns the long way round (a third, then two thirds) so the
  bow clears the forearm and body; every short-path timing crossed the sleeve or body.
- Stance, hips and legs stay R39's; the chest lifts 8 deg and the head 10 deg by the apex.
  Fingers are the stored original fists.

## Checks (`contacts.json`, all 12 phases, fresh process)

Bow and string vs body, helmet, arms, quiver, strap and back shield: only the grip itself
(159 pairs of bow handle inside the left fist, the same as in the approved R39). Arm/body
checker: 0 at every phase.

Not done: native scene save (the action is review data in `fitted.json`), sprite export,
install, game test. The 75% axe on the belt is not shown (belt position still open).

Lesson: refitting several times in one Blender session read back a contaminated R39 pose
(phase 1 came out with raised arms), so its "clean" result was false; every fit and check
here runs in a fresh process.

## Reproduce (headless)

```
blender -b -t 2 --python-exit-code 1 --python r54.py -- fit --long-way --f2 0.33 --f3 0.67
blender -b -t 2 --python-exit-code 1 --python r54.py -- check
blender -b -t 2 --python-exit-code 1 --python r54.py -- clips
py -3 compose.py
```
