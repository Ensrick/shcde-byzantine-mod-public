# Danish greataxe ladder climb R3

3D-approved on 2026-12-09. [Exact author verdict](AUTHOR_APPROVAL_2026-12-09.json). The author requested that the greataxe stay
tucked close during the full climb. The right hand grips just below the head,
and the left hand and both feet climb the existing 30-degree ladder.

- [Game angle](C:/CodexArtReviews/byzantine-varangian-danish-held-climb-r3/axe_climb_game.mp4)
- [Right side](C:/CodexArtReviews/byzantine-varangian-danish-held-climb-r3/axe_climb_side.mp4)
- [Four stages from the side](C:/CodexArtReviews/byzantine-varangian-danish-held-climb-r3/side_contact_strip.jpg)

The source is the preserved Danish climb R2 (39b8a70c), which uses the Vanguard
R94 climb and the approved deep red outfit. The entire two-rung ascent retains
its original timing and moves 0.52 m vertically and 0.30 m toward the wall.
Both fixed cameras include the ladder for context. Each video includes 145
frames at 30 fps, covering frames 1 through 289 of the 60 fps action.

The carry uses the native Danish right-arm controls and the palm mount from the
approved deep red stance. The carry elbow sits about 4 mm inward of the shoulder
in the first frame. The hand is about 140 mm closer to the body than in the
reproduced wide carry. Saved verification checks 577 samples for 55 protected
bones, 20 right-finger bases, shield and ladder transforms, and baked cloth key
values. These compare equal to the source. The axe stays attached to the fixed
palm mount. The weapon surface clears the sampled ladder, body, armor, shield
and cloak at all 289 native frames, excluding its intentional hand grip.
These are sampled triangle tests. Arm armor and the retained cloth bake have
overlap in the separate sleeve check, and final garment fitting remains open.

The initial fit report failed to serialize a NumPy scalar. The later saved
checker exposed an empty bare-skin arm region. Both failures and their source
scripts remain under `_work/varangian/danish_held_climb_r3`. The corrected
check measures the weighted arm regions of the actual visible armor and reports
their contacts separately. No saved source was overwritten.

The editable candidate, manifest, check logs and frozen asset hashes remain in
`_work/varangian/danish_held_climb_r3`. The video is for author review before
final garment fitting, sprite production and game integration.
