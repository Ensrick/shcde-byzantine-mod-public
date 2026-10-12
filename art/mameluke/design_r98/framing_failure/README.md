# Review camera framing — 2026-10-12

Self-inspection of initial native probes showed needless empty margins. The evaluated curve bounding boxes for the bowstring and kit suspension straps extend several meters, despite their actual small rendered surfaces. The fifteen largest boxes and exact object/material names are in `../framing_inventory.json`. Native scene geometry, materials and motion did not fail.

Preserve initial probes/receipts and the original renderer. For the new v2 probes and first full loops, fit only the actual evaluated polygon/curve surfaces, then still check all surfaces fit the fixed camera on every rendered phase. This changes camera position/scale only. The source and saved native motion hashes, production lighting and render-only bow inputs remain pinned. Actual pose matrices are checked before and after rendering. Final inspected media supersedes the initial loosely framed stills; no author verdict is inferred.
