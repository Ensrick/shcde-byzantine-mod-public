# R31 Change Record

Source: rejected R30 F, commit fb6bd9e0. Author reports cape failure from the
moment the rider gets up. X-ORDERS-01 remains OPEN.

Changed only the cape's simulation control: native Cotton material baseline,
five-row sewn overlap beneath the mantle, freely simulated lower fabric,
exact equipped collision copies with contact-vector rather than forced
normal response, and self collision retained on the sewn upper cloth.
Collision-only copies are render-hidden. Original visible surfaces unchanged.

No image generator, new textures, arm/body pose edits, weapon transforms,
wind-direction changes, game launch, dismount, export or installation.
Preserve rejected R29/R30 media and all R31 private native/bake diagnostics.

Fresh saved-source audit:242 original meshes,106 original actions,78 bones,
287 half-frame rider/prop poses preserved. Native/frozen playback maximum
error1.775 micrometres, collar error.123 micrometres, actual collider geometry
error zero; final scene has no enabled live cloth/collision modifier.

All144 native frames inspected numerically: no catastrophic lift collapse;
hem remains at least.400m below the collar. Residual self intersections are
not waived:31 native frames, maximum26 pairs, maximum edge ratio2.251,
maximum299 detailed outer pairs. The61-phase detailed surface audit finds
crossings in45 phases, including intended/unclassified sewn overlaps and
inherited mantle contacts. Numerical preservation is not a cloth-quality pass.
Fresh saved209-material/47-packed-image checks also pass. Every49-frame encoded
GIF/four-angle image opened across12 pages, plus the matched eight-phase
before-after. Initial hanging shape improves; billowing remains and uneven
fold/angular hem artifacts are still visible. This is a PROPOSED improvement,
not a finished cloth-quality pass. Author verdict remains pending.
