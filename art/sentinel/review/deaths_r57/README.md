# Sentinel R57 deaths, melee and arrow: 3D-APPROVED 2026-10-06

Author: "Both deaths look good, with the exception of the melee death having him appear to
place the axe on the ground" (on e5095ba0); after the earlier axe drop (116184b7): "Good, C".
Receipt: [approval.json](approval.json).

Author, 2026-10-05: "Obviously he dies with the bow in hand when he dies from a bow and he
dies with the axe and shield in hand in melee. That's how it works in the game." The unit
review queue asks for two deaths (melee and arrow); the fire death is shared.

## What it is

Both are the Hoplite's approved deaths, applied 1:1 because the Hoplite's base rig has
exactly the Sentinel's rest. Fingers are the Sentinel's stored fists.

| | Melee | Arrow |
|---|---|---|
| Source | Hoplite R4 knees-first forward death, `art/hoplite/actions/death_physics_r4/death_forward_phases.json` (author "That will do, let's use that, we'll need blood pooling for both", commit 271e450) | Hoplite R2 back/arrow death, `art/hoplite/actions/death_physics_r2/death_back_arrow_phases.json` (author "it works for the ranged death", commit 5f62b06b) |
| Kit in hand | 75% axe in the right fist, round shield on the left forearm | bow in the left fist; round shield stays on his back; an arrow in his chest from phase 1 (Hoplite convention, the Sentinel's own arrow) |
| Let go | axe at phase 7, while he is still falling; shield at phase 12 (the Hoplite's release) | phase 6 |

24 native phases at 75 ms (the Archer death timing); blood pool in phase 24 only. The belt
axe is hidden. The GIFs hold the corpse 1.5 s before looping.

### Changes from the Hoplite motion

- **Arrow: the bow is held down at his side.** The Hoplite's left arm carries a shield across
  his chest, which put the bow through the cuirass. Until he lets go, the left arm is the
  approved relaxed idle R39 (frame 1), then hands back to the Hoplite arm over two phases
  (shares 0.67, 0.33).
- **The axe falls before he hits the ground.** Author, 2026-10-06: "The axe should fall from
  his hand before he hits the ground" (at the Hoplite's release, phase 12, he appeared to lay
  it down). It leaves his hand at phase 7, before his knees land, and is down by phase 9.
- **Items drop, they do not follow the Hoplite's spear and shield tracks.** From its release
  phase each item keeps 60% of the hand's sideways velocity (travel capped at 0.5 m) and any
  downward speed (no upward throw), falls under gravity and turns to lie flat as it lands.
  An item that would land under the corpse is moved clear during its fall. Axe lands in
  0.22 s (0.30 m clear of the corpse), shield in 0.30 s (0.44 m clear), bow in 0.46 s.
- **The hand lets go.** The releasing fist (both hands in melee, the bow hand in the arrow
  death) stays closed at the release phase and relaxes to a loose curl after it.
- **Elbows eased off the bulkier cuirass**, hands and items fixed: swung about the
  shoulder-wrist line, up to 40 deg, smoothed. An eased arm may not go lower into the ground
  than the source arm.
- **Arrow: he lies on his back shield.** From phase 13 the body lifts 0.027-0.081 m (0.036 m
  at rest) so the shield on his back stays above the ground.
- **The hip quiver hangs from its strap.** Once the body tips over (35 to 70 deg off plumb,
  or when the quiver would go into the ground) it swings about where the shoulder strap holds
  it, toward the lowest position that does not sink more than 1.2 cm into the body or into the
  ground, preferring small swings and staying near the previous phase (Vanguard R95 precedent:
  the sheath turned about its belt anchor). Melee: it swings down beside his hip, up to 102 deg.
  Arrow: under his back no clear position exists; the least-bad swing leaves it 1.2 cm into
  the ground.
- **The ground hides what a lying body presses into it.** The scene's `Ground` plane (3.5 mm
  under the rig floor) renders as a holdout: invisible, but it occludes geometry below it.
  In the arrow death that is the strap end (7.6 cm, under his back) and the quiver (1.2 cm).
  The death sprite export must keep this holdout floor.

## Checks (`contacts_melee.json`, `contacts_arrow.json`, all 24 phases)

| | Melee | Arrow |
|---|---|---|
| Held item vs body | only the grip in the fist while held (axe 223 pairs, phases 1-7); 0 once released | bow 0 vs body, cuirass, strap and quiver at phases 1-5 (fist grip 159, as in the approved walk carry); 399 vs the hand at phase 7 as it leaves it |
| Arm/body checker | 0-163 pairs (phase 7: 163; 0-16 from phase 10) | 0-13 pairs |
| Below the ground | arm skin 2.3 mm at phase 19 (the source arm's own depth) | feet up to 1.4 mm (phases 1-12); quiver 1.2 cm and strap 7.6 cm from phase 16, hidden by the holdout floor |
| Quiver | sinks at most 1.15 cm into the body | at most 2.2 cm (the rigid mount's own 1.8-2.2 cm) |

All 24 phases inspected in front, right, quarter, left and game views.
Not checked: the dropped items against each other, the shield vs the ground in its own fall
(only its lowest point), the arrow shaft vs the ground (it points up). Not done: native
save, sprites, install.

## Reproduce (headless)

```
blender -b -t 2 --python-exit-code 1 --python r57.py -- fit --kind melee
blender -b -t 2 --python-exit-code 1 --python r57.py -- refine --kind melee
blender -b -t 2 --python-exit-code 1 --python r57.py -- check --kind melee
blender -b -t 2 --python-exit-code 1 --python r57.py -- clips --kind melee
(the same with --kind arrow)
py -3 compose.py
```

`fit` writes `fitted_<kind>.json` and `fitted_<kind>_raw.json`; `refine` always restarts
from the raw fit. Media: `D:/CodexArtReviews/sentinel_deaths_r57/` (`media_audit.json`).
