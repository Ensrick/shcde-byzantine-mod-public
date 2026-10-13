# R37 read-only saved-cape checks

The author rejected R36's motion: “The cape is too bouncy, lacks weight.” Root
owns a separate native R37 solve. This subtree only prepares and runs read-only
saved-candidate verification. Do not change an R36 helper, recapture the source,
save a scene, solve Cloth, render, export sprites, deploy or launch the game here.

The R34 body/carry, original armor, purple material, gold fittings, original
hidden capes, rigs, fists and all original actions remain authority. The new
4380-vertex cape uses the unchanged fitted input, 8 pins, fixed oriented quad
diagonals, UVs and 2 mm shell. Its native damped motion needs its own actual
verification and visual judgment; stronger damping is not proof of weight.

The drivers import unchanged, hash-pinned R36 contact/fixed-triangle/compact
collectors and R35 native collectors. No large collectors or source state are
duplicated. `prepare_audits.py` records the preparation ancestry. Its first
`PREPARATION.json` is historical: a mistyped original actor authority SHA was
caught by a real file read during preparation and corrected before candidate
freeze or any native audit. The current SHA is the original `6524…f3384…5161`.

After root supplies the completed candidate/build/setup/raw hashes, run
`freeze_audits.py` with those explicit hashes, the native and fitted-input roots,
and a new `AUDIT_FREEZE.json` output. This is an array/hash preparation pass, not
a Blender job. Freeze confirms every current native triangle digest, original
input and authority bytes, expected new object path, grid/pins/colliders/wind,
and current script/dependency hashes. Never change a frozen script; create a
new branch if a prepared audit exposes a mismatch.

For the two actual checks, call `art/shared_gear/run_blender.ps1` headlessly with
the candidate, a new tag, a 600-second cap and the following script arguments.
One native job at a time; root authorizes the dispatch order.

```text
audit_focused_damped.py:
  --out NEW_EXTERNAL_FOCUSED_DIR
  --candidate-path EXACT_ROOT_SELECTED_PATH
  --native-root ACTUAL_NATIVE_ROOT --input-root ORIGINAL_FITTED_INPUT_ROOT
  --candidate-sha FROZEN_CANDIDATE_SHA --build-sha FROZEN_BUILD_SHA
  --setup-sha FROZEN_SETUP_SHA --samples-sha FROZEN_NATIVE_SAMPLES_SHA

audit_original_static.py:
  --out NEW_EXTERNAL_STATIC_DIR
  --candidate-path EXACT_ROOT_SELECTED_PATH
  --candidate-sha FROZEN_CANDIDATE_SHA --build-sha FROZEN_BUILD_SHA
  [--focused-receipt ACTUAL_FOCUSED_AUDIT_JSON]
```

Root explicitly selects one of exactly two allowed paths:
`C:/CodexArtBackups/lord-varangian/walk_cloak_r37/damped_v1/Lord_R37_Cloaked_Walk.blend`
or `C:/CodexArtBackups/lord-varangian/walk_cloak_r37/air_drag_v1/Lord_R37_Cloaked_Walk.blend`.
There is no default, latest-file choice or directory discovery. Supply the exact
selected path and four actual candidate/build/setup/raw hashes at freeze and
dispatch; the untouched other trial is not selected automatically. The focused
driver's name is historical and covers either explicit trial. Both drivers
require `Lord_R37_Native_Cape_Replay`. Build and native bytes must still agree.

The focused check compares all 121 original visible-world vertex/triangle and
full-rig integer phases with the original R34 actor authority. It checks all
121 raw-replay and 120 linear half phases, native pin targets, raw shape keys,
full fixed connectivity, UVs, original material binding and modifier RNA. Its
actual 2 mm shell includes both sheets and rim: 8760 vertices, 17516 triangles.
Every triangle is tested against every one of 34 actual equipped surfaces at
all 121 integer phases; no neck, clasp, pin or shoulder exemptions are used.

The static check records then removes exactly four added cape IDs in disposable
memory and compares both complete original typed digests against the persisted
R34 source schemas. It never recaptures R34 and reopens the unchanged saved
candidate before exiting. See R36 `STATIC_PREPARATION.md` for the exact schema
and its limits; it is not every conceivable Blender property.

Contacts do not cover half/continuous phases, coplanar/volume containment or
self-contact. Original actor half phases are not re-compared. These numerical
checks do not establish naturalness, perceived weight, continuous collision,
seamless loop, other Lord actions or author acceptance. Loop displacement is
reported separately and remains OPEN unless a later explicit correction is
verified. Durable incomplete receipts remain failures/partial evidence.
