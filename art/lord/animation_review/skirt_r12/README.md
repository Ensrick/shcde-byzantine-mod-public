# Lord articulated armor skirt — R12, 2026-10-03

The author reported that the armor skirt cuts through the leg and stays static.
The R11 skirt had no parent, armature modifier or weights. R12 replaces its
visible instance with a separately bound copy; the original is preserved hidden.
The waist follows the pelvis and the lower panels follow the thighs. This is a
model attachment correction, not a completed walk, attack or cloth simulation.

Selected scene: `coherent/Lord_R12_Articulated_Skirt.blend`, SHA256
`17848cfec1dc9e3b1254adf68ddd049dc021a1aeaf9177195862f239a0b9814e`.
Immutable source: `../combat_r11/ready58a/Lord_R11_Combat_Stance.blend`, SHA256
`6875b5c7c6ab2f9fb87f10252a8c4fafa349533978213c5fe51b9c41091b023d`.
The original R9 carry scene and R43 model remain unchanged.

## Attachment and clearance

The display mesh is `Lord_R12_Articulated_Lamellar_Skirt`, with the original
2,182 vertices, 2,648 faces, UVs and material assignments. Donor provenance is
ghostnoface's `Side_skirt1_low`, from the CC BY 4.0 armor already credited in
the repository; the human rig is the existing Quaternius CC0 rig.

The native stack reads a calibrated bind-position point attribute, applies the
original pelvis/thigh armature weights, then applies the established Lord height
map. The fitted R9 carry surface and its bone matrices establish the binding
reference. Weight transitions use source-space height and anatomical side;
there are 768 pelvis-only upper vertices. The object is also parented to the rig,
with its current world placement retained. No frame handler or rebuilding script
is required for the skirt to follow the actual rig.

Binding alone clears the visible forward thigh, but leaves 119 skirt/trouser
triangle crossings at the rear waist. A smooth rearward fitting field clears
those contacts, moving the skirt by at most 38 mm and preserving its pinned
upper rim. The same displacement field carries the bevel/trim surfaces together,
rather than projecting all their thickness layers onto one surface. Original raw
mesh coordinates and topology remain preserved; the fitted bind attribute changes.
The opening, length, gold and team edging remain in the model. No pants, body,
finger, pose, weapon, upper-armor or cape edits were made.

## Saved-scene evidence and practical limits

`coherent/verification.json` checks the exact reopened scene:

- All 83 original mesh/UV/weight hashes, 83 material graphs, 16 actions and
  original joint/finger poses remain unchanged. Other evaluated surfaces differ
  by at most 0.000032 mm, from checkpoint transform precision.
- Actual skirt/trouser crossings fall from 237 in R11 to zero. Both boot/greave
  crossings are zero. All 13 small complete-leg probes also have zero trouser
  crossings, with up to 22.75 mm of skirt travel.
- Native root translation/rotation, pelvis waist following and independent
  source-pose forward-kinematics checks agree to less than 0.001 mm. The unbound
  original fails the root-following negative fixture by 112.8 mm.
- The upper clearance rim stays fixed within 0.001 mm. The source carry changes
  by up to 38.10 mm due to the explicit fitting correction; it is not falsely
  presented as an unchanged reference surface.
- Evaluated triangle areas range from 0.478 to 8.571 times the original carry
  surface. The native blend changes narrow central faces most. The area check
  rejects collapsed faces, but does not certify rigid armor plates or distortion
  during a full action. Visual review remains required.

Underlying base-body/skirt overlaps remain: 370 triangle pairs versus 288 in R11.
The source contains overlapping waist/torso layers; this pass does not certify
all outfit surfaces. Existing sleeve/bracer contacts are unchanged. Complete
walk/attack, all eight game facings and export integration remain to be reviewed.
No game files, desktop, sprites or production actions were changed.

`coherent/skirt_comparison.png` shows matched before/after front close-ups.
`coherent/skirt_angles.png` shows front, quarter, side and rear actual Cycles views.
`coherent/skirt_follow.gif` is a small complete-leg attachment demonstration,
not a new production animation. `demo_contact_sheet.png` exposes every demo frame.
Images use fixed Hoplite sprite lighting and 3D team tint; composition only adds
labels/layout and GIF encoding. `review.json` records exact scene/input/output hashes.
Author review is pending.

The demo uses a private in-memory copy of the current action to hold each probe
at frame 96 during render evaluation. Original actions and the saved scene are
never overwritten. It checks actual skirt coordinates before/after rendering,
visible frame differences and GIF frame count; merely changing a pose before
calling the renderer did not work, because action evaluation reset that pose.

## Reproduce headlessly

From the repository root, with Blender 4.4 and Python with NumPy/Pillow:

```powershell
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/combat_r11/ready58a/Lord_R11_Combat_Stance.blend -Script art/lord/animation_review/skirt_r12/inspect.py -Mode inspect -Tag lord_r12_inspect
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/combat_r11/ready58a/Lord_R11_Combat_Stance.blend -Script art/lord/animation_review/skirt_r12/build.py -Mode bound -Tag lord_r12_bind
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/skirt_r12/bound/Lord_R12_Articulated_Skirt.blend -Script art/lord/animation_review/skirt_r12/coherent_fit.py -Mode coherent -Tag lord_r12_fit
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/skirt_r12/coherent/Lord_R12_Articulated_Skirt.blend -Script art/lord/animation_review/skirt_r12/verify.py -Mode coherent -Tag lord_r12_verify
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/combat_r11/ready58a/Lord_R11_Combat_Stance.blend -Script art/lord/animation_review/skirt_r12/render.py -Mode before -Tag lord_r12_before
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/skirt_r12/coherent/Lord_R12_Articulated_Skirt.blend -Script art/lord/animation_review/skirt_r12/render.py -Mode coherent -Tag lord_r12_render
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/skirt_r12/coherent/Lord_R12_Articulated_Skirt.blend -Script art/lord/animation_review/skirt_r12/render_demo.py -Mode coherent -Tag lord_r12_demo
python art/lord/animation_review/skirt_r12/compose.py coherent
```

Generated Blender binaries are not byte-identical on rebuilding: their manifests
record new hashes. Keep the immutable source hash, protected assets and geometric
checks; regenerate receipts rather than copying old SHA values.

## Rejected probes and process lessons

`fitted/` leaves 111 trouser crossings. `fitted2/` clears trousers but is unparented
and fails native root following. `attached/` adds that parent but its pointwise
collision projection flattens trim triangles to as little as 0.0054 of source
area. These are diagnostics, not the selected model. `area_diagnostic.json` in
`attached/` records the failure. `coherent/` supersedes all three.

The old contact gate only tested weapons/arms against the skirt; it never tested
the skirt against legs. Include the actual complaint's surface pair in the gate.
Skinning and root attachment are separate checks. Test both from a fresh saved
scene without construction callbacks. Clearance projection must preserve layered
trim thickness: use a coherent displacement field and inspect evaluated faces.
Do not turn the small probe into a claim that complete motion is game ready.
