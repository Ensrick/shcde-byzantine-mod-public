# Preparation Diagnostics

Both failures occurred before a candidate was saved or shown. No game/install
bytes were touched. Original sources and the empty failed trial folders remain.
Self-review only; the required engineering/failure guides were reread.

1. Blender library loading mutates the requested object list into object
   references. Reusing that aliased list as names caused an `AttributeError`.
   The narrow correction passes a copy, leaving the source-name list intact.
   The same actual builder is rerun; a saved candidate is the green boundary.
2. `anim_cookbook.retarget_action` calls `frame_set` with integers only. Passing
   half-frames raised `TypeError`. Transfer the donor at its integer authoring
   frames, then evaluate the resulting action at half-frames for dense output.
   This does not weaken a contact or visual-quality threshold.

Inherited R10 force-field/rigid-body warnings and initial duplicated garment
dependency warnings were observed. New native garments receive an isolated
collision collection before linking, with no mutual original/candidate garment
collision. Only the new collision collection is used in the fresh bake.

These are preparation API regressions, not evidence that garment contact or
human motion is correct. Those require the separate reopened checks and actual
production-material complete-loop review.

## Unguided Cloth C

Actual 345-frame native bake completed, then reopened. The full body/rigid gear
loop is stable: 151 half-frame samples, zero segment disconnection, hand-frame
error below0.000003 scene units, no sword/nonhand-body triangle crossings in16 sampled
phases. The native garments FAILED: mantle/cape endpoint differences0.65/1.28
scene units, visible folded/caught mantle and cape. Four actual production
views were opened; this is not an acceptable animation preview. The prepared,
native/frozen scenes, raw native NPZ, four views and actual audit stay in trial C.

Proposed D changes only garment preparation/contact: closed outward skin hulls
derived from the actual weighted posed body, bounded spatial prefit, and soft
native pin floors0.3/0.2 on mantle/cape while retaining original stronger pins.
No body/gear motion edit, output projection or temporal filtering. Actual skin
and shield garment contacts still require reopened measurement and visual review.

The generic preservation command initially chose Blender4.4 and could not open
the5.2 source. Its explicit `BYZANTINE_BLENDER` override resolves that routing.
Its5.2 report retained81 differences: declared new mesh/material/image/hierarchy
entries and original image storage becoming packed. Named rest rig matches.
The generic strict comparison is NOT marked passed: source unpacked image
coverage is incomplete. Retain its report and qualify pixel/packing preservation
with a separate scoped comparison rather than hiding those differences.

## Display D Routing

Self-review found two reproducible display defects, retained in D:

- Gray torso: the appended R16 material needs the R14 glove-exclusion CORNER
  attribute, absent from the original foot mesh copy. Restore that input on
  the new body only, using original hand weights; do not tint leather/armor.
- Native-coordinate audit RED: stored shape-key coordinates match the raw
  native NPZ exactly, but Blender-generated absolute-key times accumulate
  error (frame295 has key time2950.007568 versus driver2950). Bind evaluation
  to the actual stored key times using the existing forward-death approach.
  Keep the original strict coordinate threshold and native samples unchanged.

The narrow E candidate has no new physics, pose, weapon, original-source or
installed-game edits. Full rendering, exact playback and scoped preservation
must be rerun against E. Cloth/body contacts and loop endpoint remain open.

The first E still restored torso color but clipped a lateral cape edge in the
portrait frame. Increase camera coverage only, add an eight-pixel alpha-margin
assertion to the actual compositor, and re-render all phases. This is not a
model-scale or proportions change. The clipped still remains in private E/still.

## E Full-Render Helmet

Decoded full-loop review found a black helmet in an interval although the
candidate helmet/material assignment is unchanged across the window. Keep the
failed E/review and E/media. Fresh single-frame production renders and bounded
light-state diagnostics distinguish source animation from renderer-cache
failure before correcting anything. No model or cloth correction is justified
by this rendering symptom alone.

Fresh E/frame300 renders the same unchanged helmet correctly. The prior full
batch with persistent Cycles data produced a black interval. Disable that
render cache only, then rerender the exact complete scene into E/review-no-cache.
Use projected actual helmet mesh interiors to measure neutral brightness for
all156 images. Apply that identical gate to the failed old bank with the new
camera metadata. Source animation/material inputs stay unchanged. This isolates
a cache-dependent batch symptom; it does not identify a Blender internals bug.

Actual identical projected-helmet gate: old E/review RED for296-322 (14 sampled
phases), new E/review-no-cache GREEN across all156 neutral images. Complete
decoded no-cache media also opened in all39 retained phases/four views. The
linked material-attribute gate is RED on D and GREEN on E. These regression
results do not close the remaining cloth/contact or broader animation work.
