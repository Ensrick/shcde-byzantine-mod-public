# R70 — Cataphract arrow death and final rider blood

PROPOSED native review. The author approved the R69 ordinary death and asked:
“For the arrow death the same animation, and have the horse be pierced by an
arrow like the Border Rider”, then “Blood pools where the rider falls for the
last frames”. R69 approval is recorded separately, bound to its unchanged native
scene and three preview hashes in `../lance_drop_r69/author_approval.json`.

The entire R69 fall, released spear, native garment display, horse, original
fists, equipment and materials are protected. Only one embedded horse arrow is
added. Its actual mesh/materials come from the author-approved Border Rider R56;
source hashes are in `intake.json`. The arrow enters the right front flank armor,
following an evaluated surface triangle with barycentric attachment and local
direction. It begins embedded, immediately after impact, like the donor clip.
There is no incoming projectile or new rider chest arrow.

The original R69 rider blood pool already grows from frame49 to73, beneath the
fallen rider, and remains full-sized through193. It is preserved, not rebuilt.
The review includes actual final-pose images to verify that placement and
visibility; object existence alone is not visual evidence.

## Reproduce

Run `py -3 art/cataphract/review/arrow_death_r70/intake.py`, then run `build.py`,
`check.py` and `render.py` with `art/varangian/gear/run_blender.ps1` from the repo
root. Use `-ScriptArgs '--keys'` for the three-phase fitting review before the
full render. Run `setup_media.py` once to derive the renderer/compositor from
the protected R69 recipe; `py -3 .../compose.py` produces the final review media.
Native and raw images live in `D:/CodexScratch/shcde-byzantine-mod/cataphract/arrow_death_r70`.

The check reopens both scenes at193integer192half phases and protects all old
evaluated meshes/world transforms, local rig poses, base meshes/UV/weights,
rest rigs and material contents. The new native arrow is checked at769quarter
phases for attachment, orientation and floor clearance. Full-sized rider blood
is required at all sampled73..193 phases. These are bounded native checks, not
continuous collision, sprite/runtime routing or in-game acceptance.

## Setup failures retained

The first inventory invocation failed before any scene edit because Blender does
not add the script directory to Python's module path. Original stderr is retained
at `art/varangian/_scratch/logs/cat_arrow_r70_probe.err`; the same entry runs after
explicitly adding that directory (`cat_arrow_r70_probe_fixed`). An attempted
shell-based media-generator command failed Python parsing without writing files;
the exact generation now lives in `setup_media.py`, avoiding nested shell quoting.
Neither failure altered an approved scene or installed game bytes.

The scoped commit's personal-path guard initially rejected two receipts containing
an absolute Windows home path for the donor. Those references were made
repository-relative; the donor and candidate byte hashes remain unchanged.

No sprite export, runtime changes, install, game launch or desktop control.

## Local process lesson

Reuse donor geometry and materials separately from donor world-animation keys.
The Cataphract has armor and a different grounded timeline; copying the donor
arrow's old world keys would not establish contact. Measure the current visible
armor entry, retain its triangle frame, bake the new attachment through the
complete protected action, then reopen and compare every original surface. This
case checks actual saved contact and visible final blood, not just socket names.
