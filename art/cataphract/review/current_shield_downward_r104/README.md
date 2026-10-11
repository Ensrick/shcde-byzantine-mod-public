# R104: current scale downward lance and shield compatibility

Isolated equipment diagnostics on the exact author-approved R94 downward-lance
source, using all sixteen R100 gear-only shield libraries. This work does not
repair the separate R103 medium-thrust failure or change any approved source.
No sprite bank, runtime routing, installation or game acceptance is supplied.

Result: the contact gate failed for all nine teardrop styles. Each has 22
crossing samples within phases 7..19 (not a continuous interval), against the
horse head/body, head/neck armor, bridle and reins. The highest summed triangle
pair count is 1,980 at phase 13; pair counts are not penetration depths. The
three targeted phase-13 gold Chi Rho views visibly confirm head/tack crossing
the shield board. All seven round styles and the original round baseline have
zero measured crossings over the 201 checked phases. The proposed teardrop
combination is blocked; no repair or production promotion was made.

All 197 native views across 13 sheets were inspected, with two complete
2.5-second clips decoded for timing. Protected native evaluated body, rig,
weapon and cloth signatures match before/after append and on fresh saved
reopen. The medium and downward sources have identical horse geometry at all
201 samples, but different shield-carrier transforms at 179 samples. Equipment
compatibility must therefore be checked for each complete action. The R103
failure remains unchanged.

Protected scene:
`art/cataphract/review/scale_actions_r94/_work/Cataphract_Scale_downward_R94.blend`,
SHA256 `7883fd8eefdea361d7e43f05efbfa8109f8c734fa0af7c26e79ad2c655b1de36`.
`authority.json` verifies this scene against the actual R96 action-list schema,
its R94 receipt and the author's shown four-action approval. The historical
R94 receipt's PROPOSED label does not supersede the later author verdict.

Motion: complete R67 downward action, adapted from the approved Border Rider
R118 action,100 frames/40fps/2.5seconds, with preparation, drive and recovery.
Underlying human-authored source is Quaternius UAL1 `Punch_Cross`, CC0; the
mounted spear adaptation is documented in R67. It is not mounted mocap or a
new retarget. The approved right palm/lance grip and all original fists remain.
Full-scale armor, fitted sleeve Twist binding, cloak and plume are the native
R94 scene's existing geometry and evaluated secondary motion; no new solve.

The body/equipment inventory comes from the actual native scene. All33 visible
non-shield actor/equipment/cloth surfaces are protected, along with both rider
and horse bone matrices, shield carrier and both weapon matrices. The checker
compares their evaluated signatures at201 integer/half phases before and after
appending the libraries. Raw mesh/UV/weight and original shader signatures stay
exact. Fresh saved-scene verification repeats the complete-action comparisons.
Existing native arm controls and calibrated left-elbow hinge remain enforced.

R94 downward has only its original small round shield, not the full hidden R77
catalog. Appended shield surfaces are checked against exact R100 raw signatures,
pinned library hashes and frozen frame-zero carrier-local geometry. This is not
equality against nonexistent current-source hidden counterparts. No original
actor from the package donor is imported, and the original source is read-only.

Contacts: evaluated triangles, bounds and actual narrow-phase crossings against
all protected visible surfaces, including horse head/bridle and weapons. All16
variants are measured through201 phases, and the original round remains a
separate baseline. Samples do not certify continuous clearance, containment,
clinical anatomy or positive hand/strap grip. Existing handle offsets remain.
The separate triangular shield family is still a coverage gap.

Native review uses fixed quarter, side and rear cameras, with the actor unturned.
The white-chevron teardrop and white-floral small round each show25 phases at
10fps through the complete2.5-second action. All16 receive quarter/rear stills,
plus twelve native arm/grip close-ups and three targeted shield/horse-region
close-ups. One steel finish only; source/R100 shader colors are untouched and
are not a new game team-depth proposal. R101 masking remains separate.

Read the current measured results and self-review status in `checks.json`,
`contact_summary.json`, `saved_verification.json`, `self_review.json` and
`progress.json`; media/recipe/backup receipts pin the actual outputs. Review
`INCIDENT.md` before any repair. Successful job exit means measurement finished,
not that contacts passed or that the author accepted additional gear.

First-run commands in a separately claimed fresh output directory:

```powershell
py -3 art/cataphract/review/current_shield_downward_r104/authority.py
& art/cataphract/review/current_shield_downward_r104/run.ps1 -Script inventory.py -Tag inventory -TimeoutSec 180
& art/cataphract/review/current_shield_downward_r104/run.ps1 -Script check.py -Tag checks -TimeoutSec 900
& art/cataphract/review/current_shield_downward_r104/run.ps1 -Script verify_saved.py -Tag saved -TimeoutSec 900
& art/cataphract/review/current_shield_downward_r104/run.ps1 -Script render.py -Tag render -TimeoutSec 1200
py -3 art/cataphract/review/current_shield_downward_r104/finish.py
py -3 art/cataphract/review/current_shield_downward_r104/media.py
```

Preserve existing logs/candidates/renders; runners refuse reuse and native
outputs refuse overwrites. `setup.py` is a one-time recipe derivation record,
not permission to regenerate or overwrite this review. The committed final
scripts and receipts describe the actual recipe. Blender is headless, two
threads/two cores/BelowNormal with bounded owned processes. Existing OptiX and
FFmpeg only; no environment/dependency or game/desktop changes.

Pending: author equipment/contact review, separate R103 correction, remaining
action/loadout coverage, masks/facings, timing/atlas/native routing and game
acceptance. R97 rest-fitting and R98 gait/cloth decisions remain pending.
