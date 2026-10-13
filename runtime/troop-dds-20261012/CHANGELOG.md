# Native compressed troop artwork

## Proposed provider release — 2026-10-12

Preview 0.1.13, Units 0.1.72, Border Rider Actions 0.1.2, Icon Bearer
Controller 0.1.9, and Team Heraldry file version 0.1.1.0. Heraldry retains its
original assembly identity. Mounted Hybrid and the rest of the installed stack
remain unchanged.

- Convert the exact 983 deployed troop images: BC7 colors/white companions and
  uniform BC3 masks, with a strictly evidenced BC7 mask exception if necessary.
  Include the active custom Lord atlas used by Preview. Preserve UI artwork.
- Store one straight-alpha DX10 DDS level, bottom-up, with transparent block
  padding. Preserve all original frame tables, animation/variant selection,
  logical rectangles, pivots, scales and material parameters.
- Migrate the exact 168 manifests, inventories and heraldry registries with
  matching filenames, dimensions and full-content hashes. Preserve folder
  context and hash-identity ambiguity rules.
- Upload compressed blocks through the installed public Script Extender DDS
  loader; retain demand loading, Windows BCrypt integrity checks, owner-thread
  behavior, cleanup and native forwarding. Account for actual compressed color
  and mask payloads in Border Rider's existing cache budget.
- Register Border Rider materials before configuring them, correcting an
  independently reproduced pre-existing partial-load cleanup fault. Rename
  affected diagnostics to DDS bytes and upload attempts.
- Keep offline pixel fidelity, worker memory/preparation, corpus metadata
  verification and actual author startup/GPU/gameplay acceptance distinct.

Source is committed; conversion and release validation are in progress.
Nothing from this release is installed yet. PERF-01 / GitHub #60 remains open.
