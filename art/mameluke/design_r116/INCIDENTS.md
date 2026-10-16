# R116 independent clocks

The initial pilot preserved the upper descendants but used the lower-clock
spine01 basis at the subtree root. Its predicted/native hand and pelvis checks
passed, but inspection of the original Border Rider `riding_shot_r80.combine`
showed this would import a lower-clock forward-shot torso key. This is a source
fidelity failure, not an author-approved new animation. Initial recipe,24 pose
readbacks and12 images are retained in pilot1 input/logs and output/pilot.

The corrected composition transports the entire original upper subtree,
including spine01, through its actual parent frame. Every upper local basis
must equal the upper-clock source; every lower basis equals the lower-clock
source. Actual native arm/pelvis/finger readbacks and complete preview review
remain required. No source bone, mesh, hand or approved action is changed.

## Layer isolation: initial pixel average passed, visual lower-layer failure

Initial eight-facing scale comparisons had a worst foreground mean RGB error
of0.002962 and zero RED semantic leaks. Visual review still found black opaque
head traces in the lower layer. The original color-only semantic check did not
count dark ray-termination artifacts, so its passing result is NOT layer
acceptance. Original receipts and compact comparison media remain historical.

Corrected proof excludes fully upper meshes from CAMERA rays using actual face
partition results, retaining their shadow/GI visibility. Mixed meshes retain
native face-weight shader isolation with64 transparent bounces. Corrected
packing additionally rejects any opaque dark pixel in the flat-blue semantic
lower pass. It reuses only SHA-verified lossless original full/upper references;
new lower/semantic images and their receipts use separate corrected paths. No
approved outfit, pose, grip, finger, palette or source scene changes.

### Actual diagnosis: skin weights were not anatomy labels

Camera exclusion alone did not remove the traces. The evaluated mesh diagnostic
(evaluated_lower_weights_diagnostic.json) identifies neck/chest vertices in the
full scale suit with100% pelvis weights, adjacent to proper spine/neck vertices.
They had been incorrectly classified lower by a weight-only partition. This is
not evidence that the authored visible model should be changed: keep its accepted
geometry, weights and pose. The layer partition now combines normalized deform
weights with a stable anatomical bind-waist landmark (spine_01 at rig-rest
z0.9648). Human deform faces above that plane belong to upper; original hand/arm
weights still classify upper limbs below the plane. Native neck/gear/body/fingers
are never edited. New anatomy proofs rerender both upper and lower, borrowing
only verified original full-frame references. The original passing pixel average
and transparency-only trial remain rejected, not final layer acceptance.
