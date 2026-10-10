# R80 shield arm closeups

Read-only inspection of the exact R72 opening pose previously shown in the sixteen-shield gallery. The author requested close views of the hand and arm after noticing a strange shield-arm appearance. No corrective poses, geometry edits, joint edits, finger edits, materials or saved scene changes belong to this round.

`render.py` verifies the original native scene hash and original evaluated mesh fingerprints after importing visibility choices. It renders round and teardrop assemblies from front, outer side and behind. Separate cutaways hide the entire imported shield, including its grip, to reveal the arm and hand. These are anatomy views, not proof of handle contact. The death arrow is hidden in every view. Every image is frame 1, not animation proof or acceptance of the anatomy.

The underlying reference scene remains unchanged. `render_receipt.json` records cameras, visibility choices, source hash and per-image hashes. `compose.py` adds labels and backgrounds only. A finger pose appearing in a saved library is not proof it is natural; inspect the closeups before proposing changes.

Two additional round-shield views retain its actual `R72_10_02` grip object while hiding its board and rim. `grip_receipt.json` pins these images and the unchanged source. The round review sheet uses these views to expose the real hand/handle relationship; the teardrop sheet hides the complete imported shield. No helper handle is added or moved to manufacture a grip.

Reproduce from the repository root with headless Blender:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/shield_arm_closeups_r80/render.py -Tag cat_r80_render -TimeoutSec 1200
py -3 art/cataphract/review/shield_arm_closeups_r80/compose.py
```

Render the two grip-retained views before composition with the same Blender command and `-ScriptArgs '--grip-only' -Tag cat_r80_grip`.

The triangular long-kite assets remain in the original shield catalog. They were omitted from the newer sixteen-entry preview catalog, which is not the complete requested shield roster. This inspection does not silently remove that family, modify the frozen R72 action, or claim triangular-shield integration. That catalog/assembly correction remains pending.

Status: static inspection only; author's hand/arm verdict pending. No sprite export, runtime edits, installation, game launch or desktop interaction.

## Observed grip offset

The grip-retained cutaway visibly places the round shield handle ahead of the glove rather than inside its closed grip. This is an observed attachment problem in the shown R72 opening pose. Existing surface-crossing checks did not require a positive hand/handle attachment, so their zero-crossing result did not rule this out. Preserve the source scene, original R72 gallery and receipts; no correction or anatomically valid pose is claimed here. Reconcile the actual hand socket and each shield's handle attachment before final assembly, without deforming the fingers or sweeping in an older rider. Full action/contact coverage and author review of the corrected result remain open.
