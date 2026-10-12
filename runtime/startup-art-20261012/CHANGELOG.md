# Candidate Preview 0.1.11 / Units 0.1.70

- Verify troop atlas metadata and streamed PNG hashes at startup; defer texture,
  material and Sprite creation until the original FrameArt is used.
- Preserve exact appearance/animation selection, frame arguments, alias identity,
  idle metadata, texture/material settings and heraldry folder identity.
- Release only realized Hoplite appearance resources and retain released wrapper
  tombstones so cleanup cannot activate unused pages or surviving aliases.
- Memoize load failures, clean up partial allocations, skip failed overrides and
  report bounded metadata/first-page realization diagnostics.
- Preserve original initialization, native forwarding, gameplay and sound state.
  No art assets, shared dependencies or background tasks are changed.

Installation and author acceptance are recorded separately. Candidate tests do
not establish real game startup time or live rendering acceptance.
