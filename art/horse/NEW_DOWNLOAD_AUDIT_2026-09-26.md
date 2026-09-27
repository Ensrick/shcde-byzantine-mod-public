# Newly downloaded horse asset audit

The author's `C:\Users\danjo\Downloads\ultimate-animated-animals-horse.glb`
was checked without modifying it. SHA-256:
`03225ca4e8471e0d8ec9891accf64a0c7b8bce2b398c93d67d1460f245b9bc0a`.

Its glTF 2.0 file has one `AnimalArmature` skin of 50 joints, a horse mesh in
eight material primitives and 2,182 triangles. It has 13 named clips:
`Walk`, `Gallop`, `Idle`, `Idle_2`, `Idle_Headlow`, `Eating`,
`Attack_Headbutt`, `Attack_Kick`, `Death`, `Gallop_Jump`, `Jump_toIdle`,
`Idle_HitReact1`, `Idle_HitReact2`. The clip lengths and triangle count match
the already-vendored `assets/Horse.blend`. The two hit-reaction names differ
slightly in the conversion. There is no trot or canter in the new GLB.

`assets/Horse.blend` is retained as the reproducible source because
`Horse_RealSize.blend` and `Horse_Gaits.blend` already normalize its size and
correct hoof contact for the 40-update sprite cadence. The derived canter is
documented in `README.md`. The downloaded GLB offers no additional gait, so
the project does not need to vendor a second copy.

The [original pack page](https://quaternius.com/packs/ultimateanimatedanimals.html)
labels this pack CC0. The vendored pack license text is in
`assets/LICENSE_UltimateAnimatedAnimals.txt`. Quaternius' current
[site-wide licence](https://quaternius.com/license.html) is newer; the pack
page and included licence explicitly identify this older pack as CC0.
