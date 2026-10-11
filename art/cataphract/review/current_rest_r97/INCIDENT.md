# R97 native fitting failures

The first builder failed before saving a candidate: Blender library loading
replaced the caller's `names` list entries with objects. The subsequent semantic
name concatenation raised TypeError. Source scenes, model and installed bytes
were never written. Exact recipe/logs are preserved in `_work/failed_a/`.

The production append helper now supplies independent copies of object/material
name lists. `append_regression.py` reproduces the original mutation with actual
Blender library loading and exercises that same corrected helper. This tests the
append contract only; geometry, motion, contacts and author approval remain
separate. ENGINEERING_REVIEW and FAILED_CHANGE_REVIEW were reread before repair.

Read-only discovery also reported two wrong documentation/script paths; the
actual art documentation and sleeve recipe were then found and read. No model
change arose from those missing-path reads.

The first complete native fit passed145 motion/cloth samples but failed visual
review: the source's hidden mesh carrier was made visible, producing a large
triangle under the actual round shield. Its round-support also retained an
archived death-only action. The failed97bc8930 native scene, recipes, checks,
render receipt and log are in `_work/failed_b`; all76 images remain under
`_work/renders/head_turn`. No source/native action or game file was changed.

The narrow correction takes display visibility from the primary R91 inventory,
retains hidden carriers, and detaches appearance-only object tracks while keeping
their original action data. The reviewer now gates every imported object's source
visibility and unrelated-action absence before rendering. The actual failed
saved scene is exercised by `visibility_regression.py`. Recheck complete action,
equipment and cloth; these narrow checks do not certify them. Current tailoring
rest-key coordinates are also retained with the disabled original cloth setup.

The first visibility-gated rebuild stopped before saving: the discovery inventory
covered mesh/armature objects but omitted the Empty round-support. Its old partial
inventory is retained, as are exact `_work/failed_c` recipe/logs. The builder now
reads all11 named appearance objects directly in the primary R91 scene before
append, including its invisible mesh carrier and visible Empty. Missing named
objects refuse the build; no inferred default visibility. The saved receipt binds
that complete visibility map to the source SHA for the reopened reviewer.

Media composition initially selected the bundled Python, which lacks
imageio_ffmpeg. It stopped at import before writing images/media. The failed
recipe is `_work/compose_first.py`; the actual error was ModuleNotFoundError.
The unchanged established Python3.13 (`py -3`) has Pillow and its FFmpeg adapter;
its existing FFmpeg binary was verified before composition. No installation or
runtime/dependency change occurred.

The source comparison initially treated a public manifest's observations
descriptor as its array. `_work/source_regression_first.py` retains the failed
reader (TypeError before output). The corrected reader follows its exact local
file, verifies the public SHA/count, then compares all original action samples.
These are discovery/reader corrections, not fixes to captured model movement.

The final contact audit detected an omitted original target: the upper-tail
closure crosses the cape at some rest phases (maximum186 triangle pairs). A
separate read-only evaluation of the actual original gentle-rest recipe reproduced
exactly the fitted counts at all25 measured phases. Preserve the original source
and new fitting as evidence; this inherited gap was not tested by the old idle
receipts. Current scale torso contacts reach183 versus16 on the old torso; the
different surfaces prevent a clearance-equivalence claim. Record both as open
production gates, not a solved collision or new author approval. Rare-shake
original tail comparison remains unmeasured. No free cape motion is changed to
hide these findings.
