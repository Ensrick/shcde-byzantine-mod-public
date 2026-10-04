# Mameluke leather scale / larger sash / sabre — R2

Author direction, 2026-10-03: the eagle helmet is too large; change to the other
helmet and correct shield, replace the placeholder mace with a sabre, retain
lamellar and scale as separate appearance variants, start with scale, enlarge
and fold the sash, and use a realistically stylized brown leather armor finish.

## Current result

`_work/Mameluke_Scale_Leather_R2.blend` is the editable, packed, private static
candidate. `review/leather_sash_review.jpg` shows the material and sash;
`review/sabre_review.jpg` shows the actual downloaded weapon and hand contact.
Full views remain in `review/`. Each render is bound to the candidate hash by
`review/media_receipt.json`; the compose script only crops and arranges images.

Scale is the active appearance. The original lamellar donor remains hidden and
unchanged for the later variant. Leather color, fine grain, rounded overlapping
relief and a broad low-gloss finish replace steel only on the scale field of
the torso/shoulders. Original straps, gold fittings, underlying mail, limb
plates and horse armor retain their donor appearance. The overlapping scales
are shader relief, not individually articulated geometry.

The new pelvis-weighted sash is 168 mm high before hem variation, versus the
old wrap's approximately 109 mm overall span. Its broader ring has irregular
horizontal modeled folds, thickness and cloth grain. This is static geometry,
not a cloth simulation. The named model-side team tint is retained; native
team-mask export is still future work.

The **Mameluke Saber by Arnold Konrad / akonrad** replaces the mace. Its real
handle center is attached to the unchanged native `hand_r` grip, with original
geometry, UVs and PBR maps, uniform 0.96 scale. Original fists and mounted pose
are preserved. The prepared source also contains the scabbard, but that piece
has not been fitted to this candidate.

**Incomplete equipment:** the author has been asked which alternative helmet
and which file/preview identifies the Seljuk shield. Until identified, this
candidate still contains the rejected R1 eagle helmet and plain round shield.
Neither is approved, corrected, or final. Do not export this partial scene to
the game. The material review intentionally crops below the helmet.

## Preservation and limits

`audit.py` reopens the saved scene and compares every baseline mesh's
coordinates/topology/UVs/weights, both rigs' rest and pose, and all original
mesh/rig world transforms. It also verifies reachable/packed images, the hidden
mace, visible sash, native weapon parent and numerical handle alignment.
See `saved_checks.json` for actual counts and candidate fingerprint. Numeric
alignment alone is not anatomical grip approval.

No new actions, sprite atlas, deployment, recruitment, stats, horse changes or
source-unit edits. Complete motion/contact checks and adaptation to the final
Cataphract/Border Rider assembly remain after static design review.

## Sources

R1 source receipts/credits remain applicable to the torso, body, horse and
inherited equipment. Sabre source and extracted-file hashes are recorded in
`source_receipt.json`. Raw sources and packed scenes remain Git-ignored.

[Mameluke Saber — Arnold Konrad](https://sketchfab.com/3d-models/mameluke-saber-5d340ce5705d48169561315ff048b12c)
is recorded as **CC BY-NC**, with a **NoAI** tag. Preserve credit and its
noncommercial condition. Conventional Blender fitting/material relinking here
does not send the asset to image-generation or training tools. The source is
described as an 1831 British Mameluke-pattern officer's saber, not an exact
medieval reconstruction.

## Reproduce

Requires the frozen R1 packed candidate and the author's downloaded archive.
Use the configured Python runtime with Pillow and the existing headless
Blender wrapper (2 CPU threads, BelowNormal, no desktop/game interaction):

```powershell
python art/mameluke/design_r2/prepare.py
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r2/probe_sabre.py -Tag mameluke_r2_sabre
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r2/build.py -Tag mameluke_r2_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r2/render.py -Tag mameluke_r2_review
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r2/audit.py -Tag mameluke_r2_audit
python art/mameluke/design_r2/compose.py
```

Next: resolve equipment identities, fit the replacement helmet tightly to the
actual crown/brow, mount the selected shield to the native forearm, then review
all sides before animation/export work.
