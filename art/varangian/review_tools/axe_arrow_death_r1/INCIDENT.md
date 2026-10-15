# Import input-list alias, 2026-10-14

Sol self-audit, not independent review. The first build stopped before saving a
candidate. The exact helper, logs, worker receipt, source samples and full asset
snapshot are retained in review/axe_arrow_death_r1/failures/import_list_alias,
with hashes and collection time. No approved scene or game file was changed.

The native library API replaces the items of its supplied object-name list with
Object references. Passing the shared ARROWS list directly changed that list;
the subsequent object-name guard compared strings with Objects and rejected it.
The actual imported object names were correct. This is a reproduced helper
bookkeeping defect, not evidence of malformed model geometry.

The real Blender import_probe.py runs the original and copied-list variants on
the same protected source. The original guard fails and its names become Object;
the copied input preserves string names and passes. import_regression.json
records that native red/green result. Production now passes list(ARROWS). Re-run
the failed build in a new owned stage, then check the reopened candidate's exact
body/hands/cloth/props, arrow source matrices and actual equipment contacts.

Acceptance remains the complete three-angle arrow death, with current normal
hands, original fitted forearm shield, independent axe drop, continuous cloak,
embedded arrow and no melee blood. Numeric checks and an import pass do not
approve the action. Author review remains pending; no export/install/game work.

The first saved native contact audit found195 feather/axe crossing rows beginning
at63.5, continuing through the corpse hold. Original arrow world matrices had0
error, chest entry stayed within1.851mm and minimum floor height was7.43mm. All325
protected body/hand/cloak/gear fingerprints and198 original action curves were
unchanged. This isolates a loadout mismatch: the original sword arrow placement
does not clear the dropped axe. The saved candidate, complete reports, logs and
helpers are preserved in failures/arrow_axe_settle before correction.

fit_arrow.py reproduces the actual first feather/axe contact, then searches only
bounded rigid arrow rotations about its original chest entry. It retains the
original shaft/feather geometry and every approved body/hand/shield/axe/cloth
track. A complete saved321 half-frame contact check follows any search winner;
the declared arrow delta is checked against the actual source matrices. The
exact325-frame baseline fingerprints may be reused only after verifying the
immutable approved base SHA256. This is Sol's scoped self-audit; author pending.
