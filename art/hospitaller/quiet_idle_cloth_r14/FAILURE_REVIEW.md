# R13 Cloak Catch Investigation

Issue X-ORDERS-03 remains OPEN. Self-audit, started2026-10-09, completed2026-10-10
and recorded in manifest.json/visual_review.md. No installed version changed: this is a native 3D
review defect, not an in-game acceptance result.

## Contract

| Requirement | Evidence / acceptance |
| --- | --- |
| Separate standard idle, very slow head turn, little body movement | Complete paired eight-second action, six fixed views; author verdict pending |
| Fix cloak snag on hand/sword | Actual R13 frozen regression RED; fresh native candidate uses same exact inspection action; every published phase tested |
| Preserve approved inspection motion | Actual source/candidate action-curve digest, not a substituted idle used as proof |
| Preserve equipment, fingers, native limits and prior actions | Reopened full-action native guard/mount and protected datablock/curve checks |
| Always mantle/cloak ON and OFF | Same scene, cameras, timing and native-material renderer, visibility-only variant |
| No surprise cloth physics | Raw native samples frozen in new display objects; no enabled Cloth/Collision in delivered scene |
| No unrelated changes | No sprites, runtime/config/install, game launch or desktop control |

## Frozen Failure

R13 commit71e91cded5; scene SHA256
aa073fa92acb13486d0117bbb9c0235937bca545d3d2d032e6a553ed7841e99f.
Existing Downloads R13 GIFs and private scene/cache are untouched.
Exact author report in README. Great credits the shown motion, except the
explicit cloak catch; it does not approve cloth or the full action bank.

Read-only actual-contact diagnosis found blade/cape intersections before lift,
and a different late return catch: pommel1626 pairs at frame256 and glove391
at301 in the new targeted diagnosis. Sheath/cape
contacts persisted on the other side. Actual critical R13 decoded pages00/09
and the new matching four-angle five-phase proof were opened. These are facts,
not a claim that the old frame sampling alone proved visual quality.

## Correction And Causal Limits

Fresh native cloth starts from the actual approved R11 base garments. A smooth,
one-time initial/rest drape adjustment moves the free right-side cloak panel
rearward by at most0.42 native scene units, fading before the sewn seam. Original
garment geometry, UVs/materials and the source remain protected. No per-frame
projection, clipping, shortening or deleted cloth is used. All native samples
are retained unfiltered before freezing.

Contact configuration uses both sides of collider faces instead of inherited
single-side culling; inner thickness0.006 replaces inherited0.2, while outer
thickness0.014 and friction0.3 stay fixed. Headwind is smooth/noise-free at3.
Actual body/gear/closed-skin/layer colliders remain enabled during the bake and
are disabled again only in frozen playback. Original graded support and
goal-spring damping are retained; this is guided cloth, not a calibrated fabric.

The initial source intersects equipment and the returning hand meets the cloth;
these reproduce the failure. The combined corrected contact/rest setup is tested.
No isolated factorial bake established how much each parameter contributes, so
do not claim a specific Blender solver bug or culling alone as the root cause.

Old acceptance recorded cloth intersections as debt, rather than making the
reported hand/weapon catch a rejecting gate. R14 adds an actual regression for
four sword parts, glove and sheath through every published phase. Body/cloth
crossings, sewn-layer contacts, containment, exact cloth-loop closure and author
naturalness remain separate open conditions, not silently relabelled passes.

## Metadata Caveat

The first quiet body receipt inherited R13 inspection-only fields and a legacy
gaze placeholder. It is preserved as build_inherited_metadata.json; those fields
were mechanically removed from build.json without changing the candidate bytes
or animation. No gaze/inspection result is attributed to the quiet look-around
idle. Recipe now drops those fields before building; audit never consumes them.

## Remaining Review

Quiet cloth A failed the added complete121-phase gate:20 glove/cape triangle
pairs at its first visible frame61 only; the earlier25-phase native audit
already recorded that contact. Preserve quiet_cloth_a, catch_quiet.json/log and
all A renders. Inspection repair A is clear through its complete121 phases.
Quiet B tests a separate extra60-frame native pre-roll, not an output-frame
deletion: a new action holds its rest pose before the same eight-second visible
motion. Every original visible body pose is compared exactly after shifting;
the complete cloth is freshly simulated/frozen again with unchanged settings.
The first pre-roll helper failed before opening any scene: a wildcard helper
import replaced its HERE path, so the local catch module was not found. Its
recipe/log are retained as warmup_import_a.py/body_b.log; corrected code resolves
its own __file__ explicitly. No body candidate or native bake ran in that failure.
New scoped scripts now import only the named helper dependencies, so source
constants cannot silently replace their own paths. This import cleanup does not
change their motion, cloth settings or evaluated results.

Final quiet B passes the complete121-phase catch gate, with all241 visible
body controls preserved after the60-frame shift. Corrected inspection A also
passes all121 phases with exactly unchanged R13 active curves. Both301/361 raw
native cloth sequences are frozen and checked against their actual evaluated
driver clocks. All44 decoded final ON/OFF chronology pages were opened; specific
observations and remaining cloth/body/loop conditions are in visual_review.md.

Native guards are scoped conservative checks, not clinical joint limits.
Triangle-crossing checks do not certify all containment/finger contact or
continuous-time physics. User decides shown motion/cloth quality. Other shields,
the complete one-handed action bank, rights clearance and game remain open.
