# Saber timing correction

Author: "you can cut a bit of the extra bits at the end of the downward strike,
and cut a bit from the beginning of the upward strike. Both have the same
strange delay of the saber from the upward cut that somehow looks a bit unnatural".

This is native3D feedback, not failed game QA. Protect commit7bfbd68e and all
R65/R68 native scenes/previews; their prior source approvals remain historical.
X-MAMELUKE-01 remains open. No installation, game or desktop access.

Observed timing: R65 low draw-through lasts450ms and recovery500ms. R68 adds
600ms preparation before replaying source44–72; source44–57 is325ms of low
setup before the upward drive. Both use this same locally keyed mounted saber
path. The low section contributes to the visible hesitation. Source source57
is named "under",61 "rising",64 "uppercut". The saber is rigidly recomputed
from the evaluated hand each pose; numeric grip checks do not establish natural
timing and did not catch this style defect. No mechanical lag is inferred.

Candidate changes time only, for every body/horse/weapon/coverage pose together.
Downward retains source0–28 exactly at the same clock and shortens low/recovery
to total1500ms from1800ms. Upward shortens complete preparation and the shared
low setup to total1000ms from1300ms. Monotone cubic clock joins have nonzero
continuous rates; no pose range is skipped, no single joint or blade delay is
introduced. New timings need author review. Checks must cover all candidate
half phases, source-equivalent poses, actual saved matrices/geometry and complete
native-material multi-angle rendered loops. Finger/material/guard/source hashes
remain protected. No test closes the style issue without the author's verdict.
