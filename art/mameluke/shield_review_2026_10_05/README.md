# Mameluke shield finish review — 2026-10-05

Author requested close-ups of the shield in every color variant. Render the
ten approved R41 shield materials: warm steel, blue-grey, darker ruddy red,
desaturated brass and charcoal black, each with gold or silver eagle motifs.
R45 rare fire-gilded armor explicitly keeps the ruddy shield field, so it
adds no new shield finish. Cloth team palettes do not recolor this shield.

Only the native shield object is appended into an empty scene. Preserve its
geometry, UVs, face attributes, surface maps and material slots. Canonical
front-facing orientation and original 52 cm diameter are applied in memory
for consistent comparison; no model file is saved. Source SHA256 is checked
before and after rendering. Use existing `hoplite-b` lighting and view
transform with Cycles 32 samples, fixed 600 px square frame for all ten.

Append-only object bone-parent world matrices may not evaluate until the
parent is linked; do not infer scale from that cached matrix. Compute the
uniform review scale from native mesh X span and approved 0.52 m diameter.

Reproduce from the private design checkout:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/shield_review_2026_10_05/render.py -Tag mameluke_shield_review
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' art/mameluke/shield_review_2026_10_05/compose.py
```

Images live on D: in `CodexArt/shcde-mameluke-design/shield_review_2026_10_05`.
Gold is the top row, silver the bottom row. The board only composites alpha
onto a dark review background and labels unchanged native render pixels.
No game deployment, body/action changes, or AI image editing.
