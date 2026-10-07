# Varangian overhead sword edge R2

PROPOSED; author review pending. Builds on sword overhead R1, commit `e21475a6`.
Author: "the edge of the sword is not following the swing. Reorient the sword
in his hand so it follows his swing."

Only the sword's constant mounting roll changes. Measure the actual blade's
long axis and thin face normal from its mesh, then compare its face plane to
the evaluated descending tip trajectory. The best constant axial roll is
49.012 degrees. Rotate about the existing shaft centerline through the grip;
do not key an independently moving sword or deform the wrist/fingers.

Fresh reopen: weighted descending-phase plane error falls from 49.012 degrees
to 0.379 degrees; maximum saved error 1.122 degrees. `edge_fit.json` records
source measurements and `preservation.json` records evaluated saved results.
Other objects' action curves, visibility and material assignments are identical
to R1, including body, shield and frozen native-cloth actions. The R1 fingers
and mesh-position check is rerun over 97 integer/half-frame samples. The mount
report compares against the new intended sword mount, not the superseded roll.

49 integer-frame sword/shield contact samples and localized crossings are
recorded. There are zero sword/shield crossings. The named armor meshes include
wrist pieces: all sword/armor crossings are localized nearest `hand_r`, within
7.6 cm of that origin; skin/grip contacts within 12.1 cm. Shield contacts remain
at the left forearm. This is not a continuous collision or full strap-fit
certificate. Cloth is preserved from R1 because the body action is unchanged;
new sword/cloth contact is visually reviewed, not separately triangle-audited.

Viewed all 25 rendered phases in quarter, side and game-angle sheets, plus the
clear-arm strike and quarter follow-through proofs. The blade has the corrected
roll throughout preparation, strike and recovery. This is phase-sheet inspection
and encoded timing verification, not a claim of full-speed playback approval.
The 25-frame GIFs last 1.7 seconds including the final 0.1-second review hold.

Generated scene and media: `art/varangian/review/sword_edge_r2/`.
Run headless Blender 4.4 with two threads, BelowNormal priority, in order:
`edge_fit.py -- build`, `preserve.py`, `review.py -- check`, `review.py -- proof`,
`review.py`, `contact_locations.py`; then bundled Python/Pillow `package.py`.
Frozen hashes and receipts sit beside these scripts. Source R1 is unchanged.
No sprites, installation or other action authoring in this round.
