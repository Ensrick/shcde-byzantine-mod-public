# R155 right saddle-side lance placement

**Static position preview only, not an animation/game-ready correction. Author
verdict pending. No export, runtime, installation or desktop work.**

R154 was wrong: it placed the butt on top of the saddle near its center and
invented a socket/ties. The author wants the extra lower shaft to run down
alongside the **right side of the saddle**, close to the rider. R154 exact
sources/media and the author's rejection are frozen in AUTHOR_REJECTION.json.
The new candidate starts from protected R147, retaining the original cape,
actors, fists, bow/shield, materials, geometry and body/shooting actions.

The canonical2.76m pole passes beside an actual evaluated saddle-side surface
on anatomical right(-X; horse forward-Y). Its lower endpoint is below that
surface, not placed on top of the cantle. The existing rifle-style sling has
two shaft attachment cuffs. There is no socket, saddle tie, bracket or new
mount. No physics simulation or source animation is changed in this round.

static_fitting_A.json gives the actual bearing surface, shaft axis, extra lower
length, visible-gear intersections and original-data fingerprints. The saved
audit independently reopens the rejected R154 and new R155 scenes: the old
pole lacks the required lower extension; the new pole extends below the
right-side bearing. This local position test does not certify the full action.
All gear intersections remain recorded; a numeric pass is not visual approval.

Four native angles show full horse/lance and closer saddle/back placement.
Composition adds gray backing/labels only. The user reviews this static
position before any turn/shooting/riding/cape/variant propagation. Existing
scoped shooting approvals remain intact. U-BOR-01 stays open.

## Reproduce

1. setup.py freezes R154's exact sources/media and claims only the static change.
2. Run build_static.py through ../rested_carry_r149/run_local.ps1 with a fresh
   tag and hidden headless Blender4.4. Existing output paths refuse overwrite.
3. After actual process completion, run compose.py with bundled Python; inspect
   every angle in saddle_side_close.jpg and saddle_side_full.jpg.
4. Run audit_static.py through the hidden runner. It reopens both exact scenes
   and checks original geometry/hosts/materials/actions/evaluated pose, original
   visible cape, shaft rigidity and saddle-side lower extension at frame691.
5. finish.py binds sources/audits/media and verifies a backup in
   C:/CodexArtBackups/border-rider/saddle_side_r155. No source promotion follows.

The initial static attempt failed before saving: nearest-surface queries too
far outside picked the low blanket rim; position scoring preceded its lower-
extension constraint. static_attempt_A_failed.py and static_attempt_A_error.txt
preserve it. The correction queries the actual saddle side closer to its
surface and filters invalid lower-extension candidates before scoring. It
does not weaken the failed constraint or modify the actor to fit the pole.

The second build saved/validated the source and rendered all8 native images,
then its receipt serialization rejected a NumPy boolean. The failed script/error
are preserved as static_attempt_B_serialization_failed.py / *_B_error.txt.
recover_receipt.py reopens the unchanged saved scene and original source,
rechecks preservation and measures the actual saddle-side bearing, then binds
the existing native images. No geometry or renders are regenerated for this
bookkeeping repair. The serializer now converts NumPy scalars explicitly.

Process lesson: distinguish the shaft's **side-bearing point** from its **butt**
before building attachment gear. Ordinary “on the saddle” does not authorize
an invented top socket. Validate anatomical side and visible lower extension
in a static side/rear proof before changing physics or a whole animation bank.
