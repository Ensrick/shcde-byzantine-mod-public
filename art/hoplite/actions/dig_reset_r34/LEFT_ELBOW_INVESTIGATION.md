# Initial elbow correction, 2026-10-08

Author: “The left elbow is unnaturally bent up too high, but so far that looks better”.

V4 remains the current unapproved initial pose, SHA
`0bcf7641edf896d322979ee51e22fd09832b3d34effb694ab7e87169c8acff8e`.
This is partial positive feedback, not full pose approval. No animation, sprites,
installation or other accepted actions changed. The source, case and NativeGuard
policy/calibration remain byte-identical.

The anatomical LH is the lower-hand chain. Its elbow is 2.63 cm below its
shoulder in world Z but 5.21 cm above it in the moving torso frame. The frame is
serialized as a matrix whose columns are left/back/up; using its rows produces
wrong height values. The large raised elbow beside the helmet is anatomical RH.
Author identification and the preference about moving the intact LH grip are
pending; neither preselected choice nor elapsed time counts as a reply.

| Bounded diagnostic | Result |
| --- | --- |
| Fixed LH hand/shoulder, +26° pole (v5) | NativeGuard passes; 52 new LH skin faces and 18 newly enclosed forearm skin vertices refuse it. Elbow reads further tucked into chest. |
| Source-limited LH clavicle/pole v2 | 178 attempts, 87 guard passes, 32 actual geometry checks; no useful clear candidate. |
| Chest turn ±2/4/6° with exact full hand targets | 170 native attempts, 75 geometry checks; no clear lowered LH candidate. |
| Intact LH grip shifted 1–6 cm toward blade | 130 native attempts, 18 geometry checks; no clear candidate. A 2 cm shift lowers elbow 12.53 mm but adds nine skin/coat faces. |
| RH fixed-hand pole ambiguity check | Five guard-valid swivels all raise the elbow; downward probes exceed wrist or shoulder restrictions. |
| Whole LH fist ±45° octagonal contact audition | No native candidate: one branch reverses the positive underhand palm direction, the other fails source-initialized task bounds. |
| Chest world-X pitch ±2/4/6° | 267 native attempts, 77 geometry checks; no clear lowered LH candidate. |

These finite searches do not prove a natural pose impossible. They demonstrate
that the tested narrow adjustments must not replace V4. New coat intersections
remain failures even when joint ranges pass, and torso-frame lowering alone is
insufficient if the elbow reads higher in the production camera.

The failed v5 native, independently reopened check, diagnostic scripts and receipts
remain under `out/`; no failed candidate is promoted to DIG_CURRENT. The matching
V4 arm close-ups are in `out/v4_elbow_comparison_cpu/`. Confirm the intended elbow
before choosing a broader coupled adjustment. Keep the original closed fists,
underhand/overhand roles, source limbs and frozen physical safeguards.
