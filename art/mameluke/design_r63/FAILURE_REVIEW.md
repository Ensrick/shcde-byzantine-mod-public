# R63 offline runner review

The first overhand probe stopped before opening any model: `common` was absent
from the adapter's Python import path. The donor runner resolves this module in
`art/cataphract/candidates/rear_trim_r7`; the adapter omitted that actual source
directory. This is an observed startup error, not a geometry or animation issue.

The failed script and actual Blender log are preserved as
`melee_import_failure.py` and `import_failure.log`. The narrow correction adds
the donor's actual helper directory. The same headless native probe is rerun;
successful previews and the final receipt establish later stages separately.
No game, installation, desktop, donor asset or source key receipt was changed.
Self-audit only; native art approval remains pending.

The second startup reached bow injection but incorrectly supplied an integer
to `frame`, which is a mesh-coordinate transform matrix, not animation time.
Actual R38 and R42 render callers use no transform for this original bow prop.
The failed script/log are preserved as `melee_frame_failure.py` and
`bow_frame_failure.log`. Removing that argument restores the established call;
it does not change any animation, bow geometry or fitting. No previews or
saved scene were produced by either stopped run.

The third startup reached the native body function and exposed an input-schema
error: R55 takes exactly three torso channels; R56 additionally uses collarbone
and pelvis channels. Padding both with five channels broke R55's actual unpack.
`melee_torso_failure.py` and `torso_failure.log` preserve the reproduction.
Padding is now R56-only, matching the two original source callers exactly.
Original function text, motion keys and joint limits are unchanged. This also
stopped before any preview or save. Subsequent native output remains the gate.

The fourth run completed 12 actual native previews with all four sampled key
poses passing grip/finger/left-arm/native guard checks and no saber crossings.
Its save cleanup then stopped: generic `rb.strip_models()` also targets unrelated
inherited helmet parts tagged `gear_model`. The existing R38 kit builder already
documents and implements scoped cleanup for exactly this reason. Failed script
and log are `melee_cleanup_failure.py` and `cleanup_failure.log`; key previews
are retained. The correction follows R38: restore the bow's original proxy,
remove only newly injected tagged bow blocks, and assert none remain. Never
delete or relabel the unrelated helmet. Complete action checks are rerun using
the same motion and appearance before any saved candidate is delivered.

The complete original uppercut reports two saber/lamellar crossings at frames
41/42 (19/24 triangle pairs). The complete render, original keys/functions,
native scene and `uppercut_review_checks.json` are kept; no acceptance claimed.
The actual geometry probe identifies the contact on the knuckle guard at saber
local X=-0.127..-0.112, Z=-0.049..-0.045 metres, not the cutting blade or fingers.
Nine bounded rigid rolls around the original grip show -20 degrees clears both
crossings in the six-frame local probe; +/-5 and +/-10 do not. See
`uppercut_grip_fit_probe.json`. R63b therefore changes only the weapon's constant
roll for this uppercut combination, preserving grip position, mesh, original
fingers, wrist/body keys, source timing and native bounds. No arm-key workaround.
Its separate complete 72-frame check and multi-angle render are required before
calling it review-ready. Baseline artifacts and already clear overhand stay.

R63b's complete actual native pass is now GREEN: all 72 frames retain the grip,
original fingers, native left-arm controls and limb lengths, with zero bounded
right-arm failures and zero saber surface crossings against the checked torso,
helmet, shield, horse and barding. The actual baseline reports crossings at
41/42, corrected pass none. Maximum grip deviation is 0.000248 mm (float
rounding). All original source meshes and source scene hash remain unchanged;
the new weapon roll is a rigid transform, not deformation. See
`uppercut_review_checks_b.json`, `clearance_adapter.json` and corrected native
side/front-quarter complete loops. Technical self-review only; author review
and any sprite/carrier/runtime/game acceptance remain open.
