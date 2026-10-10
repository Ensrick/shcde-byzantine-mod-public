# Actual Still Review, R15

Self-review by Sol, 2026-10-10. PROPOSED; author colour verdict pending.
Opened all five actual final PNGs from Downloads, not just metadata/source
frames. Matching publication hashes and dimensions are in manifest.json.

| Published suffix | Actually inspected | Result and limit |
|---|---|---|
| Red_Before_After.png | All eight matched front/right/quarter/rear panels | Modest red lift; front mantle closer to coat. Rear remains naturally shadowed, not made uniformly bright. White print, metal, outfit silhouette and exact pose preserved. |
| Angles.png | Four views with cloak/mantle ON and OFF | Same equipment and stance. Coat and outer cloth retain surface detail; no new blank/cropped view. Static colours only, not a new motion/contact verdict. |
| Blue_Black_Before_After.png | Blue/black front/rear on both sides | Red-only gain not applied; outer balance modest. Black reads deep black rather than grey. Shaded backs remain dark. |
| Teams.png | Front/quarter for all eight native colours | Distinct red/blue/orange/yellow/purple/black/cyan/green, readable white crosses and metal. Current selected Hospitaller pattern/Heater1 only, not every cross/pattern/shield combination. |
| Readability.png | Before/after actual game camera at 96px height and nearest-neighbour4x | Red change survives reduction; chest cross/helmet/sword remain legible. Deliberately reduced proof, not an atlas export or the installed unit's measured height. |

Measured means use actual unoccluded garment-role pixels after native tint,
not guessed nominal material brightness. Across the four measured red-coat
views (front/right/quarter/game), mean channel brightness rises about10.4-10.8%.
Cloak about17.0-19.3%; mantle about16.2-18.0%, including the separately requested
outer balance. Rear coat is occluded and is explicitly not measured. These are
render-specific statistics, not perceptual quality thresholds or author approval.

All100 native outputs are nonblank/unclipped with minimum four-pixel alpha
margin. Before/after team and role masks and all neutral/mask alpha are exact;
zero-coverage tint pixels remain exact to each neutral render. Preserved shader
inputs do not assert byte-identical lit white/metal pixels across altered cloth
bounce. Old R14 GIFs still have old colours; R15 static materials do not change
the saved action/cloth motion or resolve existing body/cloth/loop debt.

Quiet and inspection copies pass saved/reopened preservation of143 meshes,
138/136 action curve sets respectively,144 objects,6 driver sets,82 packed-image
records and41 original material node/link records. Original four replaced slots
retain rollback materials. This is not a new bone-rest/constraint or full action
anatomy audit. The actual receipts pass; four corrupted receipt cases are rejected.
No sprites, runtime, config, dependency, installation, game launch or desktop use.
