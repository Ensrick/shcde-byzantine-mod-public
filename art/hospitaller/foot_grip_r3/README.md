# Type XIV Grip R3

PROPOSED equipment correction, not complete animation or game approval. Shield
selection, skin/leather fitting verdict, inherited cloth and action review remain
OPEN under X-ORDERS-03. Failed R2 is retained; see INCIDENT_2026-10-08.md.

Author selected Type XIV/dark brown grip. R3 preserves that blade, guard and
pommel geometry, source materials, original right fist/finger pose and complete
R2 body action. Five new rigid equipment copies retain the failed originals.
Only the copied leather grip is lengthened axially, anchored at the pommel seat;
blade and guard move together along the existing grip axis. No body, wrist,
finger, blade-width or cutting-edge changes. This is an editable fitting delta,
not a new AI model or texture repaint.

Source R2 SHA256:
a53628e87c4a8087726e0638833edc05fc14c8978f600893e6dab39bf2d9eb66.
Private R3 B SHA256:
a35af77d931d99ab4f94b78b760b5be8aaf71bac54fe3b8b683ecc6cd0490cb2.

The actual glove selector contains131 vertices/249 triangles, including original
palm and finger groups. Failed R2 reproduces763 guard/hand and204 blade/hand
segment-triangle pairs. R3 samples151 half-frame poses and16 actual surface
phases. Metal/hand and sword/nonhand pairs are zero; a positive separating-plane
gap of0.0119998 scene units also checks the guard against contained overlap with
the selected actual hand. Rig basis error is zero; rigid mount error1.40e-9.
These are local scene-unit diagnostics, not clinical anatomy or global clearance.

Saved semantic comparison has complete stated coverage:60 original meshes,
their UVs/weights/shape keys/material bindings, shader networks, packed images
and78 rest bones have zero existing-field differences. The generic tool returns
FAIL for precisely ten intended additions (five copied meshes/five objects);
all ten paths are classified explicitly in manifest.json, not suppressed.
Modifier/constraint behavior and simulation contacts are outside that comparator.

The handle has510-511 skin surface pairs in the sampled grasp. These are NOT
silently excluded or certified as acceptable compression. Its cross-section is
smaller than the original purchased80-vertex handle; its matching to the coarse
original glove still needs the author's rendered verdict. Original grip extents
and nonempty semantic selections are retained in the probe. Do not claim that
guard clearance proves every grasp contact or a finished source action.

Four full-body Cycles/native-team views, four equipment close-ups, six matched
unobstructed before/after diagnostic images and both composite pages were opened.
Diagnostic images hide only the shield and frozen cloak/mantle, not the body or
hand. Full-body images retain all gear and inherited garments, with native team1
RGB and paired mask alpha checks. These final pixels cover frame270 only, not
complete action playback. No fresh cloth bake, sprites, game changes or launch.

## Reproduce

All commands take explicit private paths and refuse overwriting prior reviews.
Run probe.py under Blender5.2 on the recorded R2; fit.py on that scene and probe;
audit.py against the same source/candidate; detail.py on each saved source and
candidate. Body/grip review uses ../foot_sword_shield_r1/render.py with --still
and --grips. compose.py uses the native palette and writes unique Downloads PNGs.
record.py produces sanitized receipts. See ../shield_options_r1 for the separate
downloaded shield choice; none has been selected or fitted in this round.

Failed R3 A import and R3 B partial fit are retained. The import failed because
several historical helper modules are named fit; use explicit helpers rather
than assuming a late sys.path change replaces an already imported module.

Self-review only. Author acceptance of this equipment and full one-handed action
coverage remain pending. Mounted approvals and installed assets are untouched.

Post-commit ledger check: structured work-item validation passes and this owned
X-ORDERS-03 evidence matches ISSUES exactly. The full generated-section check
fails on a concurrent U-HOP-02 projection difference, not this row; that other
owner's JSON/ledger text was left untouched. No whole-board PASS is claimed.
