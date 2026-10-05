# Deep Team Cloth R1

Current candidate: [Unified Cloth R4](../team_colour_r4/README.md), addressing
the author's follow-up black-depth and tabard/cape/mantle mismatch. R1/R2
brightness is rejected; R3 raw-PNG equivalence did not settle the in-game look.
Inputs and output previews are preserved as review history.

PROPOSED, 2026-10-05. Author direction supersedes the fixed-black R1 export:
deep team cloth (blood red for red) and unchanged white crosses.

Scripts take the existing R1 sources receipt and a fresh scratch directory.
inspect.py inventories the frozen ready scene, verifying its SHA256.
render.py produces eight neutral-colour and eight garment-mask views using the
original Cycles export camera/lighting. No source scene, texture file, action,
pose, baked cloth or mesh is saved or modified.

The three explicitly scoped materials are Body, cape and mantle. The original
tabard UV region locates black cloth; the final material cross factors remove
both original and shoulder cross overlays from the tint mask. This is not a
whole-sprite darkness threshold and does not mark metal, blood or shadows.

compose.py takes the inspected native default palette and applies the decoded
Unlit/TeamColour RGB operation:
`sourceRGB * (1 - maskR + maskR * rendererTeamRGB)`.
The shader's source/disassembly and palette evidence are in the sibling
ranger-sprite-prototype's ignored output/vanilla-style-reference and
output/team-color-audit folders. Native palette indices are not player IDs;
the eventual runtime must retain the game's remapped renderer colour.

Coverage: one starting ready pose, all eight facings, four team colours.
The tint step preserves zero-mask RGB and all alpha byte-exactly. The candidate
has been visually inspected. This does not validate all animation frames or
live engine execution. Author approval and full atlas preparation are pending.

Review output is Hospitaller_Deep_Team_Cloth_R1.png in Downloads. Production
scratch receipts retain source/script/palette hashes and frame coverage.

## All Colours R2

PROPOSED, 2026-10-05. Author: "all the team colors including black" and
"Use the game's own RGB". compose.py now previews all eight native player-team
entries: red, blue, orange, yellow, purple, black, cyan and green. No palette
value is changed. Native black uses the game's 0.435 RGB multiplier, not zero,
so the existing deep neutral cloth retains shading. White crosses remain untinted.

The R2 run reuses the same sixteen Cycles beauty/mask renders without changing
any source pixel, scene, mesh, material, animation or installed game file.
Use --artifacts with a fresh output directory to retain the earlier R1 receipt.
Coverage is 64 visually inspected colour/facing proofs of the starting ready
frame, with byte-exact zero-mask RGB and alpha checks, plus sixteen unchanged
input-render hash checks. Full-animation and live-engine acceptance remain
pending. Review output: Hospitaller_All_Team_Colours_R2.png in Downloads.

## Original Black R3

PROPOSED, 2026-10-05. R2 brightness rejected by author: "wayyyy tooo bright"
and "The black should be the same as the original's black". The neutral cloth
chosen for R1/R2 was too light; unchanged palette values did not establish the
correct cloth brightness. R3 uses the original raw starting-ready renders as
the black reference, verifies their frozen scene/frame/SHA256 receipts, and
inverts the native black tint to obtain a calibrated neutral source.

Pass --black-reference with the original raw ready render directory. Native
RGB values and the shader operation are unchanged. Every black-team output
pixel must equal the original RGBA byte-exactly; other colours retain that
reference's cloth shading, with zero-mask RGB and all alpha unchanged.
Partial bright cross-edge mask coverage is bounded to keep the calibrated
neutral atlas in 8-bit RGB range; both neutral and mask are quantized to bytes
before the unchanged native tint operation. Their calibrated PNGs are retained
alongside the verification receipt, not installed.
This is a reversible render-space candidate, not a saved material edit or a
production atlas. Geometry, motion and physics are unchanged. Original inputs
and rejected previews remain preserved. Coverage: starting ready pose only,
eight colours and eight facings; full-motion/live acceptance pending.
Review output: Hospitaller_All_Team_Colours_Original_Black_R3.png in Downloads.
All 64 outputs were visually inspected and independently reconstructed from
the saved calibrated 8-bit neutral/mask PNGs using the native shader formula.
All eight black outputs equal original RGBA exactly. The 16 existing R1 proof
inputs and eight original raw render hashes remain unchanged; palette unchanged.
