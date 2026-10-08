# Vanguard celebration: upright kite R119

Source R118 at 0bfe9e5a is preserved, including failed preview media. The author
rejected its upside-down shield and approved the right arm. See INCIDENT.md and
r118_verdict.json. R119 is a separate shield-only proposal, not installed.

Run headless Blender build.py to derive the saved candidate; it refuses to
overwrite an existing scene. Run verify.py and check.py independently against
the saved files. The shield's calibrated local -Z tapered tip/+Z rounded top
and Y face normal define the correction: 180 degrees in its face plane about
the unchanged attachment origin. No mesh, texture, finger or limb edits.

verify.py uses the existing R117 snapshot definitions without executing its
entrypoint. All protected object settings, mesh/UV/weights, materials, action
inventory and active-action curves are identical except the declared shield
rotation. Every66-bone evaluated matrix and sword world matrix is exactly
identical at169 half-frame phases. Tip direction fails on every sampled R118
phase and passes on every R119 phase (minimum upright separation1.077m).
The preserved origin/forearm parenting and rear-view support are checked
separately; a direction pass is not proof of correct straps on arbitrary rigs.

check.py reopens both sources and checks authored assets, original donor keys,
40finger poses, current rigid mounts and equipped/weighted visible arm contact
coverage at169 phases against torso/helmet/boots/legs. No sampled crossings.
Intentional grasp is excluded; this is not continuous collision, containment,
or universal joint safety certification. Original donor matrices are unchanged.

render.py renders the complete3.5-second action at42 phases in each of three
fixed production-material views; compose.py validates decoded GIF pixels and
durations. All126 phases were inspected on nine complete contact sheets, with
front frame1/rear frame37 also opened at full512px. See media_review.json.

Regression lesson: round-shield donors need a semantic long-axis check when
equipped with a kite shield. Preserving a mount and passing geometry contact
tests does not establish its orientation. Derive tip/top from the actual mesh,
not the prop name. Initial shape-guard probe incorrectly expected the rounded
top's apex itself to be wide. It stopped before mutation; its failed log remains
in the external work folder. The corrected guard measures the actual upper
12cm band (>30cm width), while retaining the independent semantic tip check.
No scene change was made to satisfy this diagnostic correction.

Candidate and complete action await author review. Display rig66/native rig70
migration, transition to Vanguard relaxed idle, eight-facing export and actual
developer Cheer routing remain open; digging remains separately blocked on
corrected complete Hoplite digging. Redundant count-only reviews stay waived.
