# Actual Dark-Background Review R16

Self-review by Sol, 2026-10-10. PROPOSED; author's colour verdict pending.
Opened all four actual final Downloads PNGs after composition and hash/dimension
readback. This is not an independent review or full motion/cloth verdict.

| Sheet suffix | Actual review | Result and limit |
|---|---|---|
| Dark_Comparison.png | All eight front/right/quarter/rear panels | R15 above, R16 below, same charcoal. Small extra red lift, not a new lighting effect. White print/metal and stance/silhouette retained. Shaded rear remains darker naturally. |
| Dark_Angles.png | Four ON/four OFF panels | Current coat and outer balance visible with/without cloth. No newly cropped/blank view. Garment folds/contact and motion were not changed or approved here. |
| Dark_Teams.png | All sixteen native-team front/quarter panels | Distinct colours, deep black preserved. Charcoal gives lower silhouette contrast for black as expected; do not lighten black to compensate for this preview background. Only red model pixels changed from R15. Current Hospitaller/Heater1 choice only. |
| Dark_Readability.png | R15/R16 game camera at96px and4x | Subtle red lift survives reduction; white cross, helm and sword remain readable. Reduced static proof, not an exported atlas or measured installed size. |

Actual unoccluded red-coat mean channel brightness increases5.13-5.35% in the
four measured views; cloak5.46-6.64%, mantle5.26-5.76%. Rear coat remains occluded,
not measured. These are render-specific encoded-pixel means, not perceived
brightness guarantees or acceptance thresholds. The linear shader setting is
1.25 to1.40; outer-cloth1.12 remains unchanged.

Ten fresh baseline renders match the R15 native cache within0-1 encoded channel
levels (front clothed0, others1). New team/role masks are byte-exact to R15,
all neutral/mask alpha exact and zero-mask tint pixels protected. All40 native
outputs are hash-checked; fresh neutral framing is nonblank with four-pixel margin.
All forty native shader/RGB cases retain non-red and deep-black gains and select
the new red gain only by actual RGB. Other teams reuse hash-verified R15 native
renders on the new background; they are not red images repainted with another RGB.

Saved source matches the R15 protected digest; fresh-open geometry/key/UV/weight,
138 curve sets, object/driver/image/original-shader records remain exact. Four
R15 shaders retained unchanged; copied graphs differ only at the allowed gain
output. No new bake/live physics or rig-rest/constraint audit. R15 inspection
scene and old GIFs are unchanged. No export, runtime, install, game or desktop.
