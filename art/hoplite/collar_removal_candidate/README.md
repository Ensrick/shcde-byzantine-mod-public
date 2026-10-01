# Remove front throat bib — 2026-10-01

Author: "Remove it", referring to the rectangular front collar patch.
Remove only `Byzantine_Mail_Gorget` (68 vertices, 48 faces), a standalone
chest/neck-weighted bib. Source is the approved convex fitted helmet round 2,
`7295f87`; exact source/candidate hashes are in `manifest.json`.

Keep helmet crown, brow band, helmet's side/rear mail, beard, skin, sleeves,
other equipment, rig and motions. The source remains intact. `build.py`
verifies the target's identity/counts, removes that object in a derived scene
and fingerprints every remaining object before/after. `audit.py` reopens the
saved model and checks absence and the same remaining-object fingerprint.
This removal does not alter motion, and does not repeat a full action audit.

Matched review: `../review/collar_removal_2026-10-01/`, approved helmet look
with and without bib, atlas lighting/materials and eight native facings.
Head views hide the shield only. Removed as instructed; preview ready for
visual inspection. No full atlas, runtime variety or game installation.
