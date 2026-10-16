# Direct carry copy: native fit failure, not an author or live-game rejection

R112 shown forward motion was accepted. R113's first direct copy of the current
Border Rider guide reproduces its path, but the Mameluke has a larger shield on
his back and different quiver/barding. Scale standing measured lance crossings
at all46 sampled phases: shield43, quiver46, armor3 and two displayed horse/tack
parts46/31. The complete raw result is `scale_native_receipt.json`; original
native scene, pilot images, partial render frames, input snapshots and logs are
preserved. Both owned R113 render workers were stopped to avoid rendering the
same known failing fit on more cases. No game files were touched.

Cause: copying the donor's world-space path assumed equivalent equipment
clearance. Matching horse/bow coordinates proves motion alignment, not fit of
the Mameluke's back equipment. No source motion, fists, armor or guard was
changed. The general failed-change and engineering reviews were reread.

The first fitted standing carry clears all46 native and reopened samples on
both outfits and its full media is retained. Applying that same offset to the
moving source fails exactly three sampled observations0/119/120 against the
unchanged rear horse armor (Gear19), with102/18/102 triangle pairs. The strict
gate stopped before moving renders. Both packed failed riding natives, complete
receipts, logs and input snapshots remain frozen under the first `fitted` path.
The procedures were reread before the next correction.

`fit_riding_boundary.py` reproduces those same RED counts using the actual
saved rear-armor topology and exact cache vertices, checked against saved native
coordinates. Sixteen nearby mount offsets are tested over all46 samples without
editing armor. The selected moving offset(-0.0625,0.1625,0) is17.68mm from the
standing offset(-0.05,0.15,0) and has no rear-armor crossings in that narrow check.
The subsequent moving-only native gate still checks every equipped surface and
must pass before rendering. This does not fix the inherited continuous cloth
seam, or certify independent horse/shot clocks.

Correction proposal: retain the donor's complete changing carry direction and
fit a small fixed offset in the shown horse-facing frame on a separate copy. Search against
actual equipped surfaces, retain all trial metrics, then check the complete
saved action and inspect multiple native views. No contact threshold or protected
body controls may be relaxed to pass. Sling/cuff fit must be inspected separately.

Blender also warns that an orphan `KEKey.028` datablock in the original R112
setup has an invalid owner pointer when opening. Original files are preserved;
this warning alone is not a visible mesh loss. Original artwork fingerprints
and full source arm/hand/seat readbacks are retained as separate checks.
