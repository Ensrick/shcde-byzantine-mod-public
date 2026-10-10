# R135 export interruption and equipment audit

Reviewer: Sol, self-audit. Game installation remains0.1.60; no game writes.

Observed export failures: sprint_javelin could not save a mask PNG; sprint_sword
raised Windows1450 (insufficient system resources) during stat. At collection,
available commit memory was about2.9GB, while two render workers each held about
5.6GB of commit and a separate CPU equipment check held2.7GB. Disk still had
28.6GB free. Commit exhaustion is strongly supported; no assertion is made about
which unrelated process consumed the rest. Other apps were not stopped or changed.

The eighteen complete walking banks are preserved. Failed and interrupted logs
and any invalid partial PNGs are retained under the output's failure_20261009,
with hashes/collection time in inventory.json. Valid raster files are reused.
The previous coordinator propagated exceptions only after its executor waited
for queued work, so later idle jobs started after the two failures. That is a
separate reproducible control-flow defect, not proof that those idle jobs failed.

Correction: one render worker;8GB available commit/4GB disk before a new group;
2GB commit/1GB disk checks at every beauty source sample and mask frame. Windows memory is read
through GetPerformanceInfo; no paging setting or other app changes. The actual
resource function passes six injected low-memory/low-disk/exact-boundary cases
and a live read-only snapshot. The coordinator now stops at the first failure,
writes machine-readable stage/resource evidence, and verifies/reuses completed
raw and finished banks. Original saved input hashes, render quality and all
appearance/animation parameters remain unchanged. Successful resumed export,
packing, installed-byte verification and author acceptance remain separate gates.

The independent full source-sample equipment check covers332 poses over all12
exported actions. Maximum palm attachment error is2.53e-7m; all sheath local
frames remain constant. The three-surface BVH audit reports48 carrying samples
with hilt/sleeve or hilt/torso surface pairs:16walking (maximum14pairs), all32
sprinting (maximum121pairs). Alert/rest javelin sources report zero on those
specified surfaces; drawn-sword sources have no occupied sheath to test. This is
not zero-contact certification. Enclosed-volume, blade/hand and suspension
contacts are not covered. Preserve the approved R131 fitting rather than making
an unreviewed pose/attachment correction during this appearance deployment;
retain these carrying contacts under U-VAN-13 for visual/author review. Do not
describe the332 attachment checks as proof of collision-free motion.

Acceptance matrix: approved paint/darker team materials and R3 steel weapon
appearance unchanged; all9patterns/all8facings/current12banks required; same
native sample timing; saved per-player remaining-pool choices; stock/non-Vanguard
units/stats/sounds/hooks unchanged; failure refuses installation; exact rollback,
whole-install ABI and installed-byte gates required. Legacy action banks and
remaining sheath-contact acceptance remain open. No game launch or desktop use.

After the verified staging relocation, the idle worker hit the explicit 2GB
commit reserve at alert_javelin / diagonal_white / source phase7. The exception
recorded 1.08GiB available commit; it exited before starting the next sample.
Its log and receipt are retained under `failure_alert_20261009`. This was the
resource guard operating as intended, rather than another failed PNG write.
Other Blender processes remained untouched. Work waited until a fresh read
showed more than10GiB available commit, then resumed with the same renderer,
original input hashes and verified completed frames. The game remained0.1.60.
