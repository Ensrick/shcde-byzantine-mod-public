# Scabbard opening measurement correction

Self-review, 2026-10-09. **R1 failed the opening-identification requirement.**
No author verdict or installed-game failure is inferred; nothing was exported
or installed. Its source recipe, receipt, saved candidate and views are retained.

The original leather mesh contains two disconnected parts: the long scabbard
tube and a shorter belt strap. R1 selected the minimum Z of every leather
vertex. That selected the strap's upper endpoint, not the tube mouth, placing
the proposed opening 90mm above the actual old opening. R1's numerical check
only compared its placement with that same incorrect anchor and missed the
semantic selection error. The hand attachment was unaffected.

R2 identifies connected leather components from the original material faces,
selects the long tube and its complete opening ring, and measures the belt
strap separately. It requires two components, a tube over .70m long, a strap
.09–.11m long, and a complete opening cross-section with at least eight points.
The diagnostic retains the 90mm difference that makes the old selection RED.
The source tube's opening centre is also checked against its actual origin axis.

The shared scabbard's rings/hanger face the belt. A unit-local leather bridge
connects the original belt attachment ring to the new hanger endpoint. Shared
sword and scabbard geometry remain unchanged. The bridge is equipment in the
hip mount frame, not a body or clothing deformation.

Review gates: complete visible gear in front/side/back/three-quarter, grip
closeup, hip closeup; original mesh/action/rest/pose data unchanged; true palm
and tube-mouth alignment. Whole-action contacts and draw/drop visibility remain
unverified until the fitted static proposal is reviewed. The source scenes and
current installation are unchanged, so existing source approvals are retained.

Reusable local lesson: **material identity plus an extremal coordinate does not
identify an anatomical or equipment feature.** Measure the intended connected
part and full ring first. This implementation is specific to the measured
Vanguard-derived scabbard; its two-component contract should refuse another
assembly rather than guessing.
