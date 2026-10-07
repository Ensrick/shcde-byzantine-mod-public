# Mount And Dismount R21

Confirmed author direction, 2026-10-06: begin mounted animation with mounting
and dismounting. Keep the longsword sheathed. Prop the lance against the horse's
right side; secure the shield to the front-left flank. The rider takes both
after mounting. All three shield shapes and existing cosmetics are retained.

Baseline is the R20 packed mounted scene, SHA-256
`e7a82193ef3f1b672d7eb912bbe6211fdd5f874dfb33cee06212c5700e830f9e`,
art commit `239ae098298d9676c792b18b07038159eee8f26a`. Static kite size only
is approved. Mounted motion is new and unapproved.

Installed UAL1/UAL2/KayKit discovery found no mounting clips. This is explicitly
a custom reference-guided study, not a retargeted motion-capture action.
Human-authored visual reference: Jennifer Leach, WSU Extension, *Beginning
Horsemanship*, printed pp.37-38, figures43-46. Both pages were rendered and
inspected. https://s3.wp.wsu.edu/uploads/sites/2050/2023/01/em4842e-Beginning-Horsemanship.pdf
The reference is inspected only, not redistributed or incorporated into art.
Its western/English tack is not the current medieval saddle; contacts must be
adapted to the actual model, not blindly copied.

Allowed: whole rider chains/root, open/support/pickup finger animation, explicit
horse-to-hand prop handoffs, long sheath/sword carry, motion-dependent garment
binding and drape. Protect original models/materials/UVs, three shield sizes,
horse proportions, original source scenes and all earlier foot animations.
Horse stays planted for this first transfer study. Separate saved finite actions
are required, with the complete grounded and mounted endpoints.

This initial study uses fitted, deterministic garment deformation, not a claim
of completed native cloth physics. Native secondary motion and the rest of the
mounted action bank remain later review work. No sprite export or game install.
