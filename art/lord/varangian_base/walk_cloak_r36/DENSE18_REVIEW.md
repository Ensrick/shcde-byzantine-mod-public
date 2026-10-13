# R36 dense physical mantle correction

The repaired R36 four-angle video is a complete historical WIP. It still has
an exact shoulder-shell failure and a34.137mm loop seam; it is not approved.
Its original failed black frame is retained, and only that native frame was
rerendered from the exact saved scene into an explicit repaired package.

The render-only Catmull Clark probe is rejected: it introduced neck-guard
contacts and retained shoulder contacts. It must not be promoted or repeated
as a proven correction. See attachment_review/AUDIT_FINDINGS.md.

The next trial changes only new-garment physical density. Upper intervals5→18;
lower23 density remains.1554 vertices,1476 quads,2952 base triangles. All8 front/
nape attachment coordinates remain exact. Lower23 UV rows remain bit exact;
upper interpolation independently matches native float32. The former75–79mm
shoulder spans are now locally at most31.05mm; maximum upper edge elsewhere
is42.13mm, so no universal35mm guarantee is claimed.

All34 equipped surfaces and the complete1368 upper triangles, including the
row18→19 boundary, participate. The actual initial triangle gate has zero pairs.
This clears only the input. Full2mm shell motion, natural drape, periodicity and
author review remain independent requirements.

The new solve preserves aggregate vertex mass2.6825kg, consistent shaped rest,
sparse pins and steady no-noise headwind. It retains the same physical cloth
controls; no replay projection, artificial smoothing or seam closure is used.
The exact approved R34 actor is reopened before only the new replay is added.

## Failures and safeguards

- Diagnostic-string editing during final peer tests changed the gate checksum.
  The first dispatch safely refused before output creation or solve. Preserve
  dense18_dispatch_failure_v1 and its manifests. Wait explicit dependency freeze
  before dispatch; new v2 manifest/build/log do not overwrite the first attempt.
- The old cap branch skipped endpoint diagnostics. Dense18 now checks all8 pins
  every actual frame and writes cycle/checkpoint bookkeeping before its bound.
- Old1073-vertex recovery cannot consume dense data. A separate dense18 recorded
  recovery is available and requires a pinned interruption receipt. It never
  resimulates, interpolates missing samples or closes a seam. Recovery remains
  unexercised unless a real interruption needs it.
- PNG CRC and SHA validation missed a valid but black native image. The repaired
  bank proves the actual failed/repaired pixels. New dense media must reject
  black images before publishing their receipt, including on resume.

## Limits

The dense18 native solve completed601 actual samples, selecting480..600.
Saved review REJECTS474 exact2mm-shell contacts across52 integer phases:
402 at the neck guard,72 at the left shoulder, zero at the other32 surfaces.
The affected free quads still retain39–45mm edges. Original121 actor/rig phases
are bit exact; raw121+120 half-phase replay and8pins pass. Its39.502mm loop
seam is OPEN. See attachment_review/DENSE18_SAVED_FINDINGS.md.
Broad saved static preservation remains OPEN, as does other-action
cape adaptation. No body, armor, weapon, hands, rig, original materials/actions,
purple cloth, gold fittings, sprites, game or installation changes are intended.

Documentation describes potential post-cloth subdivision as a visual control
([Blender manual](https://docs.blender.org/manual/en/4.5/modeling/modifiers/physics/cloth.html));
our actual rejected probe shows why visual smoothing is not a collision certificate.
