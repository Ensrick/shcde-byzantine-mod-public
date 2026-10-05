# Deep Team Cloth R1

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
