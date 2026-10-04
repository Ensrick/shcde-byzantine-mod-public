# Vanguard javelin throw: backward step and backswing, R75

**Author rejected the throwing grip: underhand rather than overhand.** See the
separate R76 correction. The original R75 blend is retained unchanged.

This was the author-review candidate for the request to replace R73's
shield-clipping throw with a backward step and a trajectory-aligned backswing.
Nothing has been exported or installed in the game.

## What changed

- The right foot steps 0.30 m backward while the front foot remains planted.
- Hips and torso turn into the withdrawal, then drive forward through the throw.
- The existing semantic palm socket holds the original, unmodified hand grip.
  The javelin points along a forward trajectory, approximately 9 degrees upward,
  throughout the loaded backswing and release.
- The shield has a separate stable full-arm guard. A small forward adjustment
  keeps its spare javelins clear of the helmet in follow-through.
- The complete right-arm recovery blends back to the exact initial pose, removing
  the late elbow-branch snap found in the R74 diagnostic. The model stays more
  upright during follow-through.
- The infeasible corners of the planned hand path are smoothed. Residual target
  projections are recorded, not disguised by finger edits or relaxed wrist bounds.

R73 is author-rejected; R74 is a diagnostic checkpoint with failures found by
fresh-file QA. Neither is a game-ready action.

## Source and preservation

The action starts from the human-authored CC0 Quaternius UAL2 `OverhandThrow`.
Its complete reference is rendered at
`art/reference_workflow/cases/vanguard-javelin-r74-donor`. This clip is not a
shield-and-javelin animation: it supplies reference body movement and timing;
full-arm and planted-foot target constraints adapt it to the equipped model.

The appearance is the current R69 outfit, via the frozen R73 fitted scene. The
fresh-file audit confirms all 79 original mesh signatures (geometry, UVs, weights,
face assignments), 85 material-node signatures and 70 native rig bind bones are
preserved. The hidden original native guard is independently validated. All
40 finger poses remain unchanged. The separate reference-motion rig remains a
review rig; it has not been migrated into the native export controls.

`manifest.json` records all frozen hashes, action data, target plans and solved
arm metrics. `audit.json` records actual evaluated motion, gear/body contacts,
material and native-rig preservation. `contact_checks.json` explicitly samples
the held javelin against shield, spares, helmet, torso, scabbard and boots at
193 integer/midpoint poses. The evaluated checks found no surface intersections
in these named pairs. These sampled triangle checks do not certify containment
or continuous collision freedom, and numerical limits do not replace visual QA.

The arm solver bounds the calibrated wrist deviation to 25 degrees and elbow
bend to 8–135 degrees while holding the shaft. Recovery is checked independently
on the saved file. Foot geometry is unchanged; the tiny existing approximately
3 mm sole/ground overlap is inherited from the source standing pose.

## Reproduce headlessly

Use `../victory_dig_r70/run.ps1` (hidden Blender, two CPU threads):

1. Run `build.py` on the frozen R73 fitted scene to create the separate R75 blend.
2. Run `audit.py` and `check_render.py` with argument `check` on that saved blend.
3. Run `check_render.py` with `quarter`, `throw_side` and `side` to render each
   complete 2.4-second action. The camera includes the full javelin and body.
   Front and rear critical poses provide further occlusion checks.
4. Use bundled Python/Pillow to run `compose.py gif quarter throw_side side`.
   Each complete GIF has 48 frames at 50 ms. Decoded pixels and timing are checked.
   Use `compose.py proof VIEW` for labelled still contact sheets.

The model's geometry and texture materials are rendered directly in Blender;
these previews use no image generation. Never overwrite the accepted source
blend or reuse these frame directories after modifying the frozen output.

## Process correction for future throws

Always include weapon-versus-shield and weapon-versus-spare checks, not only
equipment against the body. Inspect withdrawal, release **and recovery** on both
sides. An absent weapon no longer needs a shaft orientation constraint: imposing
one during recovery can select a different elbow branch and create a snap. Record
the actual front-foot drift, rear step, grip/aim error, wrist limits and loop pose
error. Verify geometry/material preservation on a fresh save before presenting.

Research references: [javelin withdrawal, target-facing point and shoulder turn](https://coachingyoungathletes.com/2016/07/10/how-to-introduce-javelin-to-young-athletes/),
[athletics coaching guide for the hips-to-chest-to-arm sequence](https://www.athleticssa.org.za/SportsInfo/Coaching-Javelin-Throw.pdf).
Sport-distance release angles are not copied into this game throw.

Next: author visual review of the complete loops. On acceptance, plan native
control migration, frame/event timing, ammo transitions and eight-facing sprite
export separately. Digging remains with the Hoplite owner; this case changes
neither digging nor victory.
