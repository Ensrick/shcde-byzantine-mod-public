# R43 — deeper Black on both mounted units

Author, 2026-10-04: R42 is still too light. Darken Black further on Cataphract and Border Rider; the five other coats remain accepted.

The shared selector now gives Black a 0.15 linear Base Color multiplier and a 0.35 multiplier on the source Specular IOR Level. Reducing the broad specular wash makes the near-black base visible under the unchanged production lighting. Keep source color, specular-tint and normal maps, roughness, UVs, geometry, rider/horse poses, equipment and team colors unchanged. Each application first restores the original links/values, so the changes cannot stack or leak into another coat. R49's selector uses this shared helper for Black.

Start from the frozen R42 candidate scenes/hashes, not a newly assembled rider. Compare R42 (0.40 base, original specular intensity) with R43 at the exact saved camera, pose and Cycles/hoplite-b lighting. Copy the previous shared helper from commit `60052230` to ignored `_work/apply_coat_r42.py` for the non-Black graph comparisons. `render.py` checks all scene mesh/UV/weight/normal and rig/pose digests, unrelated original materials, texture file hashes, repeated Black application and Black-to-Bay/IronGrey/Chestnut shader restoration. These are static material checks, not complete action certification.

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/horse/kenchoo_coats/darker_black_r43/render.py -Tag shared_black_r43 -TimeoutSec 600
python art/horse/kenchoo_coats/darker_black_r43/compose.py
```

Images and candidate scenes stay local/ignored under the shared horse source policy. The receipt records the actual inputs and check coverage. Author accepted R43 darker Black for both riders on 2026-10-04. Other five coats unchanged; no sprite export or game deployment. Cached images/atlases require a separate approved rebuild. Appearance approval does not certify unreviewed animations or combinations.
