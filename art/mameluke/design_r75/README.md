# R75 Mameluke full-speed forward lance carry

Author: "Great I like it. When riding at full speed I want the lance point out."
Exact R74 saber/lance relaxed-loop approval is recorded separately in
`design_r74/AUTHOR_APPROVAL_2026-10-09.json`; historical pending receipts stay
unchanged. R75 is a separate native gallop candidate, not a thrust or idle edit.

Use the approved R74 current representative appearance, original fist poses,
native joint bounds and corrected lance sleeve/socket. The R67 complete mounted
thrust's ready arm supplies the guarded whole-chain carry; it is an existing
local adaptation, not human rider mocap. The lance stays rigidly seated in that
original palm channel. The original left shield pose and hip kit remain.

Horse: the actual complete `Horse_Gallop` action from `art/horse/Horse_Gaits.blend`,
derived from the acquired Quaternius CC0 Gallop. It matches all 32 original
R51j/R52 armor-capture torso samples. See `gait_clock_regression.json` and
`FAILURE_REVIEW.md` for the retained primary-only clip selection failure.
Native source geometry/materials and original actions are retained. Separate
derived native shape-key surfaces display the exact previously selected horse,
barding, tack and stirrup motion captured in R56's frozen R52 assembly.
The original rear cloth end/wrap seam remains a known source limitation;
do not smooth, flatten or re-simulate it under this lance-only correction.
The dedicated saddle underlap remains fitted to the actual visible horse.

One complete stride: 32 phases over 0.8 seconds, at 40 FPS. The rider's complete
mounted pose follows the actual saddle frame. Whole right-arm carry controls
are reused, rather than isolated hand/finger edits. Read numerical coverage
in `scene_receipt.json`; no sampled check certifies continuous clearance,
general anatomy, all appearance variants or later game timing.

Reproduce headlessly from `shcde-byzantine-mod` with its
`art/varangian/gear/run_blender.ps1`, absolute script paths and unique log tags:

1. `inventory.py`, `carry_source.py`: read-only donor and actual source discovery.
2. `gait_clock.py`: actual primary-only RED and complete-cycle GREEN mapping.
3. `gallop.py`: corrected four-phase native equipped/camera probes.
4. `bake.py`: complete capture, native keys, save/reopen and actual equipped audit.
   The current round's unchanged baked motion went through the documented
   `repair_material_retention.py` recovery so even original unused shaders
   survive saving. Its final MaterialsPreserved scene is in `scene_receipt.json`.
5. `render.py`: actual saved action, render-only detailed bow, 32 native phases
   per three fixed cameras, intact motion checks and uncovered arm diagnostic.
6. Bundled Python `compose.py`: complete timed three-view GIF, all-phase sheets,
   same-stride idle-carry before/after. No model/sprite repainting or image generation.
7. Inspect every phase sheet and critical actual full PNGs. Record the self-review,
   freeze dependencies, package and scoped private commit; author verdict separate.

Large native outputs live under
`C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r75/`.
Wait for each writer before opening its outputs. The licensed detailed bow is
substituted only for in-memory rendering, never saved or distributed. The
Downloads ZIP is a local native checkpoint, not a standalone public asset pack;
external source textures, cached originals and helpers are listed by hash.
No sprite bank, runtime, game installation, game launch or desktop interaction.
Alert idle, other finishes/pennons, cheer and complete unit delivery remain open.
