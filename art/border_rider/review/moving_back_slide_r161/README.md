# Border Rider: moving forward while firing

The author accepted the shown all-eight standing carried-lance bank and asked
for the next animation. Exact approval: [R160 receipt](../all_eight_back_slide_r160/approval.json).
This round fits the same carried lance to one complete moving-forward shot.

The original four-second draw, release, recovery and horse motion stay intact.
The approved forward attachment trajectory is transferred through the actual
moving torso frame. The lower shaft bears at the right saddle flank, following
the moving tack. The full original lance, shield, bow/case, cape, fists, body,
UVs, materials, original visibility and action curves are preserved.

## Evidence and review

The candidate is separate, not an active sprite input or an installation.
`case.json` freezes source and reference hashes. `source_A.json` records original
mesh/host/action fingerprints and nine evaluated complete actor poses.
`audit_A.json` checks the actual reopened file at477 quarter phases, including
the actual bow, rider and horse. It measures shaft rigidity and right saddle
support, with all visible shaft contacts recorded separately from hard guards.
`native_render.json` binds320 native Cycles PNGs to that saved source.

- [Complete full-horse two-view preview](moving_forward_full.gif)
- [Complete close two-view preview](moving_forward_close.gif)

Each movie retains the full four-second action at20fps. Eight decoded half-cycle
view sheets support full visual inspection. Native materials and sprite lighting
are used; no image generation, sprite repainting or texture replacement.

The sling is a fitted geometric drape, not free physics. Full sling/cuff/cape
contact finishing, the other seven moving aims, independent upper-shot/horse
clock combinations, layer assignment, variants, facings, joins, sprites and
runtime/live acceptance remain open. This synchronized source preview does not
establish independent native-clock support. Claude remains the general unit
owner; this is Sol's narrow author-directed art review.

## Reproduce

Use a fresh owned sibling folder at the same depth. Headless Blender4.4 only.
Freeze the intended source/reference with `prepare.py` (the original approval
receipt is immutable and must be reused, not overwritten), run
`inspect_sources.py`, then `build.py`. After the saved-file guard passes, run
`render.py` and `compose.py`. Inspect every complete decoded view before writing
`SELF_REVIEW.json` and running `finalize.py`. Failures remain in [INCIDENT.md](INCIDENT.md).
The read-only `audit_saved.py` resumes the exact saved source without fitting or
saving it. Do not reuse old Object references after reopening a Blender file.

Private original material receipts are hashed and backed up separately so their
local image paths are not published. Sources and shown media remain immutable
after review. No Downloads scratch, desktop, game, runtime or installation write.
