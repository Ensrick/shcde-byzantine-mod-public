# Border Rider ordinary death: settled dropped spear — R56

Author requests that the dropped spear settle on the ground in **both** death
animations. This scene branches from the immutable accepted R54 ordinary death.
Only the spear's transform after frame 35 changes. The horse/rider fall, fists,
other props, meshes, materials and blood pool remain unchanged. No arrow is added.

Shared correction and check design: `../arrow_size_spear_settle_r56/README.md`.
Use `arrow_size_spear_settle_r56.py` with `ordinary_build` against the R54 source;
then `ordinary_check`, `ordinary_proof` and `ordinary_render` against the saved
ordinary R56 candidate. Run `compose_death_settle_r56.py ordinary` with Python.
Source/candidate hashes and actual preservation/ground results are in receipts.

The spear remains held through the original release, falls to evaluated ground
contact, levels and settles fully by frame 60. Both ends remain on the ground
through the held corpse pose. Author accepted the shown three-angle R56 clip on
2026-10-02: "That will do." Not exported or installed.

Fresh saved audit passes inherited 449 quarter-frame poses and 213 extra settled
spear samples. All 16 other source actions, 54 meshes, materials and original
fists remain unchanged. The final spear lies entirely within 3.82 cm of ground,
with a level shaft and a static world transform from frame 60 through frame 113.

All 111 native full-motion frames pass full-figure alpha bounds. Each GIF decodes
to 37 frames and 2,800 ms; the combined three-angle GIF is 1.49 MB. Three final
pose proofs and the six-phase sheet were inspected for the grounded spear.
Approval covers the shown clip; eight-facing production export and live QA remain.
