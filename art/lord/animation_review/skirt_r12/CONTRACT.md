# Lord moving skirt attachment — R12, 2026-10-03

Author: “the skirt just clips through the leg, doesn't move with the body.”
Baseline is immutable R11 combat stance, SHA256
`6875b5c7c6ab2f9fb87f10252a8c4fafa349533978213c5fe51b9c41091b023d`.

Correct only the armor skirt's attachment and leg response. Retain the original
skirt as a hidden checkpoint; use a separate, natively bound display copy.
Preserve its topology, UVs, original material maps, gold, team edging, waist
seat, length and front opening. A bounded skirt-only fitting correction may
be necessary for leg clearance; record it separately from binding.
All body/hand/finger poses, actions, weapon grip, cape, upper armor and other
geometry/materials remain unchanged.

Inspect actual skirt and trouser surfaces, not just arm/weapon contact with a
skirt. Bind the upper attachment to the pelvis and hanging panels to the upper
legs as appropriate, using the human model's original rig. Validate the waist,
edges, continuity, actual saved-scene follow behavior and leg contacts. Test
small body/leg perturbations without re-running construction callbacks; render
matched before/after and a brief attachment demonstration for author review.
These tests do not certify the complete walk/attack or simulated cloth.

Headless Blender only; no desktop, game, sprite export or installation.
