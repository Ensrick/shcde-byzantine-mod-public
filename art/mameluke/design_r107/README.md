# R107 — corrected sword arm during looking-around idle

R106 was rejected by the author. Its exact native, source commit, review and
archive remain frozen; `INCIDENT.json` and its new author-rejection record bind
the actual failure. Generic native-angle/clearance passes were insufficient:
the objective allowed an unwanted forearm spin and arm held too far out.

The correction has four fitting parameters: shoulder fore/aft and abduction,
elbow bend and a single measured forward wrist hinge. Original shoulder axial
and forearm axial angles stay source-exact; wrist roll channels are fixed.
`wrist_axes.json` measures the actual End-driver/saber behavior. In this current
grip frame EndZ lowers the blade forward; EndX mostly rolls its plane. Do not
translate ordinary-language anatomy into guessed global Euler axes. The original
hand/fingers and rigid palm-relative weapon mount are never sculpted or rotated
independently. Native rest, joint limits and constraint definitions stay unchanged.

Static probes identified quiver contact when the hand hung too far back. The
bounded fit keeps the upper arm near vertical, clears the actual glove/haft from
quiver/arrows and keeps the blade pointed down. A5degree maximum shoulder fore/aft
countermovement during the left look keeps hand clearance as the torso turns;
it does not add an axial twist. `path_contacts.json` preserves uncompensated RED
and compensated GREEN observations. Metal cuff clears; inherited lining remains
open, as does the original underarm opening.

`build.py` retains the complete7.2s R106 head/body/horse and left-shield action.
It copies the actor action and replaces only the four calibrated right-control
rotation paths; a separate saber action follows the original grip. All original
actions are retained. Arm settles0–.9s, rests through the paired paused looks,
returns6.3–7.2s; complete entry/recovery joins are checked. Source appearance is
still the approved corrected lamellar outfit. R104/R105 approvals remain intact.

The actual old saved native must fail the new no-spin contract (`baseline_red`).
577 candidate and577 reopened half phases protect all other bone bases, original
finger poses, translations/scales, source clocks/world frames and original asset
signatures.37 fixed raw altered-cuff FACE scopes versus whole glove and19 complete
saber/hand-versus-quiver/arrow surface checks repeat after save. This is sampled
contact evidence, not continuous or all-body clearance. Numerical approval is not
the author's visual verdict.

Render the corrected native with original production shaders/lighting. Actual held
rest proofs are at1.7 and4.8s, not the entry frame. Front/side/quarter full arm and
a labelled shield-hidden view are included. Complete three-view7.2s loops use
72 review phases; native40fps, GIF10fps. Same-frame/camera before/after stills bind
the visible complaint. All model changes happen in3D; background/labels/GIF are
presentation only. Native/review/ZIP live in owned CodexArt, not Downloads. Raw
personal-path logs and progress streams stay local/ignored; durable receipts keep
hashes and sanitized findings. Source input snapshots freeze before each run.

Headless commands from the private checkout, one owned Blender at a time:

```powershell
& ./art/mameluke/design_r107/run.ps1 -Script build.py -Tag build_NEW
& ./art/mameluke/design_r107/run.ps1 -Script asset_guard.py -Tag assets_NEW
& ./art/mameluke/design_r107/run.ps1 -Script proofs.py -Tag proofs_NEW
& ./art/mameluke/design_r107/run.ps1 -Script loops.py -Tag loops_NEW
```

Existing candidates/render stages refuse overwrite. A fresh tag alone does not
permit replacing them. No sprite, runtime, installation, game or desktop changes.
Current candidate needs author review; all other Mameluke banks/styles/variants,
horse palette, mounted bow/layers, export and game gates remain open.
