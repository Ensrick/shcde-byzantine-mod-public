# Preserved walk fitting studies, October25

Expected: current accepted normal fist/forearm shield support on the liked
complete axe walk, with no changes to stride/right hand/axe/cloak and no new
equipment-body crossings. No installed version or live-game test is involved.

Observed A:121 samples preserve50+ protected channels and the normal fist, but
accepted hardware intersects old-walk torso/waist/thigh surfaces. Actual weighted
triangle diagnosis distinguishes these from intentional closed-fist grip contact.
Guard/candidate native rest and hand-to-forearm/support mounts match, so this is
a posture-specific clearance failure, not a distorted hand or incorrect strap
attachment. Exact A scene/check/log/helper pins are in FAILED_A.json.

The first read-only arm study used the native spine's localY as character
forward. Native boneY follows the spine; the changed contacts worsened. Preserve
that study and exact source under _work/varangian/axe_walk_fit_r1/failures/study_a
and FAILED_STUDY_A.json before correcting the axis. The corrected study uses
rest-to-pose orientation applied to character-forward(0,-1,0), with identical
surface gates and18degree scope bound.6degrees still contacts at late phases;
10degrees clears all tested phases and is selected for the separately saved B.

Saved B passes the same complete121 half-frame surface/shape/replay checks.
The10degree adjustment rotates the native upper arm about its fixed shoulder;
elbow/forearm/wrist/digit local bases remain fixed to their accepted/source values.
All other motion and the actual cloak surface are preserved. Neither candidate
rewrites the source or an approved scene. Numeric checks do not confer approval.

Sol self-audit under ENGINEERING_REVIEW.md and FAILED_CHANGE_REVIEW.md: failure
and failed helper preserved before repair; baseline reproduction, exact source
hashes, local/weighted geometry diagnosis, narrow bounded correction, saved
complete checks and native multi-angle inspection recorded separately. No
independent review, new cloth simulation, export/install/runtime or in-game
acceptance is claimed. Full visual review and author verdict remain required.

B's full surface audit exposed sleeve/cloak crossings despite clear equipment.
This reopened the cloth fit. A pre-save C topology guard correctly stopped the
first build because evaluated Solidify doubled the raw vertex count. The fixed
sampler temporarily disables viewport Solidify only while measuring raw native
vertices and restores actual viewport/render flags before saving. Final checks
use the evaluated rendered shell. The failed helper/log is preserved separately.

Saved C/D partial fits still increased contact at the shoulder-wrap hem. Actual
contact vertices place it at1.198-1.243m; the shoulder is1.283m. The fixed1.20m
lower fade suppressed the necessary movement there. Selected E uses a common
world-space field for both connected cloak pieces and a shoulder-relative lower
fade. Maximum evaluated shell movement is0.032771m, within the original40mm
bound. Original cloak key data/values, gait and rest rig remain unchanged.
All121 saved half-frame equipment checks pass, with no increases in tested
arm/cloak surface contacts. This does not claim continuous collision or universal
containment coverage.

The first final-audit report writer failed after its assertions passed because
runpy replaced the callback's global name. The corrected callback captures its
writer directly; the retry passes and writes the E asset/articulation report.
The first final proof entry failed before creating frames because Blender does
not add that helper directory to sys.path. Explicit entry-path initialization
fixes it. Both failed helpers/logs are preserved before correction.

Final visual self-review examined183 frames in twelve game/quarter/side banks
and16 equipped/inner-arm/unobstructed480px proofs. Native tiles are320x384;
the display platform reduced the larger banks by2.5percent. Appearance and
support look continuous in these images; this is same-agent frame inspection,
not real-time playback or independent review. Exact media hashes and actual
inspection limits are recorded in VISUAL_REVIEW.json. Three complete clips are
packaged for the author. No automatic approval, export/install or runtime change.
