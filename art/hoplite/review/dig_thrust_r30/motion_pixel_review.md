# R30 B approach and soil-entry pixel review

The rendered selection shows the right arm unfolding down/front from the approved high backswing to the nearly straight R29 finish. The final insertion then visibly uses a further crouching body press. This is a proposed connecting stroke for the author's verdict, not an approved full dig or installed animation.

## Actual evidence and identity

Viewed every tile in `right_all_frames.png`, `front34_all_frames.png` and `left_all_frames.png`, plus all three matching `*_phase_detail.png` boards. Coverage is 37 rendered timestamps per view, frames 1, 3, 5, ... 73 at 60 native fps: 111 rendered images spanning 0.00–1.20 seconds. The detail boards show frames 1, 9, 19, 29, 39, 49, 53, 55, 61, 67 and 73. The right view hides the shield for arm inspection; front34 and left are equipped.

Additional actual native PNG rechecks under `art/hoplite/actions/dig_thrust_r30/out/review_b_cpu`:

- Early left chest: `front34/f00013.png`, `front34/f00015.png`, `front34/f00017.png`, `right/f00015.png`, `left/f00015.png`; enlarged in-memory front34 cap/chest crops at frames 1, 13, 15 and 17.
- Contact join: `right/f00053.png`, `right/f00055.png`, `right/f00057.png`, `front34/f00055.png`, `left/f00055.png`.
- Grasp and finish detail: `front34/f00029.png` and `front34/f00073.png`.

Recomputed the actual native/render/composite hashes, and verified all seven composite file hashes against the composite receipt:

- `out/hoplite_thrust_r30_b.blend`: `28935bec30b1607f41f6123978d8cdb57bbf8d2330c83871958c90456cddc578`
- `out/review_b_cpu/render_manifest.json`: `6fe3a20e59d1d3deed5eb706f56c902d80763c2b3e08805928cc81a251fb66c6`
- `composite_manifest.json`: `ddad6f4cf77d1630247e028043fe7858e072348f8e68cc986090093c5768de9c`
- `connected_thrust_three_angles.gif`: `49fccc9f5af765538be92cc66dfac55cf4839c1a79c0e476ca87279cca8613f0`

PIL decoded all 37 actual GIF frames and their durations. Durations match the receipt exactly: 2,550 ms total, including the 500 ms source review hold and 850 ms finish review hold; ordinary sample intervals are 30 or 40 ms. The first frame is displayed for 530 ms. The reset from finish to source is a review reset, not an authored recovery. This verifies decoded content/timing metadata, not continuous human playback.

## Visible findings

| Feature | Finding from actual pixels |
| --- | --- |
| Right arm drive | During approach, the rear/high elbow lobe moves down/front and the sleeve opens into a long chain toward the top grasp. The large arm descent is readable before the deeper final crouch. The rejected R27 upward crook does not return at the finish. |
| Body, knees and head | Boots retain their planted placement. Knees bend progressively and the helmet follows the upper body without a visible pop. Body descent is modest during much of approach and plainly stronger during frames 55–73. That last insertion is body-supported follow-through with the arm already near straight. |
| Grips and cuffs | The shaft travels through the lower support grip progressively while the fingers retain their wraps. No visible palm inversion, grasp teleport, cuff opening or elbow branch jump appeared in the reviewed selection. The two arms overlap in the side projection, so equipped oblique rechecks also matter. |
| Contact at frame 55 | Native side frames 53, 55 and 57 show no visible joint/cuff jump at the approach-to-entry boundary. The sampled spacing becomes very small near contact, then the knees/body continue into the press. This reads as controlled placement followed by a press; a sharp, forceful impact is not established by these samples. |
| Blade and soil | The low diagonal shaft is retained. The blade lowers to the surface then becomes partly occluded during entry, clearest in side view. The equipped projections show substantial remaining blade face, so soil-entry depth is less obvious without disturbed-earth cues. No lift, load, throw or withdrawal is present. |
| Early left sleeve/chest | The native f13/f15/f17 checks and enlarged cap crops show no new exterior slit, skin bleed or detached cap. The separate mesh review reports additional interior sleeve contacts around f14–16; these pixels do not certify those contacts away. Frames 14 and 16 were not rendered. |
| Shield and outfit | Equipped front34/left retain a seated shield, readable production clothing and connected exterior sleeve caps. The shield obscures part of the far arm in left view. No new exterior protrusion or equipment separation is apparent. |

The main naturalness qualification is the two-stage feel suggested by sample spacing: the arms extend and place the blade, then the deeper crouch supplies the final press. The author must judge whether that reads forcefully enough in the actual review playback. No actionable exterior break was found in the rendered selection, but that is not a declaration of collision-free interior clothing.

## Limits

This review covers every rendered selection, not all 73 native frames or the independent 145 full/half-frame inspection samples. Intervening native poses remain unviewed as pixels. The GIF was decoded but not watched continuously; no continuous-playback quality claim is made. Skin/contact, rest asset, bounds and continuity passes are separate mechanical evidence and do not establish naturalness or author approval. Right-view shield removal is diagnostic only. This is approach and soil entry, with no recovery, complete dig cycle, sprite export, installation or full game-camera review.

Only this review note was written. No motion, scene, code, authority or game files were changed, and no render job was started.
