# Hoplite digging B4 — offline review candidate

This candidate addresses the author's three digging notes without changing the
approved B3 action, shared body, clothing, or installed game preview. It is **not
yet approved or installed**. The carrier remains the Pikeman's 15 phases × eight
facings, played at four game updates per phase; the same sequence reversed is
the moat-fill action.

The source is the B3 full-body digging action (`../b3_dig.py`, built from the
CC0 shared humanoid and existing approved guard), with a separate B4 builder:
`../b4_dig.py` sets the requested contacts and dirt timing, while
`../b4_dig_impl.py` counter-pitches the slung shield as the torso bends. B3's
original file and saved `../b3/dig.json` are untouched.

- Both hands grip **8 cm farther down** the 1.30 m shovel handle: upper hand at
  0.14 m and lower hand at 0.42 m from the free end. The breakout blade pose is
  pulled 10 cm toward the body to preserve reach. Right/left wrist bend stays
  under 25°, and the maximum hand-to-grip miss is **3.8 mm at phase 9** (about
  0.22 native game pixel); this tiny miss is a remaining QA point.
- A brown soil load is rendered on the shovel in **phases 1–11**, then clods
  leave it in **phases 12–13**. The [B3/B4 native-pixel comparison](../review/b4_dig_dirt_visibility.png)
  shows the brown load on the originally grey blade from phase 1. It is subtle
  at 1× size in some facings, but visible. Phase 12 has no carried lump.
- The shield's long oval axis stays within **11.8° of world vertical** through
  all 15 phases, including the deep bend. Its top stays above the shoulders
  and its lower edge near the lower back. The [full facing-3/4 review](../review/b4_dig_front_side_full.png)
  shows every phase; the [eight-facing sheet](../review/b4_dig_all_facings.png)
  samples ready, push, lever, lift, throw, and return. The B3 horizontal
  surfboard-like silhouette is gone. No shield/body, shovel/body, or
  shovel/shield mesh intersections were found at any phase; the shield centre
  moves at most 0.104 m between phases and has no abrupt orientation jump.

The [40 fps movie](../review/b4_dig_game_timing_40fps.mp4) shows two dig loops
and two reverse fill loops. The saved source is [`dig.json`](dig.json) with a
distinct `Hoplite_B4_Dig_Phases` action. All 120 native-facing review frames
are generated under ignored `../_work/b4_dig/dig/` and can be rebuilt.

To regenerate everything from the repository root, run:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File art/hoplite/actions/b4_dig/run.ps1
```

The script uses hidden, headless Blender 4.4 at below-normal priority, writes
the JSON and review images/movie, and runs `verify_candidate.py`. It does not
launch the game or install any asset. Author review in-game is still needed
before replacing the B3 preview source.
