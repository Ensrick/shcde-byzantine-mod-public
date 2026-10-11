# Direct fitted Cataphract scale outfit reuse — R88

The author rejected R87b's distorted body proportions. Its native, review files,
recipes and verified Downloads ZIP remain unchanged at commit `10ea66c`.
This candidate reuses the actual fitted Cataphract outfit rather than repeating
the raw asset landmark deformation.

Appearance source: the hash-pinned Cataphract R91 native in `intake.json`.
Its full Nordwar Torso and boots were fitted in Cataphract R83, then the original
helmet was restored in R84 and the worn steel tone refined in R88. R91 added
matching scale shaders to the horse. R91 static appearance and R92 shown
walking/canter have their separate author approvals in the source repository.
Those approvals identify a source; they do not approve this new Mameluke assembly.

Only the already fitted Torso/boots meshes and the three horse material graphs
are appended. No raw-donor refit, vertex movement, reweighting, UV remap or new
limb rotations. All 11,680 original outfit vertices are retained, with the
Cataphract's existing open-donor-glove mask; the Mameluke's original gripping
fists remain unchanged. Current Mameluke head, helmet, turban, sash, weapons,
shield, quivers and other kit are preserved. Donor helmet/cape are not imported.

`probe.py` independently reads both primary scenes. The base horse geometry,
UVs, skin and shape keys are identical. The Mameluke has five additional left-arm
control bones and a different forearm control parent; claiming the entire rigs
are identical would be wrong. Actual weighted deform-bone rest matrices match
within the existing 2e-6 compatibility threshold (see the saved receipt for
measured errors). No rest skeleton or joint is altered to make the outfit fit.

`build.py` preserves exact fitted Cataphract mesh coordinates, topology, UVs,
weights and mask. Only its armature references point to the current Mameluke rig.
Its body PBR graphs and packed texture bytes remain identical. The unchanged
Mameluke horse armor uses the exact matching R91 shaders, including the existing
saddle underlap; its geometry/UVs/native actions remain untouched. Original
materials are retained. The steel body/horse with existing Mameluke head/trim
is the representative review, not an all-palette/gallery completion.

`guard.py` compares mesh data exactly and donor shader graphs by node settings,
socket/link data and actual image payload/color space, not duplicate datablock
names. Saved/reopened original mesh/material/action/rig and scoped object-state
guards are recorded in `scene_receipt.json`. Numerical preservation is separate
from visual proportion/neckline/garment-motion acceptance.

Run `run.ps1 -Stage probe -Tag source_probe`, then `-Stage build -Tag
direct_reuse_build`, then `-Stage render -Tag direct_reuse_review`. Each job is
hidden and confined to one logical CPU core, with isolated preferences, following
the Cataphract R92 runner. Existing logs refuse overwrite. No other process or
shared renderer settings are changed. Compose only after actual render completion.

The completed `baseline` stage (`rejected_fit_regression` tag) measures the
preserved rejected R87b native. Both old raw-fit meshes differ from the actual
fitted Cataphract source; both new meshes match it exactly after save/reopen.
This guards source identity and does not certify anatomy or animation fit.
All seven native frames and seven compositions were opened for visual review.

All review renders use native Cycles and the existing sprite lighting. Four
mounted views and three rider inspection views show the complete shape; the
horse is hidden only for labeled rider inspections. Exact-camera R87b/current
front comparison records the rejected fit. Source textures are not generated
or painted. Fantasy scaled armor by nordwar is licensed CC BY 4.0:
https://sketchfab.com/3d-models/fantasy-scaled-armor-c592ef6e41b346bca2e7de9109388276
Inherited horse, head, weapons and other assets retain their own provenance.

Author review pending. Full animation fitting, finishes/team/loadout propagation,
gallery, mounted bow audit, sprite export and game integration remain open.
