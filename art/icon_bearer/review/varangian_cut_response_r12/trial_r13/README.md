# Rejected R13 cape collider trial

Saved scene: `D:/CodexArtReviews/icon_bearer_varangian_cut_response_r13/icon_bearer_varangian_cut_response_r13_LOCAL.blend`.
SHA256: `a762c37eb545035b84092ec0eaf40d8880d3d005614c528e0d953caa1cce089d`.

The livelier R12 input and independent banners are preserved. A fresh current
body collider with normal-based collision impulses disabled was added only
to the cape collision collection, and its native cache freshly baked. This
did not fix the clipping. The RED saved hotspot check finds surface crossings
including90 at247.5 and78 at247.75; even the raw cloth surface before Solidify
crosses the body. No source promotion, sprite export or installation occurred.

The detailed diagnosis finds zero geometric difference between both actual
body colliders and the current rendered body at8 sampled poses. Contacts have
zero exclusion-group and sewn-pin weight. The failure is not explained by a
missing/stale collider or fully constrained neckline. Next trial changes
native temporal resolution, retaining physical duration, rather than adding
another duplicate collider or reshaping the output. See the parent README.
