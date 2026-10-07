# One-handed horizontal source audition R1, 2026-10-07

State: **PROPOSED reference audition**, author pending. This is the original KayKit Knight,
not a Varangian animation candidate. No accepted Varangian scene, action, outfit, guard,
finger pose, checklist or runtime was changed.

The author returned work after Claude's [handoff](../HANDOFF_TO_CODEX_2026-10-07.md)
and suggested other models' animations for sword and one-handed axe actions. The current
checklists say both attack pairs are unstarted. Preserve the accepted greataxe deaths and
corrected stance; the climbing axe grip and the one-handed walking shield space/tilt
remain open. The overhand sword idle, alert idles and blood addition still await verdicts.
Do not resume Claude's stopped helper rounds.

## Source and actual review

Kay Lousberg / KayKit Adventurers 1.0, `Knight.glb`, original action
`1H_Melee_Attack_Slice_Horizontal`, 0–32 frames at 30 fps (1.0667 seconds).

Original GLB SHA-256:
`60428e3abc09ba83e595d256e3af8c5c976b46cdae599f0802fc82b4a3445168`.
CC0 verified from the downloaded `LICENSE.txt`, already credited in `CREDITS.md` and
registered in `art/reference_workflow/source_registry.json`. Original source unchanged.

Preview-only alternative props were hidden, leaving the original right-hand sword and
left-hand round shield. The original action and skeleton were retained, and an isolated
prepared scene uses Cycles with the Varangian sprite-config lights/view and original
donor materials. This donor does not have Varangian team-color materials.

Rendered the complete action at every second source frame in fixed front, right, rear,
left and quarter cameras: 17 poses per view, both endpoints included. Opened all five
full-frame sheets plus the single-view GIF's complete decoded sheet. Inspection was
decoded-frame progression, not a claim of native video playback. The GIF distributes
centisecond rounding to retain source cadence and holds the final endpoint for one
sample. The renderer's artifact-integrity check passes.

Observed: a compact wind-up draws the blade across to the shield side, a quick horizontal
cut opens the sword arm, and a longer return brings it to guard. The shield accompanies
the torso; lower-body contribution is modest. The rapid drive is captured between
frames 6–10. This is a possible sword foundation, not a final weighted attack. The
Varangian needs its own equipment/contact and support/rotation review.

The same source contains `1H_Melee_Attack_Chop`, diagonal slice and stab. Only their
existence was verified this round; they were not visually auditioned here. A compact
chop is a future candidate for the hand axe, with head-weight, edge orientation and
recovery reviewed separately. Do not copy this sword cut onto the axe as approval.

KayKit has different proportions and a different rig. The existing named-map pilot is
an adapter example with known fidelity limitations, not a ready direct transfer.
Never assign its action directly to the Varangian's guarded rig.

## Artifacts

[Review folder](../review/onehand_source_audition_r1/) is a junction to the local D-drive
artifact store and is not committed. It contains:

- `prepared/Original_KayKit_OneHand_Horizontal_Cycles.blend`, `preparation.json`.
- `render/receipt.json`, `inventory.json`, `cameras.json`, `joints.json`,
  `artifact_integrity.json`, complete labelled frames, multiview GIF/MP4.
- `knight_horizontal_source.gif`, `quarter_decoded.jpg`, five `all_frames_*.jpg` sheets,
  `audition.json` with exact input/encoded-output hashes.

Prepared scene SHA-256:
`68ce93ed37e5a615548e8c5af2fc3e5c152e8a2f051e1a36e5cc23b9a8d448a9`.

Portable authored scripts are beside this note. For a new empty round, run headless
Blender 4.4 with `-t 2 --python prepare_onehand_reference.py -- --out ROUND/prepared`.
Then use the existing `art/reference_workflow/renderer/render_reference.py` with the
prepared scene, `--appearance production`, the exact action above, `--sample-fps 15`,
`--size 288`, five views and a new `ROUND/render` output. Finally run
`package_onehand_reference.py --round ROUND` with normal Python/Pillow.

No source or unit rewrite, sprite export, installation or live game test occurred.
Wait for the author's direction before another audition or a retarget round.
