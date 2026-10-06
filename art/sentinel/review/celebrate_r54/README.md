# Sentinel R54 celebrate: 3D-APPROVED 2026-10-05 (fit2)

Author: "Good! Next". Receipt: [approval.json](approval.json).

The Archer celebrate block (640-687: 12 phases x 4 facings) plays
`art/sentinel/celebrate_table.json`: 1-3 on the way in and out, then 4-12-4 three times
(155 entries, 75 ms each, 11.6 s). So phase 1 is rest, 4-12 is the pump.

Following the author's approved Hoplite cheer ("raise his spear and shield at the same
time ... bring his arm out a little wider"): both arms rise together, the bow in the left
fist, the right fist punching up.

**Rejected first version (author, 2026-10-05: "what the heck is that animation? He's
shoving his hand around and into his back").** It took its arm path from the look-2 cheer
and, to clear the bow in phases 2-3, turned the bow hand the long way round (about 270 deg
at the wrist). The collision checks passed; no check looked at joint range. Lesson: a pose
that clears every collision can still be anatomically impossible. Judge wrist and shoulder
paths by eye and by angle, and never route a prop by spinning a joint past its range.

**Current version (`fit2`).** Each arm is solved to a fist target per phase, lifting out
to the side and up; the wrists keep R39's pose throughout (0 deg change), so the bow stays
square to the forearm and ends up held level overhead.

- **Phase 1:** the approved relaxed idle R39 (bow down at his side).
- **Phases 2-3:** arms lift out to the sides (fists by the hips, then at shoulder height).
- **Phase 4:** fists up and out at head height, elbows bent; the bow level overhead.
- **Phase 12:** arms up in a V (elbows about 10 deg); the pump is 4 <-> 12.
- Stance, hips and legs stay R39's; the chest lifts 8 deg and the head 10 deg by the apex.
  Fingers are the stored original fists.

## Checks (`contacts.json`, all 12 phases, fresh process)

Bow and string vs body, helmet, arms, quiver, strap and back shield: only the grip itself
(159 pairs of bow handle inside the left fist, the same as in the approved R39). Arm/body
checker: 0 at every phase. Wrist change from R39: 0 deg both hands. Elbow bend 10-46 deg.
All 12 phases inspected in front, right, left and rear views.

Not done: native scene save (the action is review data in `fitted.json`), sprite export,
install, game test. The 75% axe on the belt is not shown (belt position still open).

Also: refitting several times in one Blender session read back a contaminated R39 pose
(phase 1 came out with raised arms), so that run's "clean" result was false; every fit and
check here runs in a fresh process.

## Reproduce (headless)

```
blender -b -t 2 --python-exit-code 1 --python r54.py -- fit2
blender -b -t 2 --python-exit-code 1 --python r54.py -- check
blender -b -t 2 --python-exit-code 1 --python r54.py -- clips
py -3 compose.py
```
